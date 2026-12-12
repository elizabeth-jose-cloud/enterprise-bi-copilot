"""
Enterprise BI & Data Analytics Multi-Agent Command Center
Powered by LangGraph + Groq (openai/gpt-oss-120b) + Streamlit
"""

from __future__ import annotations

import streamlit as st

from src.config import GROQ_MODEL, get_groq_api_key
from src.graph import SPECIALIST_LABELS, build_bi_graph

st.set_page_config(
    page_title="Enterprise BI Multi-Agent Copilot",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRESET_SCENARIOS = {
    "Custom Request": "",
    "🔥 8 AM Revenue Dashboard Timeout + 429 API + Failed PDF Exports": (
        "Our Executive Revenue Dashboard is timing out during the 8:00 AM scheduled refresh "
        "(DM_GWPipeline_Gateway_TimeoutError). Downstream scheduled PDF exports to leadership are "
        "either arriving with stale data or failing, and our Python automation script triggering "
        "dataset refreshes via REST API is getting HTTP 429 Too Many Requests. Concurrent users "
        "are ~140 with 15-minute refresh intervals. Diagnose root causes, tune the SQL/DAX layer, "
        "fix the REST API script, and recommend admin/SLA guardrails."
    ),
    "⚡ Slow Semantic Model & Capacity OOM": (
        "Finance analysts report that the Global P&L dashboard visuals take 45+ seconds to load and "
        "occasionally fail with OOM_CAPACITY during month-end close. Queries use SELECT * from a "
        "900M-row fact table with bi-directional filters. How should we tune the model, isolate "
        "capacity, and protect month-end reporting SLAs?"
    ),
    "🔐 Service Principal 403 Forbidden on REST API Refresh": (
        "We migrated our CI/CD pipeline to a new Service Principal to trigger dataset refreshes and "
        "export reports via REST API, but every call returns HTTP 403 Forbidden. Workspace admins "
        "say permissions were granted. Audit what could be missing in tenant/RBAC settings and "
        "provide a resilient OAuth2 + async polling Python pattern."
    ),
}


@st.cache_resource
def get_compiled_graph():
    return build_bi_graph()


def render_langgraph_topology() -> None:
    """Render the LangGraph topology as a self-contained SVG in the sidebar bottom corner."""
    mermaid_code = get_compiled_graph().get_graph().draw_mermaid()
    svg = """
    <div style="background:#0F172A;border:1px solid #334155;border-radius:10px;padding:8px;">
      <svg viewBox="0 0 260 350" width="100%" xmlns="http://www.w3.org/2000/svg"
           style="font-family:system-ui,-apple-system,sans-serif;">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#94A3B8"/>
          </marker>
          <marker id="arrow-loop" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#F59E0B"/>
          </marker>
        </defs>

        <!-- __start__ -->
        <rect x="78" y="10" width="104" height="28" rx="14"
              fill="none" stroke="#60A5FA" stroke-width="1.5"/>
        <text x="130" y="28" text-anchor="middle" fill="#BFDBFE" font-size="11" font-weight="600">__start__</text>

        <!-- Edge: start -> supervisor_planner -->
        <line x1="130" y1="38" x2="130" y2="62" stroke="#94A3B8" stroke-width="1.5" marker-end="url(#arrow)"/>

        <!-- supervisor_planner -->
        <rect x="35" y="64" width="190" height="36" rx="8"
              fill="#1E293B" stroke="#3B82F6" stroke-width="1.5"/>
        <text x="130" y="81" text-anchor="middle" fill="#F8FAFC" font-size="11" font-weight="600">supervisor_planner</text>
        <text x="130" y="94" text-anchor="middle" fill="#94A3B8" font-size="9">Triage &amp; plan (strict JSON)</text>

        <!-- Edge: supervisor -> run_specialist (dashed Send) -->
        <line x1="130" y1="100" x2="130" y2="128" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arrow)"/>
        <text x="138" y="118" fill="#94A3B8" font-size="8.5">Send()</text>

        <!-- run_specialist -->
        <rect x="28" y="130" width="204" height="44" rx="8"
              fill="#172554" stroke="#60A5FA" stroke-width="1.5"/>
        <text x="130" y="149" text-anchor="middle" fill="#F8FAFC" font-size="11" font-weight="600">run_specialist (parallel)</text>
        <text x="130" y="164" text-anchor="middle" fill="#93C5FD" font-size="8.5">Troubleshoot • Tune • Report • Admin • API</text>

        <!-- Edge: run_specialist -> synthesizer -->
        <line x1="130" y1="174" x2="130" y2="198" stroke="#94A3B8" stroke-width="1.5" marker-end="url(#arrow)"/>

        <!-- synthesizer -->
        <rect x="45" y="200" width="170" height="36" rx="8"
              fill="#1E293B" stroke="#38BDF8" stroke-width="1.5"/>
        <text x="130" y="217" text-anchor="middle" fill="#F8FAFC" font-size="11" font-weight="600">synthesizer</text>
        <text x="130" y="230" text-anchor="middle" fill="#94A3B8" font-size="9">Merge executive brief</text>

        <!-- Edge: synthesizer -> quality_reviewer -->
        <line x1="130" y1="236" x2="130" y2="260" stroke="#94A3B8" stroke-width="1.5" marker-end="url(#arrow)"/>

        <!-- quality_reviewer -->
        <rect x="38" y="262" width="184" height="36" rx="8"
              fill="#1E293B" stroke="#F59E0B" stroke-width="1.5"/>
        <text x="130" y="279" text-anchor="middle" fill="#F8FAFC" font-size="11" font-weight="600">quality_reviewer</text>
        <text x="130" y="292" text-anchor="middle" fill="#FCD34D" font-size="9">Maker-Checker (score 1–10)</text>

        <!-- Revision loop: quality_reviewer -> synthesizer -->
        <path d="M 222 280 L 246 280 L 246 218 L 217 218"
              fill="none" stroke="#F59E0B" stroke-width="1.4" stroke-dasharray="4,3" marker-end="url(#arrow-loop)"/>
        <text x="242" y="252" text-anchor="end" fill="#FCD34D" font-size="8" transform="rotate(-90 242 252)">revise</text>

        <!-- Edge: quality_reviewer -> __end__ -->
        <line x1="130" y1="298" x2="130" y2="316" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arrow)"/>

        <!-- __end__ -->
        <rect x="78" y="318" width="104" height="26" rx="13"
              fill="#312E81" stroke="#818CF8" stroke-width="1.5"/>
        <text x="130" y="335" text-anchor="middle" fill="#E0E7FF" font-size="11" font-weight="600">__end__</text>
      </svg>
    </div>
    """
    with st.expander("🕸️ View LangGraph Topology", expanded=True):
        st.markdown(svg, unsafe_allow_html=True)
        with st.popover("View Raw Mermaid"):
            st.code(mermaid_code, language="mermaid")


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown("## 📊 BI Command Center")
        st.caption(f"Model: `{GROQ_MODEL}` via Groq")

        if get_groq_api_key():
            st.success("Groq API Key: Connected", icon="✅")
        else:
            st.error("Groq API Key: Missing", icon="🚨")
            st.info(
                "Add `GROQ_API_KEY` to `.streamlit/secrets.toml` locally "
                "or in Streamlit Cloud **App Settings → Secrets**."
            )

        st.divider()
        platform = st.selectbox(
            "BI Platform Context",
            [
                "Power BI / Microsoft Fabric",
                "Tableau Server / Tableau Cloud",
                "Looker",
                "Apache Superset",
                "Multi-Platform Enterprise BI",
            ],
        )

        st.divider()
        st.markdown("### Multi-Agent Architecture")
        st.markdown(
            """
1. **Supervisor Planner** — Triages & decomposes into sub-domains  
2. **Parallel Specialists** (`Send` fan-out):
   - 🔍 Troubleshooting
   - ⚡ Performance Tuning
   - 📈 Enterprise Reporting
   - 🛡️ BI Administration
   - 🔌 REST API Integration
3. **Executive Synthesizer** — Merges into one remediation brief  
4. **Maker-Checker Reviewer** — Audits quality & triggers revision if needed
"""
        )

        st.divider()
        scenario_choice = st.selectbox("Load Preset Incident", list(PRESET_SCENARIOS.keys()))
        if scenario_choice != "Custom Request" and st.button("Load Scenario into Editor", use_container_width=True):
            st.session_state["request_input"] = PRESET_SCENARIOS[scenario_choice]
            st.rerun()

        st.divider()
        render_langgraph_topology()

    return platform


def main() -> None:
    platform_context = render_sidebar()

    st.title("Enterprise BI & Data Analytics Multi-Agent Copilot")
    st.markdown(
        "Automated root-cause triage, SQL/DAX performance tuning, reporting SLA governance, "
        "RBAC administration, and REST API integration — orchestrated in parallel with **LangGraph** "
        "and **Groq `openai/gpt-oss-120b`**."
    )

    if "request_input" not in st.session_state:
        st.session_state["request_input"] = PRESET_SCENARIOS[
            "🔥 8 AM Revenue Dashboard Timeout + 429 API + Failed PDF Exports"
        ]

    request_text = st.text_area(
        "Describe your BI incident, performance bottleneck, or integration challenge:",
        key="request_input",
        height=140,
        placeholder="e.g., Executive dashboard is timing out during 8 AM refresh and REST API returns 429...",
    )

    col_run, col_clear = st.columns([3, 1])
    with col_run:
        run_clicked = st.button("🚀 Run Multi-Agent Investigation", type="primary", use_container_width=True)
    with col_clear:
        if st.button("Clear", use_container_width=True):
            st.session_state["request_input"] = ""
            st.session_state.pop("last_result", None)
            st.rerun()

    if run_clicked:
        if not request_text.strip():
            st.warning("Please enter a BI incident or architecture request first.")
            return
        if not get_groq_api_key():
            st.error("Missing `GROQ_API_KEY`. Configure `.streamlit/secrets.toml` or Streamlit Cloud Secrets.")
            return

        graph = get_compiled_graph()
        initial_state = {
            "request": request_text.strip(),
            "platform_context": platform_context,
            "incident_title": "",
            "severity": "Medium",
            "triage_summary": "",
            "tasks": [],
            "specialist_results": [],
            "draft_brief": "",
            "review_approved": False,
            "review_score": 0,
            "review_critique": "",
            "revision_count": 0,
        }

        with st.status("Running Supervisor → Parallel Specialists → Synthesizer → Maker-Checker...", expanded=True) as status:
            st.write("🧠 **Supervisor Planner** analyzing sub-domains and dispatching specialists...")
            result = graph.invoke(initial_state)
            dispatched_names = ", ".join(
                SPECIALIST_LABELS.get(t["specialist"], t["specialist"]) for t in result.get("tasks", [])
            )
            st.write(f"⚡ **Parallel Specialists completed:** {dispatched_names}")
            st.write(
                f"🔍 **Maker-Checker Review:** Score {result.get('review_score', 0)}/10 "
                f"({'Approved' if result.get('review_approved') else 'Revised'})"
            )
            status.update(label="Multi-Agent Investigation Complete!", state="complete", expanded=False)

        st.session_state["last_result"] = result

    result = st.session_state.get("last_result")
    if result:
        st.divider()
        st.subheader(f"📋 {result.get('incident_title', 'BI Investigation Brief')}")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Severity", result.get("severity", "N/A"))
        m2.metric("Specialists Dispatched", len(result.get("tasks", [])))
        m3.metric("Maker-Checker Score", f"{result.get('review_score', 0)} / 10")
        m4.metric("Review Passes", result.get("revision_count", 1))

        tab_brief, tab_specialists, tab_audit = st.tabs(
            ["📄 Executive Remediation Brief", "🤖 Parallel Specialist Reports", "🧭 Supervisor & Maker-Checker Audit"]
        )

        with tab_brief:
            brief_md = result.get("draft_brief", "")
            st.markdown(brief_md)
            st.download_button(
                label="⬇️ Download Brief as Markdown",
                data=brief_md,
                file_name="bi_remediation_brief.md",
                mime="text/markdown",
            )

        with tab_specialists:
            for item in result.get("specialist_results", []):
                with st.expander(f"{item['label']} — completed in {item['elapsed_sec']}s", expanded=True):
                    st.caption(f"**Assigned Sub-Task:** {item['sub_task']}")
                    st.markdown(item["output"])

        with tab_audit:
            st.markdown("#### Supervisor Triage Strategy")
            st.info(result.get("triage_summary", ""))
            for t in result.get("tasks", []):
                st.markdown(
                    f"- **{SPECIALIST_LABELS.get(t['specialist'], t['specialist'])}**: {t['sub_task']} "
                    f"*(Rationale: {t['rationale']})*"
                )

            st.markdown("#### Maker-Checker Quality Review")
            badge = "✅ Approved" if result.get("review_approved") else "🔁 Revised"
            st.markdown(f"**Status:** {badge} | **Score:** {result.get('review_score', 0)}/10")
            st.write(result.get("review_critique", ""))


if __name__ == "__main__":
    main()
