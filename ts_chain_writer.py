from __future__ import annotations
import os
import json
from typing import List
from uuid import uuid4

import streamlit as st
from shared.sidebar import provider_settings

# -- LangChain wrappers（簡易版）
try:
    from langchain_openai import ChatOpenAI, AzureChatOpenAI
except ImportError:
    from langchain.chat_models import ChatOpenAI
    from langchain.llms.azure_openai import AzureOpenAI as AzureChatOpenAI

try:
    from langchain_anthropic import ChatAnthropic
except ImportError:
    from langchain.chat_models import ChatAnthropic

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:
    ChatGoogleGenerativeAI = None

# ──────────────────────────────────────
# ユーティリティ
# ──────────────────────────────────────

def get_llm(cfg: dict):
    """プロバイダ設定から適切なLLMクライアントを返す"""
    provider = cfg["provider"]
    if provider == "OpenAI":
        os.environ["OPENAI_API_KEY"] = cfg["api_key"]
        return ChatOpenAI(model_name=cfg["model"], temperature=0)
    if provider == "OpenAI Compatible":
        os.environ["OPENAI_API_KEY"] = cfg["api_key"]
        return ChatOpenAI(model_name=cfg["model"], base_url=cfg["endpoint"], temperature=0)
    if provider == "Azure OpenAI":
        return AzureChatOpenAI(
            api_key=cfg["api_key"],
            azure_endpoint=cfg["endpoint"],
            deployment_name=cfg["deployment"],
            api_version=cfg["api_version"],
            temperature=0,
        )
    if provider == "Google Gemini":
        if ChatGoogleGenerativeAI is None:
            raise ImportError("langchain-google-genaiがインストールされていません。pip install langchain-google-genai を実行してください。")
        os.environ["GOOGLE_API_KEY"] = cfg["api_key"]
        return ChatGoogleGenerativeAI(model=cfg["model"], temperature=0)
    # Anthropic
    os.environ["ANTHROPIC_API_KEY"] = cfg["api_key"]
    return ChatAnthropic(model=cfg["model"], temperature=0)

# ──────────────────────────────────────
# Streamlit UI
# ──────────────────────────────────────

st.set_page_config(page_title="Theme Writer", layout="centered")
st.title("✍️ Theme Writer")

cfg = provider_settings()
cached_cfg = st.session_state.get("provider_cfg")
effective_cfg = cfg
if effective_cfg is None and isinstance(cached_cfg, dict) and cached_cfg.get("api_key"):
    effective_cfg = cached_cfg
api_ready = effective_cfg is not None

# ------------------------------------------------------------------
# 質問定義
QUESTIONS: List[str] = [
    "Q1:研究対象はどういう分野/トピック？代表的な既存研究は？",
    "Q2:もう少し詳細な説明（動機・成果）があれば書く．",
    "Q3:この論文で解決される未解決問題・研究課題は何？",
    "Q4:本論文の結果の要約",
    "Q5:Q4で述べた結果を支える具体的な結果（論拠）",
    "Q6:本結果の解釈/インパクト/示唆を述べる",
    "Q7:一般向けに風呂敷を広げ，広い視野から示唆/解釈を述べる",
]

# ------------------------------------------------------------------
# セッションステート初期化
def _new_line() -> dict:
    return {"id": uuid4().hex, "text": "", "use": True}


if "questions" not in st.session_state:
    # デフォルトで use=True に設定
    st.session_state["questions"] = [[_new_line()] for _ in QUESTIONS]  # type: ignore

# 初回読み込みフラグ（再読み込みループ防止）
if "file_loaded" not in st.session_state:
    st.session_state["file_loaded"] = False

# ──────────────────────────────────────
# コールバック関数
# ──────────────────────────────────────

def append_line(idx: int):
    """末尾に行を追加 (use はデフォルト ON)"""
    st.session_state["questions"][idx].append(_new_line())


def insert_line(idx: int, line_id: str):
    """指定IDの直後に行を挿入"""
    lines = st.session_state["questions"][idx]
    for i, line in enumerate(lines):
        if line.get("id") == line_id:
            lines.insert(i + 1, _new_line())
            return
    lines.append(_new_line())


def delete_line(idx: int, line_id: str):
    """任意行を削除 (最低1行は残す)"""
    lines = st.session_state["questions"][idx]
    if len(lines) <= 1:
        return
    st.session_state["questions"][idx] = [
        line for line in lines if line.get("id") != line_id
    ]
# ------------------------------------------------------------------
# メインフォーム
# ------------------------------------------------------------------

for q_idx, q_title in enumerate(QUESTIONS):
    st.header(q_title)
    
    line_count = len(st.session_state["questions"][q_idx])
    for line_idx in range(line_count):
        line = st.session_state["questions"][q_idx][line_idx]
        # text, checkbox, delete, insert
        cols = st.columns([6, 1, 1, 1])
        line_id = line.get("id") or uuid4().hex
        if "id" not in line:
            line["id"] = line_id
        text_key = f"q{q_idx}_text_{line_id}"
        use_key = f"q{q_idx}_use_{line_id}"
        del_key = f"q{q_idx}_del_{line_id}"
        ins_key = f"q{q_idx}_ins_{line_id}"

        # 1行テキスト入力
        new_text = cols[0].text_input(
            label=f"入力 {q_idx + 1}-{line_idx + 1}",
            value=line["text"],
            key=text_key,
            placeholder="1行で入力してください",
            label_visibility="collapsed",
        )
        # チェックボックス
        new_use = cols[1].checkbox("use", value=line.get("use", True), key=use_key)

        # ステートを更新
        st.session_state["questions"][q_idx][line_idx]["text"] = new_text
        st.session_state["questions"][q_idx][line_idx]["use"] = new_use

        # ゴミ箱ボタン - クリックされたら削除
        cols[2].button("🗑️", key=del_key, on_click=delete_line, args=(q_idx, line_id))

        # 挿入ボタン - クリックされたら挿入
        cols[3].button("➕", key=ins_key, on_click=insert_line, args=(q_idx, line_id))

    # 末尾に行を追加（従来の動作）
    st.button("＋ 末尾に行を追加", key=f"append_{q_idx}", on_click=append_line, args=(q_idx,))

st.divider()

# ------------------------------------------------------------------
# Abstract 生成
# ------------------------------------------------------------------
selected_texts = [
    f"- {line['text']}" for q_lines in st.session_state["questions"] for line in q_lines if line.get("use", True) and line["text"].strip()
]

all_texts = [
    f"- {line['text']}" for q_lines in st.session_state["questions"] for line in q_lines if line["text"].strip()
]

save_col, load_col = st.columns([1, 1])

abst_btn = st.button("🪄 Abstract を生成", disabled=not api_ready)

if abst_btn:
    if not selected_texts:
        st.warning("use がオンの行がありません。")
    else:
        prompt = (
            """以下の箇条書きを基に、Natureフォーマットのabstractを書いてください。abstractを書く際には以下の点に留意してください

・**出力は日本語にしてください（後で英訳します）**
・箇条書きの内容をすべて含めること
・文体や表現は自由に変えて良いです。トップジャーナルに載るようなフォーマルな文体にしてください
・論理関係をわかりやすくするために、必要に応じて接続詞を追加してください
・順序の入れ替えも認めますが、それを行う場合は、必ず理由を明示してください
・前後の文章のつながりを意識すること
- できるだけ読者が先の展開を予測できるようにすること
- 適切な接続詞を使うこと
- 前後の文章で共通する語彙を使うこと
・各文については以下のガイドラインに従うこと
- 5W1Hの情報が不足しないようにすること（例：「眠たいので帰って寝たい」、ではなく「今は2024年9月13日の15時で，京都大学の居室で本を書いているが，私は眠たいので，もう家に帰って寝たいと思っている」）
- 節（一個以上の述語を含む複文）を先にして，句（述語を含まない文節）を後にする（例：「厚手の白い横線の引かれた紙」ではなく「横線の引かれた厚手の白い紙」とする）
- 長い修飾語ほど先にして，短いほど後にする．（例：「明日は雨だとこの地方の自然に長くなじんできた私は直感した．」ではなく，「この地方の自然に長くなじんできた私は明日は雨だと直感した．」とする．）
- 大状況・重要内容ほど先にする．（例：「豊かな潤いをもえる若葉に初夏の雨が与えた．」ではなく，「初夏の雨がもえる若葉に豊かな潤いを与えた．」とする．）


"""
            + "\n".join(selected_texts)
        )

        if not api_ready:
            st.error("サイドバーでAPIキー等を設定し、LLMを利用可能にしてください。")
        else:
            llm = get_llm(effective_cfg)  # type: ignore
            with st.spinner("Abstractを生成中..."):
                try:
                    abstract = llm.invoke(prompt).content  # type: ignore
                except Exception as e:
                    st.error(f"LLM呼び出しでエラー: {e}")
                    abstract = ""

            if abstract:
                st.subheader("✨ 生成された Abstract")
                st.write(abstract)

rev_btn = st.button("🪄 Review を生成", disabled=not api_ready)

if rev_btn:
    prompt = (
        """以下に論文のストーリーラインを示します。あなたは悪魔の代弁者として、以下のチェックリストを元に論文の不備を指摘してください。出力は以下のフォーマットで行ってください（例では全てのチェック項目をxにしていますが、実際にはxの部分はチェックを行ってください）。また、各項目について、どうすればより良い結果が得られるかについて提案をしてください

```
1. 問題設定・動機付け
- 課題の必然性 ‒ 学術的・社会的インパクトが明示されているか -> x
ここに理由を書く
- 既存解の充足度 ‒ 先行研究で事実上解決済みではないか -> x
ここに理由を書く
- 難度 vs 必要性 ‒ 未開拓なのは「不要/失敗した」ではなく「非常に重要だと思える根拠はあるが、挑戦的/当時の技術ではできなかった/具体的な困難があった」からと証明できているか -> x
ここに理由を書く
- 読者層の関心 ‒ 対象ジャーナル読者にとって切迫したテーマか -> x
ここに理由を書く

2. 新規性・独創性
- 理論・概念の独創性 ‒ 既存概念の単純な組換えではないか -> x
ここに理由を書く
- 技術的／方法論的ブレークスルー ‒ 具体的な障壁を突破しているか -> x
ここに理由を書く
- 差別化の定量証明 ‒ 「世界初」「桁違い」を客観指標で示しているか -> x
ここに理由を書く

3. 方法論・技術的妥当性
- 実験・解析プロトコルの完全開示 ‒ 再現に十分な詳細を提供しているか -> x
ここに理由を書く
- 理論・数理の整合性 ‒ 前提・導出・結論に齟齬がないか -> x
ここに理由を書く
- パラメータ設定の妥当性 ‒ 過度な調整や恣意性を排除しているか -> x
ここに理由を書く
- スケーラビリティ／検証範囲 ‒ 実研究・実装レベルで動作するか -> x
ここに理由を書く
- 比較対象／対照の妥当性 ‒ 最先端を含む公正なベンチマークか -> x
ここに理由を書く
- データ／試料／コード／プロトコル公開 ‒ DOI・リポジトリで恒久的に公開済みか -> x
ここに理由を書く

4. 関連研究・引用
- 最新文献の網羅 ‒ 投稿直前までの主要論文をカバーしたか -> x
ここに理由を書く
- 引用の正確性 ‒ 先行研究の結論を誤解・曲解していないか -> x
ここに理由を書く

5. 限界・将来課題
- 限界の正直な記述 ‒ 弱点や失敗条件を明示したか -> x
ここに理由を書く
- 汎化性の検証 ‒ 想定外条件での性能・信頼性を議論したか -> x
ここに理由を書く
- 将来研究の具体性 ‒ 実現可能なロードマップを提示したか -> x
ここに理由を書く

6. ジャーナル適合性・読者利益
- Nature ― “originality, importance, interdisciplinary interest, timeliness, elegance, surprising conclusions” に合致しているか -> x
ここに理由を書く
- Science ― “Science 「most influential papers that significantly advance scientific understanding」に合致しているか” に合致しているか -> x
ここに理由を書く
- NeurIPS ― “significant originality of ideas and/or execution, plus relevance to the NeurIPS community” に合致しているか -> x
ここに理由を書く
- ICML ― “originality, quality, clarity, and significance of the contribution” に合致しているか -> x
ここに理由を書く
- ICLR ― “advancement of representation learning (deep learning) as the premier gathering in AI” に合致しているか -> x
ここに理由を書く
- Physical Review Letters (PRL) ― “essential new research of fundamental or applied importance that informs a broad readership of physicists” に合致しているか -> x
ここに理由を書く
- Journal of the American Chemical Society (JACS) ― “significant, highly cited work of broad interest across all chemical sciences” に合致しているか -> x
ここに理由を書く
        """
        + "\n".join(all_texts)
    )

    if not api_ready:
        st.error("サイドバーでAPIキー等を設定し、LLMを利用可能にしてください。")
    else:
        llm = get_llm(effective_cfg)  # type: ignore
        with st.spinner("Reviewを生成中..."):
            try:
                review = llm.invoke(prompt).content  # type: ignore
            except Exception as e:
                st.error(f"LLM呼び出しでエラー: {e}")
                review = ""

        if review:
            st.subheader("✨ 生成された review")
            st.write(review)


# ------------------------------------------------------------------
# 保存・読み込み機能
# ------------------------------------------------------------------

def export_state() -> str:
    """現在の入力状態をJSON文字列で返す（idは出力しない）"""
    compact = []
    for q_lines in st.session_state["questions"]:
        compact.append(
            [
                {"text": line.get("text", ""), "use": line.get("use", True)}
                for line in q_lines
            ]
        )
    return json.dumps(compact, ensure_ascii=False, indent=2)

# 保存（ダウンロード）ボタン
if save_col.download_button(
    "💾 保存 (JSON)",
    data=export_state(),
    file_name="paragraph_writer_state.json",
    mime="application/json",
):
    st.toast("現在の入力内容を保存しました。")

# 読み込み（アップロード）
def _normalize_loaded_state(loaded_state: object) -> list:
    """JSON入力をquestions形式に正規化（不足分は空行で補完）"""
    normalized: list = []
    if not isinstance(loaded_state, list):
        loaded_state = []

    for q_idx in range(len(QUESTIONS)):
        q_lines = loaded_state[q_idx] if q_idx < len(loaded_state) else []
        if not isinstance(q_lines, list):
            q_lines = []
        if not q_lines:
            q_lines = [_new_line()]
        else:
            fixed_lines = []
            for line in q_lines:
                if not isinstance(line, dict):
                    line = {}
                fixed_lines.append(
                    {
                        "id": line.get("id", uuid4().hex),
                        "text": line.get("text", ""),
                        "use": line.get("use", True),
                    }
                )
            q_lines = fixed_lines
        normalized.append(q_lines)
    return normalized


uploaded_file = load_col.file_uploader("📂 読み込み", type="json", label_visibility="collapsed")

if "loaded_file_name" not in st.session_state:
    st.session_state["loaded_file_name"] = None

if uploaded_file is None:
    st.session_state["file_loaded"] = False
    st.session_state["loaded_file_name"] = None

if uploaded_file is not None:
    if st.session_state.get("loaded_file_name") != uploaded_file.name:
        st.session_state["file_loaded"] = False

if uploaded_file is not None and not st.session_state.get("file_loaded", False):
    try:
        loaded_state = json.load(uploaded_file)
        st.session_state["questions"] = _normalize_loaded_state(loaded_state)
        st.session_state["file_loaded"] = True  # 二重読み込み防止
        st.session_state["loaded_file_name"] = uploaded_file.name
        st.success("保存データを読み込みました。")
        st.rerun()
    except Exception as e:
        st.error(f"読み込みに失敗しました: {e}")
