# 本書のエッセンスをChatGPTになどで適用するためのpromptを公開します
- [こちらを参照してください](prompt_for_llm/README.md)
- **最近のトレンド的にはstreamlitで自分でGUIを立てるよりも、チャットボットと会話形式で不自由作文をしたほうが楽である可能性が高いです**

# このツールのAbstract (本ツールを用いてLLMが作成。作る際に入力した[データはこちら](assets/sample_text.json))

科学論文の執筆は、特にトップジャーナルに掲載されるためには高度なサイエンスライティングのスキルが求められます。しかし、このスキルは一朝一夕で身につくものではありません。『Nature流ライティング技術』では、科学論文の「型」を用いた執筆の重要性が説かれていますが、書籍一冊分の知識を覚えることは多くの研究者にとって負担となります。さらに、ストーリーラインが決まった後も、そこから実際の文章を書く作業は面倒で時間がかかります。

そこで、本研究では、LLM（大規模言語モデル）を活用した執筆代行ツールを開発しました。このツールは、『Nature に学ぶ 理系流ライティング技術入門』の仕様に準拠しており、サイエンスライティングの型を穴埋め形式のGUIで提供します。ユーザーはこのGUIを通じて、簡単に科学論文のストーリーラインを作成し、そのストーリーラインを基にトップジャーナルの査読様式に合わせた形で評価を受けることができます。また、穴埋め形式の文章からabstractを自動生成する機能も備えています。

# Preview

![ツールの動作一例](assets/kzdemo2.gif)


# setup

## 環境要件
* Python 3.9 以上
* macOS / Linux / Windows いずれでも可
* OpenAI / Anthropic (Claude) / Azure OpenAI の API キー

---

## 1. 依存ライブラリの導入

`uv`を使ってください。`uv`のインストールは[こちらのサイトなど](https://docs.astral.sh/uv/getting-started/installation/)を参照してください

###
```bash
uv sync
```

## 2. 実行
```bash
uv run streamlit run ts_chain_writer.py --server.fileWatcherType none
```

# 🔐 環境変数で API キーを保存する（おすすめ）

アプリ起動のたびにサイドバーへ API キーやモデル名を手入力するのは面倒です。  
下記の **環境変数** を事前に設定しておけば、Theme Writer は自動で読み取るため入力が不要になります。

> ### 使い方の例（Bash / zsh）
> ```bash
> # ❶ プロジェクト直下に .env を作る（Docker や direnv 派ならここに書いても OK）
> echo 'OPENAI_API_KEY="sk-..."'   >> .env
> echo 'OPENAI_MODEL="gpt-4o"'     >> .env
> 
> # ❷ あるいはシェルの設定ファイルに直接書く
> echo 'export OPENAI_API_KEY="sk-..."' >> ~/.bashrc
> echo 'export OPENAI_MODEL="gpt-4o"'   >> ~/.bashrc
> 
> # ❸ 反映して起動
> source ~/.bashrc     # or   direnv allow
> uv run streamlit run ts_chain_writer.py --server.fileWatcherType none
> ```

| プロバイダ | 必須の環境変数 | 例 |
|-----------|---------------|----|
| **OpenAI (公式)** | `OPENAI_API_KEY`  <br> `OPENAI_MODEL` | ```export OPENAI_API_KEY="sk-..."```<br>```export OPENAI_MODEL="gpt-4o"``` |
| **OpenAI 互換エンドポイント** | `OPENAI_API_KEY`  <br> `OPENAI_BASE_URL` <br> `OPENAI_MODEL` | ```export OPENAI_API_KEY="sakana-..."```<br>```export OPENAI_BASE_URL="https://myllm.example.com/v1"```<br>```export OPENAI_MODEL="llama-3-70b"` |
| **Azure OpenAI** | `AZURE_OPENAI_API_KEY` <br> `AZURE_OPENAI_ENDPOINT` <br> `AZURE_OPENAI_DEPLOYMENT` <br> `AZURE_OPENAI_API_VERSION` | ```export AZURE_OPENAI_API_KEY="..."```<br>```export AZURE_OPENAI_ENDPOINT="https://myazure.openai.azure.com"```<br>```export AZURE_OPENAI_DEPLOYMENT="gpt-4o-2025-05-01"`<br>```export AZURE_OPENAI_API_VERSION="2024-11-01-preview"` |
| **Claude (Anthropic)** | `ANTHROPIC_API_KEY` <br> `ANTHROPIC_MODEL` | ```export ANTHROPIC_API_KEY="sk-ant-..."```<br>```export ANTHROPIC_MODEL="claude-3-opus"` |
| **Google Gemini** | `GOOGLE_API_KEY` <br> `GOOGLE_MODEL` | ```export GOOGLE_API_KEY="AI..."```<br>```export GOOGLE_MODEL="gemini-1.5-pro"``` |

### ✅ ポイント

* **モデル名は必ず環境変数で指定**してください。サイドバーで空欄だった場合も、この値が採用されます。
* `.env` 方式の場合は `pip install python-dotenv` を入れるか、`direnv` などで読み込むようにしてください。
* シェルに直接書く場合は **公開リポジトリにコミットしない** よう十分注意してください。

これで再起動後からは **「サイドバーに触らずに即生成」** が可能になります 🎉

# TODO:
- installマニュアルは開発者の手元環境でしか試せていません（しかもLLMが書いたものなので間違いがある可能性も）
- UIがまだまだ荒削り
- promptもまだ改善の余地があり
- 昨今の時流的にはGUIを使うよりはpromptやclaude codeのskillにしたほうが良い可能性が高い
