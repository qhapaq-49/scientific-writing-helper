"""
shared/sidebar.py   (rev-12 • env‑defaults, explicit Save/Cancel, zero extra deps)
====================================================================
Back to the lean structure of *rev‑4*, **plus**:

* Each provider‑specific field now has an **environment‑variable fallback**.
  These defaults are pre‑filled in the edit UI *and* populate the summary even
  before you click **Save**. Nothing is persisted beyond the Streamlit session;
  we rely on env vars for secrets.

Env‑var mapping
---------------
OpenAI
  * OPENAI_API_KEY
  * OPENAI_MODEL
OpenAI Compatible
  * OPENAI_API_KEY
  * OPENAI_BASE_URL
  * OPENAI_MODEL
Azure OpenAI
  * AZURE_OPENAI_API_KEY
  * AZURE_OPENAI_ENDPOINT
  * AZURE_OPENAI_DEPLOYMENT
  * AZURE_OPENAI_API_VERSION
Claude (Anthropic)
  * ANTHROPIC_API_KEY
  * ANTHROPIC_MODEL
"""

from __future__ import annotations

import os
import streamlit as st
from typing import Dict, List

# -------------------------
# 一覧
# -------------------------
_PROVIDERS: List[str] = [
    "OpenAI",
    "OpenAI Compatible",
    "Azure OpenAI",
    "Claude (Anthropic)",
    "Google Gemini",
]

# プロバイダー別に要求するパラメータ定義 (内部キー, ラベル, is_password?)
_FIELDS: Dict[str, List[tuple[str, str, bool]]] = {
    "OpenAI": [
        ("api_key", "OpenAI API Key (default from OPENAI_API_KEY)", True),
        ("model", "Model (default from OPENAI_MODEL)", False),
    ],
    "OpenAI Compatible": [
        ("api_key", "API Key (default from OPENAI_API_KEY)", True),
        ("endpoint", "Base URL (default from OPENAI_BASE_URL)", False),
        ("model", "Model (default from OPENAI_MODEL)", False),
    ],
    "Azure OpenAI": [
        ("api_key", "Azure API Key (default from AZURE_OPENAI_API_KEY)", True),
        ("endpoint", "Resource Endpoint (default from AZURE_OPENAI_ENDPOINT)", False),
        ("deployment", "Deployment Name (default from AZURE_OPENAI_DEPLOYMENT)", False),
        ("api_version", "API Version (default from AZURE_OPENAI_API_VERSION", False),
    ],
    "Claude (Anthropic)": [
        ("api_key", "Anthropic API Key (default from ANTHROPIC_API_KEY)", True),
        ("model", "Model (default from ANTHROPIC_MODEL)", False),
    ],
    "Google Gemini": [
        ("api_key", "Google API Key (default from GOOGLE_API_KEY)", True),
        ("model", "Model (default from GOOGLE_MODEL)", False),
    ],
}

# 環境変数マッピング
_ENV: Dict[str, Dict[str, str]] = {
    "OpenAI": {
        "api_key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
    },
    "OpenAI Compatible": {
        "api_key": "OPENAI_API_KEY",
        "endpoint": "OPENAI_BASE_URL",
        "model": "OPENAI_MODEL",
    },
    "Azure OpenAI": {
        "api_key": "AZURE_OPENAI_API_KEY",
        "endpoint": "AZURE_OPENAI_ENDPOINT",
        "deployment": "AZURE_OPENAI_DEPLOYMENT",
        "api_version": "AZURE_OPENAI_API_VERSION",
    },
    "Claude (Anthropic)": {
        "api_key": "ANTHROPIC_API_KEY",
        "model": "ANTHROPIC_MODEL",
    },
    "Google Gemini": {
        "api_key": "GOOGLE_API_KEY",
        "model": "GOOGLE_MODEL",
    },
}

# -------------------------
# 内部ヘルパ
# -------------------------

def _env_default(provider: str, key: str) -> str:
    """Return env var for provider/key or empty."""
    return os.getenv(_ENV.get(provider, {}).get(key, ""), "")


def _cfg() -> dict:
    """Session‑stored config (may be empty)."""
    return st.session_state.get("provider_cfg", {})


def _edit_form(init: dict) -> tuple[bool, bool, dict]:
    """Render edit UI → (save_clicked, cancel_clicked, cfg_dict)."""
    prev_provider = init.get("provider", _PROVIDERS[0])

    st.sidebar.markdown("### Edit LLM Settings")
    provider = st.sidebar.selectbox(
        "Provider",
        _PROVIDERS,
        index=_PROVIDERS.index(prev_provider),
        key="__prov_sel",
    )

    cfg: dict = {"provider": provider}
    for key, label, is_pw in _FIELDS[provider]:
        # Use previous value only if still same provider; else ignore it.
        prev_val = init.get(key, "") if prev_provider == provider else ""
        default_val = prev_val or _env_default(provider, key)

        # Azure deployment special default
        if not default_val and provider == "Azure OpenAI" and key == "deployment":
            default_val = "gpt-4o"

        cfg[key] = st.sidebar.text_input(
            label,
            value=default_val,
            type="password" if is_pw else "default",
            key=f"__{key}",
        )

    col1, col2 = st.sidebar.columns(2)
    save = col1.button("💾 Save", use_container_width=True)
    cancel = col2.button("✖ Cancel", use_container_width=True)
    return save, cancel, cfg

# -------------------------
# 公開関数
# -------------------------

def provider_settings() -> dict | None:
    ss = st.session_state
    st.sidebar.header("LLM Provider")

    # 初期化: env defaults を反映した cfg を作成
    if "provider_cfg" not in ss:
        base_prov = _PROVIDERS[0]
        env_cfg = {"provider": base_prov}
        for key, _, _ in _FIELDS[base_prov]:
            env_cfg[key] = _env_default(base_prov, key)
        ss.provider_cfg = env_cfg

    # 編集モード判定（API キーが無い場合 True）
    if "editing_llm" not in ss:
        ss.editing_llm = not bool(_cfg().get("api_key"))

    # ============= 編集中 =============
    if ss.editing_llm:
        save, cancel, new_cfg = _edit_form(_cfg())

        if save:
            ss.provider_cfg = new_cfg  # 保存
            ss.editing_llm = False
            st.toast("LLM settings saved!", icon="✅")
        elif cancel:
            ss.editing_llm = False
        return None  # 編集中は設定を返さない

    # ============= サマリ表示 =============
    cfg = _cfg()
    if not cfg.get("api_key"):
        st.sidebar.warning("No LLM settings.")
        if st.sidebar.button("Edit"):
            ss.editing_llm = True
            st.rerun()
        return None

    prov = cfg["provider"]
    if prov == "OpenAI":
        summary = f"**Model**: {cfg['model']}"
    elif prov == "OpenAI Compatible":
        summary = f"**Endpoint**: {cfg['endpoint']}  \n**Model**: {cfg['model']}"
    elif prov == "Azure OpenAI":
        summary = (
            f"**Endpoint**: {cfg['endpoint']}  \n"
            f"**Deployment**: {cfg['deployment']}  \n"
            f"**Version**: {cfg['api_version']}"
        )
    elif prov == "Google Gemini":
        summary = f"**Model**: {cfg['model']}"
    else:  # Claude
        summary = f"**Model**: {cfg['model']}"

    st.sidebar.success("LLM settings loaded")
    st.sidebar.markdown(summary)

    if st.sidebar.button("Edit", key="edit_llm"):
        st.session_state.editing_llm = True   # フラグを立てる
        st.rerun()               # ← 即再実行で編集画面に切替
    return cfg
