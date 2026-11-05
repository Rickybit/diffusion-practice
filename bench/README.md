# LFM2.5-8B-A1B (Q4_K_M) ベンチマーク

対象モデル: https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-GGUF （`LFM2.5-8B-A1B-Q4_K_M.gguf`）

## 構成
- `tasks.py` … 問題セット（22問）
  - chat（相談/要約/敬語/翻訳）
  - knowledge（知識QA）
  - search_rag（検索結果を根拠にした回答・回答不能の判定）
  - codegen（Python / JavaScript / Go / Rust / SQL）
  - bugfix（Python / JavaScript / Go）
  - review（セキュリティレビュー / リファクタ）
- `run_bench.py` … OpenAI互換サーバーを叩くランナー（標準ライブラリのみ）
  - 速度（生成 tok/s、プロンプト処理 tok/s、TTFT）を計測
  - コードは実際にコンパイル・実行して自動採点
  - 文章系はキーワード採点（＋REPORTで目視評価）

## 実行方法（Linux / クラウド）
```bash
# 1. サーバー起動（uvx + llama-cpp-python）
CMAKE_ARGS="-DGGML_NATIVE=ON" uvx --from 'llama-cpp-python[server]' \
  python -m llama_cpp.server --model LFM2.5-8B-A1B-Q4_K_M.gguf \
  --n_ctx 8192 --n_threads 4 --host 127.0.0.1 --port 8080
# 2. ベンチ
python3 bench/run_bench.py --base-url http://127.0.0.1:8080/v1 --out results/run.json
```

## 実行方法（Windows / Ryzen 5 5600U など）
llama-cpp-python は Windows だと C++ ビルド環境が必要なので、llama.cpp 公式のビルド済みバイナリが楽です。
1. https://github.com/ggml-org/llama.cpp/releases から `llama-*-bin-win-vulkan-x64.zip`（内蔵Radeonを使う場合）または `...-win-cpu-x64.zip` を取得
2. `llama-server.exe -m LFM2.5-8B-A1B-Q4_K_M.gguf -c 8192 --port 8080`（Vulkan版で内蔵GPUを使うなら `-ngl 99` を追加）
3. `uv run bench\run_bench.py --base-url http://127.0.0.1:8080/v1 --out results\windows.json`

ツールチェーン（node / go / rustc）が無い言語は採点不能（score=null）になります。
