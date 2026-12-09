"""Verify a browser action, not just text about a well-known website."""

import pytest

from _quality import cleanup
from _shared import make_prompt_agent_with_tools


@pytest.mark.not_confirmed
@pytest.mark.needs_env
def test_browser_automation(project, aoai, cfg, unique_agent_name, require_env):
    connection = require_env("BROWSER_AUTOMATION_PROJECT_CONNECTION_ID")
    try:
        from azure.ai.projects.models import (
            BrowserAutomationTool,
            BrowserAutomationToolConnectionParameters,
            BrowserAutomationToolParameters,
        )
    except ImportError:
        pytest.skip("BrowserAutomationTool requires azure-ai-projects>=2.8.0")
    name = unique_agent_name("byom-browser")
    try:
        agent = make_prompt_agent_with_tools(
            project,
            name,
            [BrowserAutomationTool(browser_automation=BrowserAutomationToolParameters(
                connection=BrowserAutomationToolConnectionParameters(project_connection_id=connection),
            ))],
            instructions="Use the browser for the task; do not answer from prior knowledge.",
            cfg=cfg,
            kind="static",
        )
        response = aoai.with_options(timeout=180, max_retries=0).responses.create(
            extra_body={"agent_reference": {"name": agent.name, "type": "agent_reference"}},
            input="Use Browser Automation to visit https://example.com and report the page title.",
        )
        actions = [item for item in response.output if item.type == "remote_function_call"]
        assert response.status == "completed" and actions, "No browser action was recorded."
        assert all(getattr(action, "status", None) == "completed" for action in actions), "Browser action failed."
        assert "Example Domain" in response.output_text
        print(f"BROWSER_EVIDENCE completed_actions={len(actions)} title_verified=True")
    finally:
        cleanup(project.agents.delete, agent_name=name, force=True)
