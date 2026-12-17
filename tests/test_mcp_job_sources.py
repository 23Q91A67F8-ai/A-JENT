"""Unit tests for the public job-platform MCP adapter."""
from types import SimpleNamespace
from unittest.mock import patch

from a_jent import job_sources
from a_jent import mcp_job_sources as mcp


def test_normalize_mcp_job_maps_provider_record_to_existing_contract():
    job = mcp.normalize_mcp_job(
        {
            "id": "abc-123",
            "title": "Junior Python Engineer",
            "company_name": "Example Labs",
            "job_url": "https://jobs.example.test/abc-123",
            "location": {"name": "Hyderabad, India"},
            "description": "<p>Python and Flask development</p>",
            "published_at": "2026-12-01",
        },
        "greenhouse",
    )

    assert job == {
        "id": "mcp_greenhouse_abc-123",
        "title": "Junior Python Engineer",
        "company": "Example Labs",
        "url": "https://jobs.example.test/abc-123",
        "location": "Hyderabad, India",
        "description": "Python and Flask development",
        "source": "Greenhouse (MCP)",
        "posted_at": "2026-12-01",
    }


def test_normalize_mcp_job_rejects_missing_title_or_non_public_url():
    assert mcp.normalize_mcp_job({"url": "https://example.test/job"}, "remotive") is None
    assert mcp.normalize_mcp_job(
        {"title": "Python Developer", "url": "javascript:alert(1)"},
        "remotive",
    ) is None


def test_extract_records_unwraps_structured_job_results():
    assert mcp._records_from_payload({
        "data": {"jobs": [{"title": "Python", "url": "https://example.test/job"}]}
    }) == [{"title": "Python", "url": "https://example.test/job"}]


def test_tool_arguments_follow_advertised_schema_and_require_company_slug():
    tool = SimpleNamespace(inputSchema={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "location": {"type": "string"},
            "company_slug": {"type": "string"},
            "limit": {"type": "integer"},
        },
        "required": ["query", "company_slug"],
    })

    assert mcp._build_tool_arguments(
        tool, "greenhouse", "data analyst", "India", None
    ) is None
    args = mcp._build_tool_arguments(
        tool, "greenhouse", "data analyst", "India", "acme"
    )
    assert args["query"] == "data analyst"
    assert args["location"] == "India"
    assert args["company_slug"] == "acme"
    assert args["limit"] == 50


def test_mcp_status_never_exposes_api_key():
    with patch.dict("os.environ", {
        "JOBS_MCP_ENABLED": "true",
        "JOBS_MCP_URL": "https://mcp.example.test/mcp",
        "JOBS_MCP_API_KEY": "do-not-return-this",
    }, clear=False):
        status = mcp.mcp_status()

    assert status["configured"] is True
    assert status["authentication_configured"] is True
    assert "do-not-return-this" not in repr(status)


def test_disabled_mcp_does_not_attempt_network_connection():
    with patch.dict("os.environ", {"JOBS_MCP_ENABLED": "false"}, clear=False):
        jobs, counts = mcp.fetch_mcp_jobs()
    assert jobs == []
    assert counts == {}


def test_job_acquisition_uses_mcp_for_supported_platforms_when_enabled():
    mcp_job = {
        "id": "mcp_remotive_1",
        "title": "Python Engineer",
        "company": "Example",
        "url": "https://example.test/job/1",
        "location": "Remote",
        "description": "Python",
        "source": "Remotive (MCP)",
        "posted_at": "",
    }
    with patch.object(job_sources, "mcp_status", return_value={"enabled": True}), \
         patch.object(job_sources, "fetch_mcp_jobs", return_value=(
             [mcp_job],
             {"Remotive": 1, "Himalayas": 0, "Greenhouse": 0, "Lever": 0, "Ashby": 0},
         )), \
         patch.object(job_sources, "fetch_remoteok", return_value=[]), \
         patch.object(job_sources, "fetch_arbeitnow", return_value=[]), \
         patch.object(job_sources, "fetch_jobicy", return_value=[]), \
         patch.object(job_sources, "fetch_hn_whoishiring", return_value=[]), \
         patch.object(job_sources, "fetch_wwr_rss", return_value=[]), \
         patch.object(job_sources, "fetch_linkedin_rss", return_value=[]), \
         patch.object(job_sources, "fetch_himalayas") as himalayas, \
         patch.object(job_sources, "fetch_remotive") as remotive, \
         patch.object(job_sources, "fetch_greenhouse") as greenhouse, \
         patch.object(job_sources, "fetch_lever") as lever, \
         patch.object(job_sources, "fetch_browser_sources", return_value=([], {})):
        jobs, counts = job_sources.fetch_all_sources(
            greenhouse_slugs=["acme"],
            lever_slugs=["example"],
            browser_enabled=False,
        )

    assert jobs == [mcp_job]
    assert counts["Remotive"] == 1
    himalayas.assert_not_called()
    remotive.assert_not_called()
    greenhouse.assert_not_called()
    lever.assert_not_called()



def test_tool_policy_rejects_write_tools_even_when_they_mention_jobs():
    search = SimpleNamespace(name="remotive_search_jobs", inputSchema={"type": "object"}, annotations={"readOnlyHint": True})
    apply_tool = SimpleNamespace(name="remotive_apply_to_job", inputSchema={"type": "object"})
    delete_tool = SimpleNamespace(name="himalayas_delete_saved_jobs", inputSchema={"type": "object"})
    assert mcp._tool_is_allowed(search, "remotive") is True
    assert mcp._tool_is_allowed(apply_tool, "remotive") is False
    assert mcp._tool_is_allowed(delete_tool, "himalayas") is False


def test_tool_policy_honors_mcp_read_only_annotations(monkeypatch):
    safe = SimpleNamespace(
        name="remotive_search_jobs",
        inputSchema={"type": "object"},
        annotations={"readOnlyHint": True, "destructiveHint": False},
    )
    unsafe = SimpleNamespace(
        name="remotive_search_jobs",
        inputSchema={"type": "object"},
        annotations={"readOnlyHint": False, "destructiveHint": False},
    )
    monkeypatch.setenv("JOBS_MCP_ALLOWED_TOOLS", "remotive_search_jobs")
    assert mcp._tool_is_allowed(safe, "remotive") is True
    assert mcp._tool_is_allowed(unsafe, "remotive") is False


def test_tool_policy_supports_exact_deployment_allowlist(monkeypatch):
    tool = SimpleNamespace(name="remotive_search_jobs", inputSchema={"type": "object"})
    monkeypatch.setenv("JOBS_MCP_ALLOWED_TOOLS", "remotive_search_jobs")
    assert mcp._tool_is_allowed(tool, "remotive") is True
    assert mcp._tool_is_allowed(
        SimpleNamespace(name="remotive_list_jobs", inputSchema={"type": "object"}),
        "remotive",
    ) is False


def test_tool_arguments_reject_type_mismatch_and_out_of_enum_values():
    wrong_type = SimpleNamespace(inputSchema={
        "type": "object",
        "properties": {"query": {"type": "integer"}},
        "required": ["query"],
    })
    assert mcp._build_tool_arguments(wrong_type, "remotive", "python", "India", None) is None

    enum_mismatch = SimpleNamespace(inputSchema={
        "type": "object",
        "properties": {"query": {"type": "string", "enum": ["java"]}},
        "required": ["query"],
    })
    assert mcp._build_tool_arguments(enum_mismatch, "remotive", "python", "India", None) is None


def test_exact_allowlist_cannot_override_destructive_tool_ban(monkeypatch):
    monkeypatch.setenv("JOBS_MCP_ALLOWED_TOOLS", "remotive_apply_to_job")
    tool = SimpleNamespace(name="remotive_apply_to_job", inputSchema={"type": "object"})
    assert mcp._tool_is_allowed(tool, "remotive") is False


def test_unannotated_tool_requires_exact_allowlist(monkeypatch):
    monkeypatch.delenv("JOBS_MCP_ALLOWED_TOOLS", raising=False)
    tool = SimpleNamespace(name="remotive_search_jobs", inputSchema={"type": "object"})
    assert mcp._tool_is_allowed(tool, "remotive") is False


def test_mcp_enabled_is_exclusive_and_never_falls_back_to_direct_or_browser_sources():
    mcp_job = {
        "id": "mcp_remotive_2",
        "title": "Data Engineer",
        "company": "Example",
        "url": "https://example.test/jobs/2",
        "location": "India",
        "description": "Python and SQL",
        "source": "Remotive (MCP)",
        "posted_at": "",
    }
    with patch.object(job_sources, "mcp_status", return_value={"enabled": True}), \
         patch.object(job_sources, "fetch_mcp_jobs", return_value=([mcp_job], {"Remotive": 1})), \
         patch.object(job_sources, "fetch_remoteok") as remoteok, \
         patch.object(job_sources, "fetch_arbeitnow") as arbeitnow, \
         patch.object(job_sources, "fetch_jobicy") as jobicy, \
         patch.object(job_sources, "fetch_himalayas") as himalayas, \
         patch.object(job_sources, "fetch_remotive") as remotive, \
         patch.object(job_sources, "fetch_hn_whoishiring") as hn, \
         patch.object(job_sources, "fetch_wwr_rss") as rss, \
         patch.object(job_sources, "fetch_linkedin_rss") as linkedin, \
         patch.object(job_sources, "fetch_greenhouse") as greenhouse, \
         patch.object(job_sources, "fetch_lever") as lever, \
         patch.object(job_sources, "fetch_browser_sources") as browser:
        jobs, counts = job_sources.fetch_all_sources(
            greenhouse_slugs=["acme"],
            lever_slugs=["example"],
            browser_enabled=True,
        )

    assert jobs == [mcp_job]
    assert counts == {"Remotive": 1}
    for adapter in (
        remoteok, arbeitnow, jobicy, himalayas, remotive, hn, rss,
        linkedin, greenhouse, lever, browser,
    ):
        adapter.assert_not_called()
