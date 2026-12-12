"""
Specialized diagnostic and advisory tools for the 5 BI & Data Analytics sub-domains:
1. Troubleshooting
2. Performance Tuning
3. Enterprise Reporting
4. Administration
5. REST API Integration
"""

from __future__ import annotations

from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# 1. Troubleshooting Tools
# ---------------------------------------------------------------------------
@tool
def lookup_bi_error_code(error_code: str) -> str:
    """Look up known Enterprise BI, Gateway, Database, and HTTP error codes with root-cause hints."""
    code = error_code.strip().upper()
    catalog = {
        "429": (
            "HTTP 429 Too Many Requests: API or BI service rate-limit exceeded. "
            "Common causes: unthrottled polling loops, bursty parallel dataset refreshes, "
            "or shared service principal hitting tenant-level concurrency caps."
        ),
        "403": (
            "HTTP 403 Forbidden: Authenticated caller lacks required workspace role, "
            "API permission scope (e.g., Dataset.ReadWrite.All), or tenant admin setting "
            "allowing service principals to use BI REST APIs is disabled."
        ),
        "401": (
            "HTTP 401 Unauthorized: Expired or invalid OAuth2 bearer token, wrong audience/resource URI, "
            "or expired client secret on the service principal."
        ),
        "504": (
            "HTTP 504 Gateway Timeout: Upstream query or gateway mashup exceeded proxy timeout. "
            "Usually caused by unindexed SQL joins, missing incremental refresh, or saturated gateway nodes."
        ),
        "GATEWAY_TIMEOUT": (
            "DM_GWPipeline_Gateway_TimeoutError: On-premises data gateway failed to receive a response "
            "within the command timeout. Check gateway CPU/RAM saturation, network latency, and source query plan."
        ),
        "OOM_CAPACITY": (
            "Memory / Capacity Limit Exceeded: Semantic model refresh or concurrent DAX/MDX queries "
            "exceeded workspace memory allocation. Enable incremental refresh and reduce high-cardinality columns."
        ),
    }
    for key, detail in catalog.items():
        if key in code or code in key:
            return detail
    return (
        f"General diagnostic for '{error_code}': Inspect gateway mashup logs, verify source credential "
        "validity, check concurrent refresh queue depth, and correlate timestamp with capacity metrics."
    )


@tool
def inspect_refresh_pipeline(dataset_name: str) -> str:
    """Inspect typical enterprise BI refresh pipeline stages and failure points for a dataset."""
    return (
        f"Pipeline trace for '{dataset_name}': "
        "Stage 1 (Source Extract & Gateway) -> check connection pooling & query folding; "
        "Stage 2 (Transform / Mashup) -> check memory spikes from non-folded merges; "
        "Stage 3 (Semantic Model Load) -> check partition sizing & dictionary encoding; "
        "Stage 4 (Downstream Cache & Subscriptions) -> verify post-refresh trigger completion."
    )


# ---------------------------------------------------------------------------
# 2. Performance Tuning Tools
# ---------------------------------------------------------------------------
@tool
def analyze_query_bottleneck(query_or_symptom: str) -> str:
    """Analyze SQL, DAX, or BI query symptoms and return concrete performance tuning recommendations."""
    text = query_or_symptom.lower()
    findings: list[str] = []

    if "select *" in text or "wide" in text or "columns" in text:
        findings.append(
            "Projection bloat: Replace SELECT * with explicit required columns to cut I/O and semantic dictionary size."
        )
    if "timeout" in text or "slow" in text or "8 am" in text or "refresh" in text:
        findings.append(
            "Refresh contention & scan cost: Partition large fact tables by date, enable Incremental Refresh, "
            "and add covering composite indexes on filter + join keys."
        )
    if "dax" in text or "filter" in text or "visual" in text or "dashboard" in text:
        findings.append(
            "Semantic/DAX optimization: Avoid row-by-row iterators over large fact tables, eliminate bi-directional "
            "cross-filtering where single-direction suffices, and pre-aggregate high-grain metrics."
        )
    if "join" in text or "merge" in text:
        findings.append(
            "Join pushdown: Ensure transformations fold back to the source warehouse rather than executing in BI mashup memory."
        )

    if not findings:
        findings.append(
            "Standard tuning checklist: Capture execution plan / query diagnostics, verify SARGable predicates, "
            "update table statistics, and isolate heavy batch refreshes from interactive peak hours."
        )
    return " | ".join(findings)


@tool
def estimate_capacity_headroom(concurrent_users: int, refresh_frequency_mins: int) -> str:
    """Estimate BI capacity contention risk given concurrent interactive users and refresh cadence."""
    if refresh_frequency_mins <= 15 and concurrent_users >= 100:
        risk = "HIGH"
        advice = (
            "Stagger dataset refreshes outside peak hours, move high-frequency tables to DirectQuery/Hybrid "
            "or materialized warehouse views, and enable query result caching."
        )
    elif refresh_frequency_mins <= 60 and concurrent_users >= 50:
        risk = "MODERATE"
        advice = (
            "Use incremental refresh so only recent partitions reprocess, and cap max parallelism per dataset."
        )
    else:
        risk = "LOW"
        advice = "Current concurrency and refresh cadence are within normal capacity bounds; monitor CPU spikes."
    return f"Contention Risk: {risk} (users={concurrent_users}, refresh_every={refresh_frequency_mins}m). {advice}"


# ---------------------------------------------------------------------------
# 3. Enterprise Reporting Tools
# ---------------------------------------------------------------------------
@tool
def check_report_sla_impact(report_name: str) -> str:
    """Assess enterprise reporting SLA, subscription delivery, and stakeholder impact."""
    return (
        f"SLA Assessment for '{report_name}': "
        "1) Verify scheduled PDF/email subscriptions trigger AFTER dataset refresh completion (event-driven, not fixed clock); "
        "2) Confirm fallback/stale-data banner policy if refresh misses SLA window; "
        "3) Validate export concurrency limits so bulk PDF rendering does not starve interactive visuals."
    )


@tool
def audit_semantic_lineage(metric_name: str) -> str:
    """Check semantic layer certification, KPI consistency, and Row-Level Security (RLS) propagation."""
    return (
        f"Lineage check for '{metric_name}': "
        "Ensure single certified golden dataset serves all executive reports, RLS roles are tested with 'View as Role', "
        "and downstream thin reports do not duplicate conflicting calculated measures."
    )


# ---------------------------------------------------------------------------
# 4. Administration Tools
# ---------------------------------------------------------------------------
@tool
def audit_rbac_and_service_principal(workspace_or_role: str) -> str:
    """Audit BI workspace RBAC roles, service principal governance, and tenant security settings."""
    return (
        f"Governance audit for '{workspace_or_role}': "
        "1) Verify Service Principal is in an approved Security Group enabled in Tenant Admin -> Developer Settings; "
        "2) Grant least-privilege Workspace Role (Contributor/Member, avoid unnecessary Admin); "
        "3) Check secret/certificate rotation dates and Gateway Data Source user mappings."
    )


@tool
def recommend_capacity_sku_action(workload_type: str) -> str:
    """Recommend BI capacity governance actions (autoscale, workload isolation, peak scheduling)."""
    return (
        f"Capacity governance for '{workload_type}': "
        "Separate Mission-Critical Executive workspaces onto a dedicated capacity or isolate heavy ETL/dataflows; "
        "configure smoothing/throttling alerts at 80% utilization and set automated capacity pause/scale rules."
    )


# ---------------------------------------------------------------------------
# 5. REST API Integration Tools
# ---------------------------------------------------------------------------
@tool
def diagnose_rest_api_issue(endpoint_or_status: str) -> str:
    """Diagnose BI REST API integration errors (auth scopes, rate limits, async polling, pagination)."""
    text = endpoint_or_status.lower()
    notes: list[str] = []
    if "429" in text or "rate" in text or "throttl" in text:
        notes.append(
            "Implement exponential backoff with jitter respecting Retry-After header; "
            "cache metadata responses and avoid polling refresh status tighter than every 15-30 seconds."
        )
    if "403" in text or "401" in text or "auth" in text or "token" in text:
        notes.append(
            "Use OAuth2 client_credentials flow with correct scope (.default), verify tenant admin API toggle, "
            "and confirm service principal is added as workspace Member/Contributor."
        )
    if "export" in text or "refresh" in text or "async" in text:
        notes.append(
            "Handle 202 Accepted async pattern: trigger job -> read Operation/RequestId -> poll status endpoint until Succeeded/Failed."
        )
    if not notes:
        notes.append(
            "Standard REST checklist: Enforce TLS 1.2+, reuse HTTP session/connection pool, paginate with continuation tokens, "
            "and log x-ms-request-id / correlation headers for supportability."
        )
    return " | ".join(notes)


@tool
def generate_rest_api_pattern(operation: str) -> str:
    """Provide a resilient Python REST API pattern for enterprise BI automation."""
    return (
        f"Recommended Python pattern for '{operation}': "
        "Use requests.Session() with urllib3 Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504], "
        "respect_retry_after_header=True), acquire OAuth2 token via client_credentials with expiry caching, "
        "and poll async 202 jobs with bounded timeout."
    )
