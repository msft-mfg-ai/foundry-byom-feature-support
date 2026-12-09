"""Require a numeric conversation-level score from a BYOM-prefixed judge."""

import pytest

from _quality import run_evaluation


@pytest.mark.supported
def test_conversation_evaluation(aoai, static_model, require_env):
    require_env("EVAL_JUDGE_MODEL")
    run_evaluation(
        aoai.with_options(timeout=30, max_retries=0),
        [{
            "type": "azure_ai_evaluator",
            "name": "conversation_coherence",
            "evaluator_name": "builtin.coherence",
            "initialization_parameters": {"deployment_name": static_model("EVAL_JUDGE_MODEL")},
            "data_mapping": {"messages": "{{item.messages}}"},
        }],
        [{"messages": [
            {"role": "user", "content": "My test marker is BLUE."},
            {"role": "assistant", "content": "Your test marker is BLUE."},
            {"role": "user", "content": "What is my marker?"},
            {"role": "assistant", "content": "BLUE."},
        ]}],
        conversation=True,
    )
