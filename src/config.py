"""
Configuration and Groq model loader for Enterprise BI Multi-Agent Copilot.
Reads GROQ_API_KEY from Streamlit secrets, environment variables, or .env.
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq

GROQ_MODEL = "openai/gpt-oss-120b"

# Load local .env if present (useful for CLI tests outside Streamlit)
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
if _ENV_PATH.exists():
    load_dotenv(_ENV_PATH, override=False)


def get_groq_api_key() -> str:
    """Resolve GROQ_API_KEY from Streamlit secrets or environment variables."""
    try:
        import streamlit as st

        if "GROQ_API_KEY" in st.secrets:
            key = str(st.secrets["GROQ_API_KEY"]).strip()
            if key:
                return key
    except Exception:
        pass

    return os.getenv("GROQ_API_KEY", "").strip()


def get_model(
    temperature: float = 0.0,
    max_tokens: int = 1200,
    reasoning_effort: str = "low",
) -> ChatGroq:
    """
    Return a configured ChatGroq client for openai/gpt-oss-120b.
    Adds headroom to max_tokens so reasoning tokens do not truncate the final answer.
    """
    api_key = get_groq_api_key()
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not configured. Add it to .streamlit/secrets.toml "
            "or Streamlit Cloud App Settings -> Secrets."
        )

    return ChatGroq(
        model=GROQ_MODEL,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens + 700,
        reasoning_effort=reasoning_effort,
        max_retries=6,
    )
