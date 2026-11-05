#!/usr/bin/env python3
"""Benchmark runner for an OpenAI-compatible llama.cpp server (llama-cpp-python or llama-server).

Usage:
  python bench/run_bench.py --base-url http://127.0.0.1:8080/v1 --out results/run.json
Works on Linux / macOS / Windows (stdlib only). Code graders need python/node/go/rustc on PATH
(missing toolchains are reported as "skipped").
"""
import argparse, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time, random, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import TASKS, SYSTEM  # noqa: E402


def post(base, path, body, stream=False, timeout=600):
    req = urllib.request.Request(base.rstrip("/") + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def chat(base, model, prompt, max_tokens=1024, system=SYSTEM):
    """Streaming chat; returns text, ttft, total, n_chunks."""
    body = dict(model=model, stream=True, temperature=0.0, max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}])
    t0 = time.perf_counter(); ttft = None; parts = []; n = 0
    with post(base, "/chat/completions", body, stream=True) as r:
        for raw in r:
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ch = json.loads(data)
            except json.JSONDecodeError:
                continue
            delta = (ch.get("choices") or [{}])[0].get("delta", {}).get("content")
            if delta:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                parts.append(delta); n += 1
    total = time.perf_counter() - t0
    return "".join(parts), ttft or total, total, n


# ------------------------------------------------------------------ speed
def speed_bench(base, model, runs=3):
    out = {"generation": [], "prompt": []}
    for i in range(runs):
        text, ttft, total, n = chat(base, model, f"[{i}] 日本の四季について400字程度で説明してください。", max_tokens=256)
        gen_t = max(total - ttft, 1e-6)
        out["generation"].append(dict(ttft_s=round(ttft, 3), total_s=round(total, 3), tokens=n,
                                      gen_tok_s=round((n - 1) / gen_t, 2)))
    para = ("The quick brown fox jumps over the lazy dog while engineers discuss latency, "
            "throughput, memory bandwidth and quantization trade-offs in local inference. ")
    for i in range(runs):
        prompt = f"{random.random()} " + para * 40 + "\nSummarize the above in one word."
        body = dict(model=model, max_tokens=1, temperature=0.0,
                    messages=[{"role": "user", "content": prompt}])
        t0 = time.perf_counter()
        with post(base, "/chat/completions", body) as r:
            resp = json.load(r)
        dt = time.perf_counter() - t0
        pt = resp.get("usage", {}).get("prompt_tokens", 0)
        out["prompt"].append(dict(prompt_tokens=pt, total_s=round(dt, 3), prompt_tok_s=round(pt / dt, 2)))
    return out


# ------------------------------------------------------------------ graders
FENCE = re.compile(r"```([\w+#-]*)\s*\n(.*?)```", re.S)
LANG_ALIASES = {"python": {"python", "py", "python3"}, "js": {"javascript", "js", "node"},
                "go": {"go", "golang"}, "rust": {"rust", "rs"}, "sql": {"sql", "sqlite"}}


def extract_code(text, lang):
    blocks = FENCE.findall(text)
    if not blocks:
        return text
    tagged = [b for t, b in blocks if t.lower() in LANG_ALIASES.get(lang, set())]
    return (tagged or [b for _, b in blocks])[0]


def run(cmd, cwd, timeout=60):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)[-1500:]


def grade_exec(code, lang, harness):
    d = tempfile.mkdtemp(prefix="bench_")
    try:
        if lang == "python":
            if not shutil.which(sys.executable):
                return None, "python missing"
            open(os.path.join(d, "t.py"), "w", encoding="utf-8").write(code + "\n\n" + harness)
            rc, log = run([sys.executable, "-I", "t.py"], d)
        elif lang == "js":
            if not shutil.which("node"):
                return None, "node missing"
            open(os.path.join(d, "t.js"), "w", encoding="utf-8").write(code + "\n\n" + harness)
            rc, log = run(["node", "t.js"], d)
        elif lang == "go":
            if not shutil.which("go"):
                return None, "go missing"
            if not re.search(r"^\s*package\s+\w+", code, re.M):
                code = "package main\n" + code
            open(os.path.join(d, "sol.go"), "w", encoding="utf-8").write(code)
            open(os.path.join(d, "harness.go"), "w", encoding="utf-8").write(harness)
            rc, log = run(["go", "run", "sol.go", "harness.go"], d, timeout=120)
        elif lang == "rust":
            if not shutil.which("rustc"):
                return None, "rustc missing"
            open(os.path.join(d, "t.rs"), "w", encoding="utf-8").write(code + "\n\n" + harness)
            rc, log = run(["rustc", "--edition", "2021", "-o", "t", "t.rs"], d, timeout=120)
            if rc == 0:
                rc, log = run([os.path.join(d, "t")], d)
        elif lang == "sql":
            db = sqlite3.connect(":memory:")
            db.executescript(harness)
            stmts = [s.strip() for s in code.split(";") if s.strip() and not s.strip().startswith("--")]
            sel = [s for s in stmts if s.lower().lstrip("( ").startswith(("select", "with"))]
            if not sel:
                return False, "no SELECT found"
            try:
                rows = db.execute(sel[-1]).fetchall()
            except Exception as e:  # noqa: BLE001
                return False, f"sql error: {e}"
            got = [(r[0], round(float(r[1]), 2)) for r in rows] if rows and len(rows[0]) >= 2 else rows
            ok = got == [("Eng", 80000.0), ("Sales", 55000.0)]
            return ok, f"rows={rows}"
        else:
            return None, f"unknown lang {lang}"
        return rc == 0 and "OK" in log, log
    except subprocess.TimeoutExpired:
        return False, "timeout"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def grade_keywords(text, spec):
    low = text.lower()
    has = lambda k: k.lower() in low or any(a.lower() in low for a in spec.get("alt", {}).get(k, []))
    notes = []
    if "points" in spec:
        hit = [name for name, kws in spec["points"].items() if any(k.lower() in low for k in kws)]
        score = len(hit) / len(spec["points"])
        return score, f"hit={hit}"
    ok = True
    if "all" in spec:
        miss = [k for k in spec["all"] if not has(k)]
        ok &= not miss; notes.append(f"missing={miss}")
    for key in ("any", "any2"):
        if key in spec:
            ok &= any(has(k) for k in spec[key])
    if "min_len" in spec:
        ok &= len(text) >= spec["min_len"]
    return (1.0 if ok else 0.0), "; ".join(notes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--model", default="local")
    ap.add_argument("--out", default="results/run.json")
    ap.add_argument("--skip-speed", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated task ids")
    a = ap.parse_args()

    result = {"base_url": a.base_url, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "tasks": []}
    if not a.skip_speed:
        print("== speed benchmark", flush=True)
        result["speed"] = speed_bench(a.base_url, a.model)
        print(json.dumps(result["speed"], ensure_ascii=False, indent=1), flush=True)

    only = set(filter(None, a.only.split(",")))
    for t in TASKS:
        if only and t["id"] not in only:
            continue
        print(f"== {t['id']} ({t['category']}/{t['lang']})", flush=True)
        text, ttft, total, n = chat(a.base_url, a.model, t["prompt"])
        kind, spec = t["grader"]
        if kind == "exec":
            code = extract_code(text, spec["lang"])
            ok, log = grade_exec(code, spec["lang"], spec["harness"])
            score = None if ok is None else float(ok)
        elif kind == "keywords":
            score, log = grade_keywords(text, spec)
        else:
            score, log = None, "manual"
        rec = dict(id=t["id"], category=t["category"], lang=t["lang"], grader=kind, score=score,
                   grade_log=log, ttft_s=round(ttft, 2), total_s=round(total, 2), tokens=n,
                   prompt=t["prompt"], response=text)
        result["tasks"].append(rec)
        print(f"   score={score} tokens={n} time={total:.1f}s  {str(log)[:200]!r}", flush=True)
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(result, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # summary
    cats = {}
    for r in result["tasks"]:
        if r["score"] is not None:
            cats.setdefault(r["category"], []).append(r["score"])
    result["summary"] = {c: round(sum(v) / len(v), 3) for c, v in cats.items()}
    allv = [s for v in cats.values() for s in v]
    result["summary"]["overall"] = round(sum(allv) / len(allv), 3) if allv else None
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(result, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("== summary", json.dumps(result["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
