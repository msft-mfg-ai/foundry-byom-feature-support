"""Read-only retrieval probe for a preconfigured APIM-compatible test KB."""

from urllib.parse import quote, urlparse

import pytest
import requests
from azure.identity import DefaultAzureCredential


@pytest.mark.not_confirmed
@pytest.mark.needs_env
def test_apim_compatible_knowledge_base(require_env):
    endpoint = require_env("AZURE_AI_SEARCH_ENDPOINT").rstrip("/")
    name = require_env("KNOWLEDGE_BASE_APIM_NAME")
    query = require_env("FOUNDRY_IQ_TEST_QUERY")
    assert urlparse(endpoint).scheme == "https", "Search endpoint must use HTTPS."
    resource = f"{endpoint}/knowledgebases('{quote(name, safe='')}')"
    params = {"api-version": "2026-11-01-preview"}
    with DefaultAzureCredential() as credential, requests.Session() as session:
        session.headers["Authorization"] = "Bearer " + credential.get_token("https://search.azure.com/.default").token
        definition = session.get(resource, params=params, timeout=30)
        assert definition.status_code == 200, f"KB GET HTTP {definition.status_code}"
        models = definition.json().get("models") or []
        assert any(model.get("kind") == "openAICompatible" for model in models), (
            "The configured test knowledge base does not use openAICompatible."
        )
        response = session.post(
            resource + "/retrieve",
            params=params,
            json={
                "messages": [{"role": "user", "content": [{"type": "text", "text": query}]}],
                "retrievalReasoningEffort": {"kind": "low"},
                "outputMode": "extractiveData",
                "includeActivity": True,
            },
            timeout=120,
        )
        # A gateway error may echo secret authentication fields. Log only status/code.
        assert response.status_code == 200, f"KB retrieve HTTP {response.status_code}"
        body = response.json()
        activity = body.get("activity") or []
        assert any(item.get("type") == "modelQueryPlanning" for item in activity), (
            "Retrieval did not exercise the configured planning model."
        )
        assert body.get("references"), "No retrieved references."
        assert body.get("response"), "No retrieval response."
        print(f"KB_APIM_EVIDENCE HTTP=200 modelQueryPlanning=True references={len(body['references'])}")
