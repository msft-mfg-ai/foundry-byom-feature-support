"""Task-specific rubric scoring with a gateway-prefixed judge."""

import pytest

from _quality import run_evaluation


@pytest.mark.not_confirmed
def test_task_level_rubric(aoai, static_model, require_env):
    require_env("EVAL_JUDGE_MODEL")
    row = {
        "query": "What is 2+2?",
        "response": "4",
        "rubric_dimensions": [
            {"id": "correct_arithmetic", "description": "The answer states that 2+2 is 4."}
        ],
        "expected": [{"annotationId": "arithmetic-1", "output": "4"}],
    }
    run_evaluation(
        aoai.with_options(timeout=30, max_retries=0),
        [{
            "type": "azure_ai_evaluator",
            "name": "task_level_rubric",
            "evaluator_name": "builtin.task_level_rubric",
            "initialization_parameters": {"deployment_name": static_model("EVAL_JUDGE_MODEL")},
            "data_mapping": {key: "{{item." + key + "}}" for key in row},
        }],
        [row],
    )
