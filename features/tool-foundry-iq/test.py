"""Verify an actual Foundry IQ retrieval call, not just an agent text reply."""

from urllib.parse import urlparse

import pytest

from _quality import cleanup
from _shared import make_prompt_agent_with_tools


@pytest.mark.not_confirmed
@pytest.mark.needs_env
def test_tool_foundry_iq(project, aoai, cfg, unique_agent_name, require_env):
    from azure.ai.projects.models import MCPTool

    url = require_env("FOUNDRY_IQ_MCP_URL")
    connection = require_env("FOUNDRY_IQ_PROJECT_CONNECTION_ID")
    query = require_env("FOUNDRY_IQ_TEST_QUERY")
    expected = require_env("FOUNDRY_IQ_EXPECTED_TEXT")
    path = urlparse(url).path
    assert urlparse(url).scheme == "https" and "/knowledgebases/" in path and path.endswith("/mcp"), (
        "FOUNDRY_IQ_MCP_URL must be the Search knowledge-base MCP endpoint, not a generic Microsoft MCP URL."
    )
    name = unique_agent_name("byom-foundry-iq")
    client = aoai.with_options(timeout=120, max_retries=0)
    try:
        agent = make_prompt_agent_with_tools(
            project,
            name,
            [MCPTool(
                server_label="knowledge_base",
                server_url=url,
                project_connection_id=connection,
                require_approval="never",
                allowed_tools=["knowledge_base_retrieve"],
            )],
            instructions="Use knowledge_base_retrieve to answer. Do not answer from prior knowledge.",
            cfg=cfg,
            kind="static",
        )
        response = client.responses.create(
            extra_body={"agent_reference": {"name": agent.name, "type": "agent_reference"}},
            input=query,
        )
        calls = [
            item for item in response.output
            if item.type == "mcp_call" and getattr(item, "name", None) == "knowledge_base_retrieve"
        ]
        assert response.status == "completed" and calls, "No completed knowledge_base_retrieve call."
        assert all(
            getattr(call, "status", None) == "completed"
            and not getattr(call, "error", None)
            and getattr(call, "output", None)
            for call in calls
        ), (
            "Knowledge-base tool call failed or returned no output."
        )
        assert expected in response.output_text, "The retrieved test fact is missing from the answer."
        print(f"FOUNDRY_IQ_EVIDENCE completed_retrieval_calls={len(calls)} expected_fact=True")
    finally:
        cleanup(project.agents.delete, agent_name=name, force=True)
