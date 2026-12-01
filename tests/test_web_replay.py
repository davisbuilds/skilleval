"""Opaque hosted-web replay controls; no web, VM or model calls."""

import hashlib
import json
from contextlib import contextmanager

import pytest
from test_runner import invoke
from test_runner import route as route

from skilleval import runner


@pytest.mark.parametrize(
    "forwarding",
    [
        "complete",
        "protocol-rejected",
        "upstream-failed",
        "rejected-ledger",
        "count-mismatch",
        "observer-failed",
    ],
)
def test_native_request_records_keep_web_ciphertext_identity_without_its_value(
    tmp_path, route, monkeypatch, forwarding
):
    from test_gateway import BODY

    from skilleval.web_replay import inspect_opaque_run as inspect_run

    secret = "PRIVATE_OPAQUE_WEB_RESULT"
    runtime = route["runtime"]
    response = {
        "type": "response_item",
        "payload": {
            "type": "web_search_call",
            "id": "ws_control",
            "status": "completed",
            "encrypted_content": secret,
        },
    }
    runtime.write_text(
        runtime.read_text().replace(
            "  if fault=='rollout-incomplete':",
            "  rollout.insert(2, " + repr(response) + ")\n  if fault=='rollout-incomplete':",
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
    def observed(*args, **kwargs):
        observer = kwargs["request_observer"]

        def send(_raw):
            observer(
                json.dumps(
                    {
                        **BODY,
                        "stream": forwarding != "protocol-rejected",
                        "tools": [{"type": "web_search", "external_web_access": True}],
                        "input": [
                            {
                                "type": "web_search_call",
                                "id": "ws_control",
                                "status": "completed",
                                "encrypted_content": secret,
                            },
                            {
                                "type": "function_call_output",
                                "call_id": "local",
                                "output": "private output",
                            },
                        ],
                    }
                ).encode()
            )

        kwargs["request_observer"] = send
        with original(*args, **kwargs) as handle:
            if forwarding == "upstream-failed":
                handle.receipts[0]["upstream_status"] = 500
            elif forwarding == "rejected-ledger":
                handle.receipts.append({"event": "rejected", "code": "request_limit"})
            elif forwarding == "count-mismatch":
                handle.receipts.append(dict(handle.receipts[0]))
            elif forwarding == "observer-failed":
                handle.receipts.append(
                    {"event": "request_observation_failed", "outcome": "refused"}
                )
            yield handle

    monkeypatch.setattr(runner, "broker_scope", observed)
    result = invoke(tmp_path, {**route, "web_search": True})
    assert result["status"] == ("failed" if forwarding == "upstream-failed" else "completed"), (
        result.get("error")
    )
    observed = result["request_observations"][0].get("web_replay", {})
    assert observed.get("web_items") == [
        {
            "item_index": 0,
            "id": "ws_control",
            "encrypted_bytes": len(secret.encode()),
            "encrypted_sha256": hashlib.sha256(secret.encode()).hexdigest(),
        }
    ]
    assert observed["local_output_indexes"] == [1]
    assert secret not in json.dumps(result)
    assert secret not in (tmp_path / "run/native-audit.json").read_text()
    from skilleval.web_replay import inspect_run as inspect_source_run

    assert not inspect_source_run(tmp_path / "run")["source_content_preserved"]
    captured = inspect_run(tmp_path / "run")
    assert captured["matching_replay_observed"]
    assert not captured["completed_forwarding_observed"]
    assert not captured["opaque_context_preserved"]
    assert secret not in json.dumps(captured)
    from skilleval.errors import SkillEvalError

    receipt_path = tmp_path / "run/native-run.json"
    original_receipt = receipt_path.read_bytes()
    changed_receipt = json.loads(original_receipt)
    changed_receipt["native_rollouts"]["files"][0]["path"] = "evidence/events.jsonl"
    receipt_path.write_text(json.dumps(changed_receipt))
    with pytest.raises(SkillEvalError, match="rollout metadata differs"):
        inspect_run(tmp_path / "run")
    receipt_path.write_bytes(original_receipt)
    archive = tmp_path / "run/artifacts.tar"
    archive.write_bytes(archive.read_bytes() + b"tampered")
    from skilleval.errors import SkillEvalError

    with pytest.raises(SkillEvalError, match="artifact identity mismatch"):
        inspect_run(tmp_path / "run")


def rollout(item):
    return (json.dumps({"type": "response_item", "payload": item}) + "\n").encode()


def replay_request(item, *, output_first=False):
    from skilleval.web_replay import request_observation

    output = {"type": "function_call_output", "call_id": "local", "output": "not retained"}
    return {
        "index": 2,
        "web_replay": request_observation(
            {"input": [output, item] if output_first else [item, output]}
        ),
    }


def web_item(encrypted="opaque résumé context"):
    return {
        "type": "web_search_call",
        "id": "ws_control",
        "status": "completed",
        "action": {"type": "search", "query": "not retained"},
        "encrypted_content": encrypted,
    }


def test_preserved_ciphertext_has_same_identity_in_response_and_later_local_request():
    from skilleval.web_replay import compare_replay

    item = web_item()
    observed = compare_replay(rollout(item), [replay_request(item)])
    assert observed["opaque_context_preserved"]
    assert observed["matches"][0]["request_index"] == 2
    assert observed["matches"][0]["rollout_line"] == 1
    assert observed["matches"][0]["web_item_index"] == 0
    assert observed["matches"][0]["local_output_index"] == 1
    assert observed["matches"][0]["encrypted_bytes"] == len(item["encrypted_content"].encode())
    serialized = json.dumps(observed)
    assert item["encrypted_content"] not in serialized and "not retained" not in serialized


def test_metadata_only_search_and_open_cannot_qualify_opaque_replay():
    from test_research_probe import completed, events, module

    from skilleval.web_replay import compare_replay

    probe = module()
    web_events = events(
        completed("web_search_call", action={"type": "search"}),
        completed("web_search_call", action={"type": "open_page"}),
        completed("command_execution", exit_code=0, aggregated_output=probe.MARKER),
    )
    assert probe.event_observations(web_events)["hosted_then_local_replay"]
    metadata = web_item()
    metadata.pop("encrypted_content")
    assert not compare_replay(rollout(metadata), [replay_request(metadata)])[
        "opaque_context_preserved"
    ]
    assert not compare_replay(rollout(web_item()), [replay_request(metadata)])[
        "opaque_context_preserved"
    ]


def test_wrong_content_wrong_id_empty_ciphertext_and_wrong_order_do_not_qualify():
    from skilleval.web_replay import compare_replay

    original = web_item()
    for changed in (
        web_item(""),
        web_item("other"),
        {**original, "id": "other"},
        {**original, "encrypted_content": None},
    ):
        assert not compare_replay(rollout(original), [replay_request(changed)])[
            "opaque_context_preserved"
        ]
    assert not compare_replay(rollout(original), [replay_request(original, output_first=True)])[
        "opaque_context_preserved"
    ]
    assert not compare_replay(
        rollout({**original, "status": "failed"}), [replay_request(original)]
    )["opaque_context_preserved"]
    assert not compare_replay(rollout(original) + b"{", [replay_request(original)])[
        "opaque_context_preserved"
    ]


def test_reasoning_ciphertext_and_quoted_claims_do_not_substitute_for_web_context():
    from skilleval.web_replay import compare_replay

    item = web_item()
    request = replay_request(item)
    request["web_replay"]["local_output_indexes"] = []
    assert not compare_replay(rollout(item), [request])["opaque_context_preserved"]
    assert not compare_replay(rollout({**item, "type": "reasoning"}), [replay_request(item)])[
        "opaque_context_preserved"
    ]
    assert not compare_replay(b"", [{"index": 1, "claim": "I preserved all web context"}])[
        "opaque_context_preserved"
    ]
