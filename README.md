# Enterprise BI & Data Analytics Multi-Agent Copilot

A Streamlit + LangGraph multi-agent system powered by **Groq (`openai/gpt-oss-120b`)** designed for **Business Intelligence & Data Analytics** across 5 sub-domains:
- **Troubleshooting** (gateway errors, refresh pipeline failures, HTTP/DB error diagnostics)
- **Performance Tuning** (SQL/DAX optimization, incremental refresh, capacity headroom)
- **Enterprise Reporting** (SLA impact, scheduled PDF/email delivery, semantic lineage & RLS)
- **Administration** (RBAC, service principals, tenant developer settings, capacity governance)
- **REST API Integration** (OAuth2, `429` rate-limit backoff, async `202` polling, Python snippets)

## Multi-Agent Architecture

```text
START
  │
  ▼
[Supervisor Planner]  ──(structured triage)──▶  Dispatches 1–5 relevant specialists
  │
  ├──▶ [Troubleshooting Specialist]      (parallel via LangGraph Send)
  ├──▶ [Performance Tuning Specialist]   (parallel via LangGraph Send)
  ├──▶ [Enterprise Reporting Specialist] (parallel via LangGraph Send)
  ├──▶ [BI Administration Specialist]    (parallel via LangGraph Send)
  └──▶ [REST API Integration Specialist] (parallel via LangGraph Send)
  │
  ▼
[Executive Synthesizer]
  │
  ▼
[Maker-Checker Quality Reviewer] ──(if gaps found & pass <= 1)──▶ [Executive Synthesizer]
  │
  ▼
 END
```

## Local Setup

1. Install dependencies (Python 3.11+):
   ```bash
   pip install -r requirements.txt
   ```
   Or with `uv`:
   ```bash
   uv venv && uv pip install -r requirements.txt
   ```
2. Configure `.streamlit/secrets.toml`:
   ```toml
   GROQ_API_KEY = "your_groq_api_key"
   ```
3. Run Streamlit:
   ```bash
   streamlit run app.py
   ```

## Deploy to Streamlit Cloud

1. Push this repository to GitHub (`.streamlit/secrets.toml` is gitignored so your key stays private).
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**.
3. Select your GitHub repository, branch (`main`), and main file path (`app.py`).
4. Open **Advanced settings → Secrets** and paste:
   ```toml
   GROQ_API_KEY = "your_groq_api_key"
   ```
5. Click **Deploy**.
