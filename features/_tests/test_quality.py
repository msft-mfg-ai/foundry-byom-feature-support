from types import SimpleNamespace

import pytest

from _quality import run_evaluation


def client_for(*, results=(), status="completed"):
    calls = []
    run = SimpleNamespace(id="run-1", status=status, error=None)
    item = SimpleNamespace(model_dump=lambda: {"status": "completed", "results": list(results)})
    runs = SimpleNamespace(
        create=lambda **kwargs: run,
        output_items=SimpleNamespace(list=lambda **kwargs: [item]),
        cancel=lambda **kwargs: calls.append("cancel"),
    )
    client = SimpleNamespace(evals=SimpleNamespace(
        create=lambda **kwargs: SimpleNamespace(id="eval-1"),
        delete=lambda **kwargs: calls.append("delete"),
        runs=runs,
    ))
    return client, calls


@pytest.mark.parametrize("results", [
    [],
    [{"name": "judge", "score": None, "status": "skipped"}],
    [{"name": "judge", "score": 1, "status": "failed"}],
])
def test_completed_run_without_real_scores_fails_and_is_deleted(results):
    client, calls = client_for(results=results)
    with pytest.raises(AssertionError):
        run_evaluation(client, [{"name": "judge"}], [{"query": "test"}])
    assert calls == ["delete"]


def test_scored_result_is_returned_and_deleted():
    client, calls = client_for(results=[{"name": "judge", "score": 1.0, "status": "completed"}])
    results = run_evaluation(client, [{"name": "judge"}], [{"query": "test"}])
    assert results == [{"name": "judge", "metric": None, "score": 1.0}]
    assert calls == ["delete"]


def test_timeout_cancels_before_deleting():
    client, calls = client_for(status="queued")
    with pytest.raises(AssertionError, match="timed out"):
        run_evaluation(client, [{"name": "judge"}], [{"query": "test"}], timeout=0)
    assert calls == ["cancel", "delete"]
