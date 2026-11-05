#!/usr/bin/env python3
"""Re-grade a results JSON after stripping <think>...</think> reasoning (LFM2.5 emits it).

Usage: python bench/regrade.py results/run.json
Adds: answer (final text), think_tokens_est, truncated, score_final.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import TASKS  # noqa: E402
from run_bench import extract_code, grade_exec, grade_keywords  # noqa: E402

THINK = re.compile(r"<think>.*?(</think>|$)", re.S)


def split(text):
    m = THINK.search(text)
    closed = bool(m and m.group(1))
    think = m.group(0) if m else ""
    answer = THINK.sub("", text).strip()
    return think, answer, (m is not None and not closed)


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    spec_by_id = {t["id"]: t["grader"] for t in TASKS}
    cats = {}
    for r in d["tasks"]:
        think, answer, unclosed = split(r["response"])
        r["answer"] = answer
        r["think_chars"] = len(think)
        r["truncated_in_think"] = unclosed
        kind, spec = spec_by_id[r["id"]]
        if kind == "exec":
            ok, log = (False, "no answer (truncated inside <think>)") if not answer else \
                grade_exec(extract_code(answer, spec["lang"]), spec["lang"], spec["harness"])
            r["score_final"], r["grade_log_final"] = (None if ok is None else float(ok)), log
        elif kind == "keywords":
            r["score_final"], r["grade_log_final"] = grade_keywords(answer, spec)
        else:
            r["score_final"], r["grade_log_final"] = None, "manual"
        if r["score_final"] is not None:
            cats.setdefault(r["category"], []).append(r["score_final"])
        print(f"{r['id']:28s} raw={r['score']} final={r['score_final']} think={len(think)}ch "
              f"trunc={unclosed} tokens={r['tokens']} {str(r['grade_log_final'])[:120]!r}")
    d["summary_final"] = {c: round(sum(v) / len(v), 3) for c, v in cats.items()}
    allv = [s for v in cats.values() for s in v]
    d["summary_final"]["overall"] = round(sum(allv) / len(allv), 3) if allv else None
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("summary_final", d["summary_final"])


if __name__ == "__main__":
    main(sys.argv[1])
