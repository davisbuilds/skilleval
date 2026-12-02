"""Native source text must survive tool execution; opaque identities are insufficient."""

import hashlib
import json
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from test_runner import invoke
from test_runner import route as route

from skilleval import runner

MARKER = "RESEARCH_LOCAL_REPLAY_OK"
SOURCE = "The URL parsing functions do not perform validation of inputs."


@pytest.mark.parametrize(
    "case",
    [
        "good",
        "real-gateway",
        "many-search",
        "search-capacity-retry",
        "unforwarded-inference",
        "other-refusal",
        "wrong-capacity-status",
        "missing-source",
        "marker-first",
        "missing-native",
        "wrong-quote",
        "search-failed",
        "ledger-mismatch",
        "dropped-after-local",
    ],
)
def test_search_source_text_is_retained_in_actual_later_inference_input(
    tmp_path, route, monkeypatch, case
):
    from test_gateway import BODY

    output = {
        "type": "function_call_output",
        "call_id": "web-call",
        "output": [
            {
                "type": "input_text",
                "text": json.dumps({"content": [{"type": "text", "text": SOURCE}]}),
            }
        ],
    }
    marker = {"type": "function_call_output", "call_id": "local-call", "output": MARKER + "\n"}
    native_output = output if case != "missing-native" else {**output, "output": "metadata only"}
    quote = (
        SOURCE
        if case != "wrong-quote"
        else "A fabricated sentence that is absent from the retrieved document."
    )
    runtime = route["runtime"]
    runtime.write_text(
        runtime.read_text().replace(
            "  if fault=='rollout-incomplete':",
            "  rollout.insert(2, "
            + repr({"type": "response_item", "payload": native_output})
            + ")\n"
            + "  rollout.insert(3, "
            + repr({"type": "response_item", "payload": marker})
            + ")\n"
            + "  entries['task/report.md']=("
            + repr(("> " + quote + "\n").encode())
            + ",0o644)\n"
            + "  if fault=='rollout-incomplete':",
        )
    )
    catalog = route["catalog"]
    catalog.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "slug": runner.MODEL,
                        "use_responses_lite": True,
                        "tool_mode": "code_mode_only",
                    }
                ]
            }
        )
    )
    monkeypatch.setattr(runner, "CATALOG_SHA256", runner.file_digest(catalog))
    original = runner.broker_scope

    @contextmanager
    def broker(*args, **kwargs):
        if case == "real-gateway":
            from test_gateway import EVENT, Stream, request
            from test_standalone_search import SEARCH

            from skilleval import gateway

            def transport(_body, headers, _timeout):
                if headers["Accept"] == "application/json":
                    return Stream(
                        json.dumps({"output": SOURCE, "results": []}).encode(), "application/json"
                    )
                return Stream(EVENT)

            with (
                tempfile.TemporaryDirectory(prefix="se-source-", dir="/tmp") as short,
                gateway.broker_scope(
                    args[0], Path(short) / "b", **{**kwargs, "test_transport": transport}
                ) as handle,
            ):
                assert request(handle.socket_path, SEARCH, route="/alpha/search")[0] == 200
                assert request(handle.socket_path, {**BODY, "input": [output, marker]})[0] == 200
                yield handle
            return
        observer = kwargs["request_observer"]

        def send(_):
            callback = kwargs.get("search_response_observer")
            if callback is not None:
                for request_id in range(1, 258 if case == "many-search" else 2):
                    callback(SOURCE, request_id)
            items = [marker, output] if case == "marker-first" else [output, marker]
            if case == "missing-source":
                items = [marker]
            if case == "dropped-after-local":
                observer(json.dumps({**BODY, "input": [output]}).encode())
                items = [marker]
            observer(json.dumps({**BODY, "input": items}).encode())

        kwargs["request_observer"] = send
        with original(*args, **kwargs) as handle:
            if case == "dropped-after-local":
                handle.receipts.append({**handle.receipts[0], "request_id": "second"})
            handle.receipts.append(
                {
                    "event": "search_request",
                    "request_id": 1,
                    "outcome": "completed",
                    "upstream_status": 500 if case == "search-failed" else 200,
                    "command_types": ["open", "search_query"],
                    "output_bytes": len(SOURCE.encode()),
                    "output_sha256": hashlib.sha256(
                        (SOURCE if case != "ledger-mismatch" else "other").encode()
                    ).hexdigest(),
                }
            )
            if case == "many-search":
                handle.receipts.extend(
                    {**handle.receipts[-1], "request_id": number} for number in range(2, 258)
                )
            if case in {
                "search-capacity-retry",
                "unforwarded-inference",
                "other-refusal",
                "wrong-capacity-status",
            }:
                handle.receipts.append(
                    {
                        "event": "rejected",
                        "code": "request_limit" if case == "other-refusal" else "concurrency_limit",
                        "status": 429 if case == "wrong-capacity-status" else 503,
                    }
                )
            if case == "unforwarded-inference":
                observer(json.dumps({**BODY, "input": [output, marker]}).encode())
            yield handle

    monkeypatch.setattr(runner, "broker_scope", broker)
    report = invoke(tmp_path, {**route, "web_search": True, "mode": "repair"})
    assert report["status"] == "completed", report.get("error")
    observed = report["request_observations"][0].get("source_content", {})
    if case != "missing-source":
        assert observed.get("source_items"), (
            "Returned search source text was not observed in inference tool output"
        )
    assert SOURCE not in json.dumps(report)
    from skilleval.web_replay import inspect_run

    continuity = inspect_run(tmp_path / "run", local_marker=MARKER)
    assert continuity["source_content_preserved"] is (
        case in {"good", "real-gateway", "many-search", "search-capacity-retry", "wrong-quote"}
    )
    assert continuity["report_source_excerpt_matched"] is (
        case in {"good", "real-gateway", "many-search", "search-capacity-retry"}
    )
    assert continuity["command_types"] == (
        [] if case == "search-failed" else ["open", "search_query"]
    )
    assert report["request_count"] == (2 if case == "dropped-after-local" else 1)
    searches = 257 if case == "many-search" else 1
    assert report.get("search_request_count") == searches
    from skilleval import study

    assert study._summary_fields(report)["search_request_count"] == searches
    legacy = {key: value for key, value in report.items() if key != "search_request_count"}
    assert "search_request_count" not in study._summary_fields(legacy)
    assert report["request_budget"]["admitted"] == report["request_count"] + searches
    assert all(
        "usage" not in row for row in report["broker_receipts"] if row["event"] == "search_request"
    )
    assert SOURCE not in json.dumps(continuity)
    assert continuity.get("tolerated_search_capacity_retries") == (
        1 if case == "search-capacity-retry" else 0
    )
    if case == "search-capacity-retry":
        from skilleval.web_replay import inspect_opaque_run

        assert not inspect_opaque_run(tmp_path / "run")["completed_forwarding_observed"]


def test_prefixed_pretty_printed_code_mode_results_keep_decodable_source_span():
    from skilleval.web_replay import source_request_observation

    source = 'A quoted "passage" from the retrieved source.\nA résumé on the next line.'
    rendered = "Code Mode result:\n" + json.dumps(
        {"content": [{"type": "text", "text": source}]}, indent=2
    )
    body = {"input": [{"type": "function_call_output", "call_id": "web", "output": rendered}]}
    observed = source_request_observation(body, [(source, 3)])
    item = observed["source_items"][0]
    assert item["source_encoding"] == "json-string"
    encoded = rendered[item["source_start"] : item["source_end"]]
    assert json.loads('"' + encoded + '"') == source
    assert item["output_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert source not in json.dumps(observed)
