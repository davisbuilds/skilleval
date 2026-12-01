from __future__ import annotations

import json
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from test_runner import route as route

from skilleval import evidence, runner
from skilleval.identity import file_digest


@pytest.mark.parametrize("model", ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol"])
def test_selected_model_reaches_config_broker_and_accounting(
    tmp_path: Path, route: dict[str, Any], monkeypatch: pytest.MonkeyPatch, model: str
) -> None:
    catalog = route["catalog"]
    catalog.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "slug": model,
                        "supported_reasoning_levels": [{"effort": "high"}],
                        "tool_mode": "code_mode_only",
                        "use_responses_lite": True,
                    }
                ]
            }
        )
    )
    digest = file_digest(catalog)
    monkeypatch.setattr(runner, "CATALOG_SHA256", digest)
    observed: dict[str, Any] = {}

    @contextmanager
    def broker(auth: Any, directory: Path, **kwargs: Any) -> Iterator[Any]:
        observed.update(kwargs)
        directory.mkdir(mode=0o700)
        try:
            kwargs["request_observer"](b'{"input": []}')
            yield SimpleNamespace(
                socket_path=directory / "inference.sock",
                clean=True,
                receipts=[
                    {
                        "event": "request",
                        "outcome": "complete",
                        "upstream_status": 200,
                        "request_id": "fixture-request",
                        "model": model,
                        "usage": {"input_tokens": 3, "output_tokens": 2, "total_tokens": 5},
                    }
                ],
            )
        finally:
            directory.rmdir()

    monkeypatch.setattr(runner, "broker_scope", broker)
    source = tmp_path / "source"
    source.mkdir()
    (source / "scenario.json").write_text(json.dumps({"complete_usage": True}))
    captured = evidence.snapshot(source, tmp_path / "input")
    report = runner.run_native(
        tmp_path / "input",
        captured["manifest_sha256"],
        "Inspect the task.",
        tmp_path / "run",
        **route,
        model=model,
        effort="high",
        catalog_sha256=digest,
    )
    assert report["status"] == "completed"
    assert report["model"] == model
    assert report["effort"] == "high"
    assert report["catalog_sha256"] == digest
    assert tomllib.loads(report["native_config"])["model"] == model
    assert observed["model"] == model
    assert observed["effort"] == "high"
    assert report["usage_accounting"]["model"] == model
    assert report["usage_accounting"]["status"] == "complete"
