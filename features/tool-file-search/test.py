"""BYOM test: tool-file-search

Vector stores are ephemeral OpenAI resources — create + delete one per run
instead of requiring a pre-provisioned store in the environment.
"""
import io
import uuid

import pytest
from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition


@pytest.mark.supported
def test_tool_file_search(project, aoai, static_model, unique_agent_name):
    model = static_model()

    marker = f"AURORA-{uuid.uuid4().hex[:12]}"
    doc = io.BytesIO(f"Project Aurora's verification code is {marker}.\n".encode())
    doc.name = "aurora.txt"
    uploaded = vs = agent = conversation = resp = None
    try:
        uploaded = aoai.files.create(file=doc, purpose="assistants")
        vs = aoai.vector_stores.create(name=f"byom-file-search-{uploaded.id[:8]}")
        attachment = aoai.vector_stores.files.create_and_poll(vector_store_id=vs.id, file_id=uploaded.id)
        assert attachment.status == "completed", f"File indexing status: {attachment.status}"
        agent = project.agents.create_version(
            agent_name=unique_agent_name("byom-tool-file-search"),
            definition=PromptAgentDefinition(
                model=model,
                instructions="You are a concise assistant. Reply in one short sentence.",
                tools=[FileSearchTool(vector_store_ids=[vs.id])],
            ),
        )
        assert agent.id

        conversation = aoai.conversations.create(
            items=[{
                "type": "message",
                "role": "user",
                "content": "Find Project Aurora's verification code in the indexed files and repeat it exactly.",
            }],
        )
        resp = aoai.responses.create(
            conversation=conversation.id,
            extra_body={"agent_reference": {"name": agent.name, "type": "agent_reference"}},
            input="",
            tool_choice="required",
        )
        assert resp.status == "completed", f"Response status: {resp.status}"
        assert any(
            item.type == "file_search_call" and item.status == "completed"
            for item in resp.output
        ), "No completed file_search_call."
        assert marker in resp.output_text, (
            "The response did not contain the verification code stored only in the uploaded file."
        )
        print("FILE_SEARCH_EVIDENCE completed file_search_call; retrieved synthetic verification code")
    finally:
        resources = []
        if resp is not None:
            resources.append((aoai.responses.delete, {"response_id": resp.id}))
        if conversation is not None:
            resources.append((aoai.conversations.delete, {"conversation_id": conversation.id}))
        if agent is not None:
            resources.append((project.agents.delete_version, {
                "agent_name": agent.name, "agent_version": agent.version,
            }))
        if vs is not None:
            resources.append((aoai.vector_stores.delete, {"vector_store_id": vs.id}))
        if uploaded is not None:
            resources.append((aoai.files.delete, {"file_id": uploaded.id}))
        for operation, arguments in resources:
            try:
                operation(**arguments)
            except Exception as error:
                print(f"::warning::File Search cleanup failed: {type(error).__name__}; resources: {arguments}")
