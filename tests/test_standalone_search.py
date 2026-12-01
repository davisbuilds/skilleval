import hashlib
import json
import time
from pathlib import Path

import pytest
from test_gateway import BODY, EVENT, LIMITS, MODEL, Stream, request, short_root, write_auth

from skilleval import gateway
from skilleval.standalone_search import validate_search_body

__all__ = ["short_root"]

SEARCH: dict[str, object] = {
    "id": "native-session",
    "model": MODEL,
    "input": [
        {
            "type": "message",
            "role": "user",
            "content": [{"type": "input_text", "text": "Find documentation."}],
        }
    ],
    "commands": {
        "search_query": [{"q": "Python documentation"}],
        "open": [{"ref_id": "https://docs.python.org/3/"}],
        "response_length": "short",
    },
    "settings": {"external_web_access": True, "allowed_callers": ["direct"]},
    "max_output_tokens": 10000,
}


def test_native_search_shape_validates_without_inference_fields() -> None:
    config = gateway._upstream.GatewayConfig(MODEL, "high", 2, 4194304, 1, 1)
    assert validate_search_body(json.dumps(SEARCH).encode(), config) == SEARCH


def test_search_json_reaches_native_client_and_separate_observer(short_root: Path) -> None:
    auth = gateway.load_chatgpt_auth(write_auth(short_root, time.time() + 600))
    source = "Python source content survives a later local command."
    raw_response = json.dumps({"output": source, "encrypted_output": None, "results": []}).encode()
    forwarded = []
    observed = []
    inference = []

    def transport(body: bytes, headers: dict[str, str], timeout: float) -> Stream:
        forwarded.append((body, headers))
        return Stream(raw_response, "application/json")

    with (
        gateway.broker_scope(
            auth,
            short_root / "broker",
            limits=LIMITS,
            test_transport=transport,
            web_search=True,
            request_observer=inference.append,
            search_response_observer=lambda output, request_id: observed.append(
                (output, request_id)
            ),
        ) as broker,
        gateway.relay_scope(broker.socket_path, limits=LIMITS, web_search=True) as relay,
    ):
        status, body = request(broker.socket_path, SEARCH, route="/alpha/search", port=relay.port)
    assert status == 200
    assert body == raw_response
    assert forwarded[0][0] == json.dumps(SEARCH).encode()
    assert forwarded[0][1]["Accept"] == "application/json"
    assert "x-openai-internal-codex-responses-lite" not in forwarded[0][1]
    assert "Authorization" in forwarded[0][1]
    assert observed == [(source, 1)]
    assert inference == []
    receipts = [r for r in broker.receipts if r["event"] == "search_request"]
    assert len(receipts) == 1
    assert receipts[0]["outcome"] == "completed"
    assert receipts[0]["output_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert receipts[0]["output_bytes"] == len(source.encode())
    assert receipts[0]["command_types"] == ["open", "search_query"]
    assert "usage" not in receipts[0]
    assert source not in json.dumps(broker.receipts)
    assert broker.clean and relay.clean


@pytest.mark.parametrize(
    "change",
    [
        {"model": "another-model"},
        {"url": "https://elsewhere.invalid/"},
        {"commands": {"fetch": [{"url": "https://elsewhere.invalid/"}]}},
        {
            "commands": {
                "open": [{"ref_id": "https://example.com", "headers": {"Authorization": "x"}}]
            }
        },
        {"commands": {"open": [{"ref_id": "https://example.com", "lineno": True}]}},
        {"input": [{"role": "system", "content": []}]},
        {"settings": {"external_web_access": False}},
        {"settings": {"external_web_access": True, "allowed_callers": ["shell"]}},
        {"reasoning": {"effort": "low"}},
        {"max_output_tokens": -1},
    ],
)
def test_search_rejects_other_authority_and_malformed_shapes(change: dict) -> None:
    config = gateway._upstream.GatewayConfig(MODEL, "high", 2, 4194304, 1, 1)
    with pytest.raises(ValueError, match="search policy"):
        validate_search_body(json.dumps({**SEARCH, **change}).encode(), config)


@pytest.mark.parametrize(
    "enabled,route",
    [
        (False, "/alpha/search"),
        (True, "/alpha/search?x=1"),
        (True, "/alpha/other"),
        (True, "https://example.com/alpha/search"),
    ],
)
def test_search_routes_are_exact_and_explicit(short_root: Path, enabled: bool, route: str) -> None:
    auth = gateway.load_chatgpt_auth(write_auth(short_root, time.time() + 600))
    forwarded = []

    def transport(body: bytes, headers: dict[str, str], timeout: float) -> Stream:
        forwarded.append(body)
        return Stream()

    with gateway.broker_scope(
        auth, short_root / "broker", limits=LIMITS, test_transport=transport, web_search=enabled
    ) as broker:
        assert request(broker.socket_path, SEARCH, route=route)[0] == 404
    assert forwarded == []


@pytest.mark.parametrize(
    "response", [b"{}", b'{"output":42}', b'{"output":"a","output":"b"}', b"not json"]
)
def test_invalid_search_response_never_reaches_content_observer(
    short_root: Path, response: bytes
) -> None:
    auth = gateway.load_chatgpt_auth(write_auth(short_root, time.time() + 600))
    observed = []
    with gateway.broker_scope(
        auth,
        short_root / "broker",
        limits=LIMITS,
        web_search=True,
        test_transport=lambda *_: Stream(response, "application/json"),
        search_response_observer=lambda output, request_id: observed.append(output),
    ) as broker:
        assert request(broker.socket_path, SEARCH, route="/alpha/search")[0] == 502
    assert observed == []
    assert all(row.get("outcome") != "completed" for row in broker.receipts)


def test_search_and_inference_share_request_backstop_but_keep_accounting_separate(
    short_root: Path,
) -> None:
    auth = gateway.load_chatgpt_auth(write_auth(short_root, time.time() + 600))

    def transport(body: bytes, headers: dict[str, str], timeout: float) -> Stream:
        if "commands" in json.loads(body):
            return Stream(b'{"output":"source"}', "application/json")
        assert headers["x-openai-internal-codex-responses-lite"] == "true"
        return Stream(EVENT)

    with gateway.broker_scope(
        auth, short_root / "broker", limits=LIMITS, test_transport=transport, web_search=True
    ) as broker:
        assert request(broker.socket_path, SEARCH, route="/alpha/search")[0] == 200
        assert request(broker.socket_path, BODY)[0] == 200
        assert request(broker.socket_path, SEARCH, route="/alpha/search")[0] == 429
    search = [row for row in broker.receipts if row["event"] == "search_request"]
    inference = [row for row in broker.receipts if row["event"] == "request"]
    assert len(search) == len(inference) == 1
    assert "usage" not in search[0]
    assert inference[0]["usage"]["total_tokens"] == 5
