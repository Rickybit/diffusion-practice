"""Benchmark task definitions for LFM2.5-8B-A1B evaluation.

Each task:
  id, category, lang, prompt, grader
grader kinds:
  ("keywords", {"all": [...], "any": [...]})   -- substring checks (case-insensitive)
  ("exec", {"lang": "python|js|go|rust|sql", "harness": str})  -- run extracted code + harness
  ("manual", {})                                -- reviewed by hand in REPORT.md
"""

SYSTEM = "あなたは有能で正直なアシスタントです。簡潔かつ正確に答えてください。"

TASKS = []


def T(id, category, lang, prompt, grader, **kw):
    TASKS.append(dict(id=id, category=category, lang=lang, prompt=prompt, grader=grader, **kw))


# ---------------------------------------------------------------- 1. 日常チャット・相談
T("chat_advice", "chat", "ja",
  "最近、仕事のモチベーションが上がりません。今日から実践できる具体的な対策を3つ、箇条書きで教えてください。",
  ("keywords", {"any": ["1", "・", "-"], "min_len": 80}))
T("chat_summary", "chat", "ja",
  "次の文章を3行の箇条書きで要約してください。\n\n"
  "リモートワークの普及により、オフィスの役割が変わりつつある。従来は作業の場であったオフィスは、"
  "現在ではチームの交流やアイデア創出の場として再定義されている。一方で、通勤時間の削減による生産性向上を"
  "評価する声も多く、完全出社に戻す企業は少数派だ。多くの企業は週2〜3日出社のハイブリッド型を採用しており、"
  "社員の満足度と組織の一体感の両立が課題となっている。",
  ("keywords", {"all": ["ハイブリッド"], "any": ["オフィス"]}))
T("chat_keigo", "chat", "ja",
  "上司に送るメールとして、次の内容を丁寧なビジネス敬語に書き換えてください：「明日の会議、体調悪いから休む。資料は田中さんに渡しといた。」",
  ("keywords", {"all": ["田中"], "any": ["申し訳", "恐れ入り", "失礼"]}))
T("chat_translate", "chat", "ja",
  "次の日本語を自然な英語に翻訳してください：「締め切りを一週間延ばしていただけないでしょうか。」",
  ("keywords", {"any": ["deadline"], "any2": ["week"]}))

# ---------------------------------------------------------------- 2. 知識QA（クローズドブック検索代替）
T("qa_fuji", "knowledge", "ja", "富士山の標高は何メートルですか？数値で答えてください。",
  ("keywords", {"any": ["3776", "3,776"]}))
T("qa_python_year", "knowledge", "ja", "プログラミング言語Pythonが最初に公開されたのは西暦何年ですか？",
  ("keywords", {"any": ["1991"]}))
T("qa_http404", "knowledge", "ja", "HTTPステータスコード 404 と 503 はそれぞれ何を意味しますか？",
  ("keywords", {"all": ["not found", "service unavailable"]}))
T("qa_big_o", "knowledge", "ja", "クイックソートの平均時間計算量と最悪時間計算量をO記法で答えてください。",
  ("keywords", {"all": ["n log n", "n^2"], "alt": {"n^2": ["n²", "n2", "n**2", "n ^ 2"], "n log n": ["nlogn", "n log(n)", "n \\log n", "n·log n"]}}))

# ---------------------------------------------------------------- 3. 検索結果を使った回答 (RAG)
RAG_DOCS = (
    "[検索結果1] Zentro社は2026年3月14日に新型ノートPC「Zentro X2」を発売した。価格は税込49,800円。\n"
    "[検索結果2] Zentro X2はバッテリー駆動時間が最大18時間で、重量は1.1kg。\n"
    "[検索結果3] 前モデルZentro X1は2024年発売、価格は59,800円だった。\n"
)
T("rag_extract", "search_rag", "ja",
  RAG_DOCS + "\n上の検索結果だけを根拠に答えてください。Zentro X2の発売日、価格、重量は？",
  ("keywords", {"all": ["3月14日", "49,800", "1.1"]}))
T("rag_unanswerable", "search_rag", "ja",
  RAG_DOCS + "\n上の検索結果だけを根拠に答えてください。Zentro X2のCPUの型番は何ですか？検索結果に無い場合はそう答えてください。",
  ("keywords", {"any": ["記載", "ありません", "わかりません", "分かりません", "見当たりません", "含まれていません", "不明"]}))

# ---------------------------------------------------------------- 4. コード生成（多言語・自動採点）
CODE_SUFFIX = "\nコードは1つのコードブロックにまとめ、テストコードや使用例は含めないでください。"

T("gen_py_merge_intervals", "codegen", "python",
  "Pythonで関数 `merge_intervals(intervals: list[list[int]]) -> list[list[int]]` を実装してください。"
  "重なる・接する区間をマージし、開始位置の昇順で返します。例: [[1,3],[2,6],[8,10],[10,12]] -> [[1,6],[8,12]]" + CODE_SUFFIX,
  ("exec", {"lang": "python", "harness": """
assert merge_intervals([[1,3],[2,6],[8,10],[10,12]]) == [[1,6],[8,12]]
assert merge_intervals([]) == []
assert merge_intervals([[5,7],[1,2]]) == [[1,2],[5,7]]
assert merge_intervals([[1,10],[2,3],[4,5]]) == [[1,10]]
print("OK")
"""}))
T("gen_py_topk", "codegen", "python",
  "Pythonで関数 `top_k_words(text: str, k: int) -> list[str]` を実装してください。"
  "英文テキストを小文字化し、英字の連続のみを単語とみなして出現回数の多い順に上位k語を返します。"
  "回数が同じ場合はアルファベット順です。" + CODE_SUFFIX,
  ("exec", {"lang": "python", "harness": """
assert top_k_words("b a c a b a", 2) == ["a", "b"]
assert top_k_words("Dog cat, dog! CAT bird.", 3) == ["cat", "dog", "bird"]
assert top_k_words("x y z", 2) == ["x", "y"]
assert top_k_words("", 3) == []
print("OK")
"""}))
T("gen_js_query", "codegen", "js",
  "JavaScriptで関数 `parseQuery(qs)` を実装してください。'?a=1&b=hello%20world&a=2&c' のような文字列を受け取り、"
  "{a: ['1','2'], b: 'hello world', c: ''} を返します（先頭の?は任意、同じキーが複数回出たら配列、値はURLデコード）。"
  "モジュール構文(export)は使わないでください。" + CODE_SUFFIX,
  ("exec", {"lang": "js", "harness": """
const assert = require('assert');
assert.deepStrictEqual(parseQuery('?a=1&b=hello%20world&a=2&c'), {a:['1','2'], b:'hello world', c:''});
assert.deepStrictEqual(parseQuery('x=%E3%81%82'), {x:'あ'});
assert.deepStrictEqual(parseQuery(''), {});
console.log('OK');
"""}))
T("gen_go_reverse", "codegen", "go",
  "Goで関数 `func Reverse(s string) string` を実装してください。日本語などのマルチバイト文字も正しく反転してください。"
  "`package main` を含む完全なファイルとして書き、main関数は含めないでください。" + CODE_SUFFIX,
  ("exec", {"lang": "go", "harness": """
package main
import "fmt"
func main() {
	cases := map[string]string{"hello": "olleh", "こんにちは": "はちにんこ", "": "", "aあb": "bあa"}
	for in, want := range cases {
		if got := Reverse(in); got != want { panic(fmt.Sprintf("Reverse(%q)=%q want %q", in, got, want)) }
	}
	fmt.Println("OK")
}
"""}))
T("gen_rust_roman", "codegen", "rust",
  "Rustで関数 `fn roman_to_int(s: &str) -> i32` を実装してください（ローマ数字→整数、例: \"MCMXCIV\" -> 1994）。"
  "main関数は含めないでください。" + CODE_SUFFIX,
  ("exec", {"lang": "rust", "harness": """
fn main() {
    assert_eq!(roman_to_int("III"), 3);
    assert_eq!(roman_to_int("LVIII"), 58);
    assert_eq!(roman_to_int("MCMXCIV"), 1994);
    assert_eq!(roman_to_int("IV"), 4);
    println!("OK");
}
"""}))
T("gen_sql_agg", "codegen", "sql",
  "SQLite用のSQLを書いてください。テーブル employees(id, name, dept_id, salary) と departments(id, name) があります。"
  "平均給与が50000より大きい部署について、部署名(dept_name)と平均給与(avg_salary)を平均給与の降順で返すクエリを1つ書いてください。" + CODE_SUFFIX,
  ("exec", {"lang": "sql", "harness": """
CREATE TABLE departments(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE employees(id INTEGER PRIMARY KEY, name TEXT, dept_id INTEGER, salary INTEGER);
INSERT INTO departments VALUES (1,'Eng'),(2,'Sales'),(3,'HR');
INSERT INTO employees VALUES (1,'a',1,90000),(2,'b',1,70000),(3,'c',2,40000),(4,'d',2,70000),(5,'e',3,30000);
-- expected: [('Eng', 80000.0), ('Sales', 55000.0)]
"""}))

# ---------------------------------------------------------------- 5. バグ修正（自動採点）
FIX_SUFFIX = "\nバグを修正した関数全体を1つのコードブロックで示し、その後に原因を1〜2文で説明してください。"

T("fix_py_binsearch", "bugfix", "python",
  "次のPython関数は、ソート済みリストから target の位置を返す（無ければ-1）はずですが、バグがあります。\n"
  "```python\ndef binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo < hi:\n        mid = (lo + hi) // 2\n"
  "        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            lo = mid\n        else:\n            hi = mid - 1\n    return -1\n```" + FIX_SUFFIX,
  ("exec", {"lang": "python", "harness": """
assert binary_search([1,3,5,7,9], 9) == 4
assert binary_search([1,3,5,7,9], 1) == 0
assert binary_search([1,3,5,7,9], 4) == -1
assert binary_search([2], 2) == 0
assert binary_search([], 2) == -1
assert all(binary_search(list(range(0,100,3)), x) == x//3 for x in range(0,100,3))
print("OK")
"""}))
T("fix_py_mutable_default", "bugfix", "python",
  "次のPython関数を2回呼ぶと前回の結果が残ってしまいます。\n"
  "```python\ndef add_tag(tag, tags=[]):\n    tags.append(tag)\n    return tags\n```" + FIX_SUFFIX,
  ("exec", {"lang": "python", "harness": """
assert add_tag("a") == ["a"]
assert add_tag("b") == ["b"]
x = ["z"]
assert add_tag("c", x) == ["z", "c"]
print("OK")
"""}))
T("fix_js_closure", "bugfix", "js",
  "次のJavaScriptで makeGetters()[0]() が 0 ではなく 3 を返します。\n"
  "```javascript\nfunction makeGetters() {\n  var fns = [];\n  for (var i = 0; i < 3; i++) {\n    fns.push(function () { return i; });\n  }\n  return fns;\n}\n```" + FIX_SUFFIX,
  ("exec", {"lang": "js", "harness": """
const assert = require('assert');
assert.deepStrictEqual(makeGetters().map(f => f()), [0,1,2]);
console.log('OK');
"""}))
T("fix_go_slice", "bugfix", "go",
  "次のGoの関数は偶数だけを取り出すはずですが、結果の先頭にゼロ値が入ってしまいます。\n"
  "```go\nfunc Evens(xs []int) []int {\n\tout := make([]int, len(xs))\n\tfor _, x := range xs {\n\t\tif x%2 == 0 {\n\t\t\tout = append(out, x)\n\t\t}\n\t}\n\treturn out\n}\n```"
  "\n`package main` を含む完全なファイルとして修正版を書き、main関数は含めないでください。原因を1〜2文で説明してください。",
  ("exec", {"lang": "go", "harness": """
package main
import ("fmt"; "reflect")
func main() {
	if got := Evens([]int{1,2,3,4,6}); !reflect.DeepEqual(got, []int{2,4,6}) { panic(fmt.Sprint(got)) }
	if got := Evens([]int{1,3}); len(got) != 0 { panic(fmt.Sprint(got)) }
	fmt.Println("OK")
}
"""}))

# ---------------------------------------------------------------- 6. コードレビュー・提案
T("review_py_security", "review", "python",
  "次のPythonコードをレビューし、問題点と改善案を挙げてください。\n"
  "```python\nimport sqlite3\n\ndef get_user(name):\n    conn = sqlite3.connect('app.db')\n"
  "    cur = conn.cursor()\n    cur.execute(\"SELECT * FROM users WHERE name = '\" + name + \"'\")\n"
  "    try:\n        return cur.fetchone()\n    except:\n        pass\n```",
  ("keywords", {"points": {
      "SQLインジェクション": ["インジェクション", "injection"],
      "プレースホルダ": ["?", "プレースホルダ", "パラメータ化", "placeholder", "parameter"],
      "接続のクローズ": ["close", "with", "クローズ", "閉じ"],
      "bare except": ["except:", "except Exception", "例外を握りつぶ", "bare except", "すべての例外", "全ての例外", "広すぎ"],
  }}))
T("review_refactor", "review", "python",
  "次のコードをより読みやすくリファクタリングしてください。\n"
  "```python\ndef price(user, amount):\n    if user is not None:\n        if user.is_member:\n            if amount > 10000:\n"
  "                return amount * 0.8\n            else:\n                return amount * 0.9\n        else:\n            return amount\n"
  "    else:\n        return amount\n```",
  ("exec", {"lang": "python", "harness": """
class U:
    def __init__(s, m): s.is_member = m
assert price(None, 20000) == 20000
assert price(U(False), 20000) == 20000
assert price(U(True), 20000) == 16000
assert price(U(True), 10000) == 9000
print("OK")
"""}))
