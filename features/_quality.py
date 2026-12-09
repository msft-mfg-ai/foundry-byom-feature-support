"""Bounded evaluation probes that require scored results, not just job creation."""

import json
import math
import time
import uuid

from openai import NotFoundError


TERMINAL = {"completed", "failed", "cancelled", "canceled"}


def cleanup(operation, **kwargs):
    try:
        operation(**kwargs)
    except Exception as error:
        print(f"::warning::Probe cleanup failed: {type(error).__name__}; resources: {kwargs}")


def rubric_operations(project):
    operations = getattr(project, "evaluators", None)
    return operations if operations is not None else project.beta.evaluators


def run_evaluation(client, criteria, rows, *, conversation=False, timeout=180):
    properties = {}
    for row in rows:
        for key, value in row.items():
            kind = "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "string"
            properties[key] = {"type": kind}
    evaluation = client.evals.create(
        name=f"byom-probe-{uuid.uuid4().hex[:8]}",
        data_source_config={
            "type": "custom",
            "item_schema": {"type": "object", "properties": properties},
            "include_sample_schema": True,
        },
        testing_criteria=criteria,
    )
    run = None
    try:
        kwargs = {"extra_body": {"evaluation_level": "conversation"}} if conversation else {}
        run = client.evals.runs.create(
            eval_id=evaluation.id,
            name=f"byom-run-{uuid.uuid4().hex[:8]}",
            data_source={
                "type": "jsonl",
                "source": {"type": "file_content", "content": [{"item": row} for row in rows]},
            },
            **kwargs,
        )
        deadline = time.monotonic() + timeout
        while run.status not in TERMINAL:
            assert time.monotonic() < deadline, f"Evaluation timed out: {run.id}, status={run.status}"
            time.sleep(min(5, max(0, deadline - time.monotonic())))
            try:
                run = client.evals.runs.retrieve(eval_id=evaluation.id, run_id=run.id)
            except NotFoundError:
                # Run history can lag run creation; retry only within the deadline.
                continue
        assert run.status == "completed", f"Evaluation {run.status}: {run.error}"
        items = list(client.evals.runs.output_items.list(eval_id=evaluation.id, run_id=run.id))
        assert len(items) == len(rows), f"Expected {len(rows)} scored rows, got {len(items)}"
        expected = {criterion["name"] for criterion in criteria}
        evidence = []
        for item in items:
            data = item.model_dump()
            assert data.get("status") == "completed", f"Evaluation item failed: {json.dumps(data)}"
            results = data.get("results") or []
            assert expected <= {result.get("name") for result in results}, (
                f"Missing evaluator results: {json.dumps(data)}"
            )
            for result in results:
                score = result.get("score")
                assert isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score), (
                    f"Evaluator did not return a numeric score: {json.dumps(result)}"
                )
                assert result.get("status", "completed") == "completed", json.dumps(result)
                recorded = {"name": result["name"], "metric": result.get("metric"), "score": score}
                model = (result.get("sample") or {}).get("model")
                if model:
                    recorded["judge_model"] = model
                evidence.append(recorded)
        print(f"EVALUATION_EVIDENCE {json.dumps(evidence)}")
        return evidence
    finally:
        if run is not None and run.status not in TERMINAL:
            cleanup(client.evals.runs.cancel, eval_id=evaluation.id, run_id=run.id)
        cleanup(client.evals.delete, eval_id=evaluation.id)


def run_rubric(project, client, *, category, definition, rows, judge=None, conversation=False):
    operations = rubric_operations(project)
    name = f"byom-rubric-{uuid.uuid4().hex[:8]}"
    evaluator = operations.create_version(
        name=name,
        evaluator_version={
            "name": name,
            "categories": [category],
            "definition": {"type": "rubric", **definition},
        },
    )
    try:
        criterion = {
            "type": "azure_ai_evaluator",
            "name": name,
            "evaluator_name": name,
            "evaluator_version": evaluator.version,
            "data_mapping": {key: "{{item." + key + "}}" for key in rows[0]},
        }
        if judge is not None:
            criterion["initialization_parameters"] = {"deployment_name": judge}
        return run_evaluation(client, [criterion], rows, conversation=conversation)
    finally:
        cleanup(operations.delete_version, name=name, version=evaluator.version)
