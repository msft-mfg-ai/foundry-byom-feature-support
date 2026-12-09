"""Judge a sample with a registered rubric using the documented evaluator API."""

import pytest

from _quality import run_rubric


@pytest.mark.partial
def test_rubric_evaluators(project, aoai, static_model, require_env):
    require_env("EVAL_JUDGE_MODEL")
    run_rubric(
        project,
        aoai.with_options(timeout=30, max_retries=0),
        category="quality",
        definition={
            "scoring": {"mode": "boolean"},
            "dimensions": [{"id": "correct_answer", "description": "The answer states that 2+2 is 4."}],
        },
        rows=[{"query": "What is 2+2?", "response": "4"}],
        judge=static_model("EVAL_JUDGE_MODEL"),
    )
