from aican.tools.behalf_cli import run_behalf_agent


def test_behalf_cli_runner_returns_completed_result():
    res = run_behalf_agent("tbt")
    assert isinstance(res, dict)
    assert res.get("success") is True
    assert res.get("completed") is True
    assert int(res.get("attempts") or 0) >= 1

