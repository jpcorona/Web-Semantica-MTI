import pytest


@pytest.fixture(autouse=True)
def isolated_files(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("TRACES_PATH", str(tmp_path / "traces.jsonl"))
    monkeypatch.setenv("TICKETS_PATH", str(tmp_path / "tickets.jsonl"))
    return tmp_path
