"""Quality rubric scoring with a gateway-prefixed judge deployment."""

import pytest

from _quality import run_rubric


@pytest.mark.supported
def test_quality_rubric(project, aoai, static_model, require_env):
    require_env("EVAL_JUDGE_MODEL")
    run_rubric(
        project,
        aoai.with_options(timeout=30, max_retries=0),
        category="quality",
        definition={
            "scoring": {"mode": "likert"},
            "dimensions": [
                {"id": "accuracy", "description": "The answer states that 2+2 is 4.", "weight": 10}
            ],
        },
        rows=[{"query": "What is 2+2?", "response": "4"}],
        judge=static_model("EVAL_JUDGE_MODEL"),
    )
