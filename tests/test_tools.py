import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from gainflow import GainflowClient

import tools.base as base
from provider.gainflow import GainflowProvider
from tools.base import GainflowToolError
from tools.lookup_brand import LookupBrandTool
from tools.map_site import MapSiteTool
from tools.scrape_url import ScrapeUrlTool
from tools.search_web import SearchWebTool

KEY = "gf_test_key"
Handler = Callable[[httpx.Request], httpx.Response]


def stub_http(monkeypatch: pytest.MonkeyPatch, handler: Handler) -> list[httpx.Request]:
    """Route the real Gainflow SDK through a stubbed HTTP layer."""
    seen: list[httpx.Request] = []

    def recording(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    def make_client(api_key: str | None = None, **_options: object) -> GainflowClient:
        http = httpx.Client(transport=httpx.MockTransport(recording))
        return GainflowClient(api_key=api_key, http_client=http)

    monkeypatch.setattr(base, "GainflowClient", make_client)
    return seen


def run(tool_class: type, parameters: dict[str, Any]) -> list[ToolInvokeMessage]:
    tool = tool_class.from_credentials({"gainflow_api_key": KEY}, user_id="test")
    return list(tool.invoke(parameters))


def texts(messages: list[ToolInvokeMessage]) -> str:
    return "".join(
        m.message.text for m in messages if isinstance(m.message, ToolInvokeMessage.TextMessage)
    )


def jsons(messages: list[ToolInvokeMessage]) -> dict[str, Any]:
    for message in messages:
        if isinstance(message.message, ToolInvokeMessage.JsonMessage):
            return dict(message.message.json_object)
    raise AssertionError("no JSON message")


def test_scrape_sends_extract_and_returns_markdown_and_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = stub_http(
        monkeypatch,
        lambda _r: httpx.Response(
            200,
            json={
                "data": {
                    "url": "https://gainflow.ai/pricing",
                    "title": "Pricing",
                    "markdown": "# Plans",
                    "extracted": {"plans": ["Free"]},
                },
                "meta": {"credits_used": 5},
            },
        ),
    )
    messages = run(
        ScrapeUrlTool,
        {"url": "https://gainflow.ai/pricing", "extract_prompt": "plan names", "max_age_sec": 0.0},
    )
    body = json.loads(seen[0].content)
    assert seen[0].url.path == "/v1/scrape"
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"
    assert body == {
        "url": "https://gainflow.ai/pricing",
        "extract": {"prompt": "plan names"},
        "max_age_sec": 0,
    }
    text = texts(messages)
    assert text.startswith("# Pricing\nSource: https://gainflow.ai/pricing")
    assert "# Plans" in text and "Extracted fields" in text and "credits used: 5" in text
    assert jsons(messages)["markdown"] == "# Plans"
    assert jsons(messages)["credits_used"] == 5


def test_scrape_cuts_a_very_long_page(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_http(
        monkeypatch,
        lambda _r: httpx.Response(200, json={"data": {"url": "u", "markdown": "x" * 50_000}}),
    )
    messages = run(ScrapeUrlTool, {"url": "https://docs.gainflow.ai"})
    assert "[cut: the page is longer]" in texts(messages)
    assert jsons(messages)["truncated"] is True
    assert len(jsons(messages)["markdown"]) == 40_000


def test_scrape_rejects_a_url_without_scheme() -> None:
    with pytest.raises(GainflowToolError):
        run(ScrapeUrlTool, {"url": "gainflow.ai/pricing"})


def test_search_formats_numbered_results(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = stub_http(
        monkeypatch,
        lambda _r: httpx.Response(
            200,
            json={
                "data": {
                    "results": [
                        {"title": "Docs", "url": "https://docs.gainflow.ai", "snippet": "a\nb"}
                    ]
                },
                "meta": {"credits_used": 2},
            },
        ),
    )
    messages = run(SearchWebTool, {"query": "gainflow docs", "limit": 3.0})
    assert json.loads(seen[0].content) == {"query": "gainflow docs", "limit": 3}
    assert texts(messages).startswith("1. Docs\n   https://docs.gainflow.ai\n   a b")
    assert jsons(messages)["results"][0]["snippet"] == "a b"


def test_search_defaults_and_caps_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = stub_http(monkeypatch, lambda _r: httpx.Response(200, json={"data": {"results": []}}))
    messages = run(SearchWebTool, {"query": "q", "limit": 500})
    assert json.loads(seen[0].content)["limit"] == 20
    assert texts(messages) == "No results."


def test_map_lists_urls_and_sends_filter(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = stub_http(
        monkeypatch,
        lambda _r: httpx.Response(
            200, json={"data": {"links": [{"url": "https://docs.gainflow.ai/quickstart"}]}}
        ),
    )
    messages = run(MapSiteTool, {"url": "https://docs.gainflow.ai", "search": "quick"})
    assert json.loads(seen[0].content) == {
        "url": "https://docs.gainflow.ai",
        "limit": 100,
        "search": "quick",
    }
    assert texts(messages) == "https://docs.gainflow.ai/quickstart"
    assert jsons(messages)["urls"] == ["https://docs.gainflow.ai/quickstart"]


def test_brand_keeps_kyb_fields_and_drops_the_rest(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = stub_http(
        monkeypatch,
        lambda _r: httpx.Response(
            200,
            json={
                "data": {
                    "name": "Gainflow",
                    "domain": "gainflow.ai",
                    "colors": [{"hex": "#1f2bff"}],
                    "kyb": {"mcc": {"code": "5734"}, "ignored": "x"},
                    "internal": "dropped",
                },
                "meta": {"credits_used": 5},
            },
        ),
    )
    messages = run(LookupBrandTool, {"domain": "gainflow.ai", "include_kyb": False})
    assert json.loads(seen[0].content) == {"domain": "gainflow.ai", "include": ["styleguide"]}
    payload = jsons(messages)
    assert payload["kyb"] == {"mcc": {"code": "5734"}}
    assert "internal" not in payload
    assert "internal" not in texts(messages)


def test_api_error_becomes_a_tool_error(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_http(
        monkeypatch,
        lambda _r: httpx.Response(
            402,
            json={
                "type": "about:blank",
                "title": "Not enough credits",
                "status": 402,
                "code": "INSUFFICIENT_CREDITS",
                "detail": "Add credits to continue.",
                "request_id": "req_1",
            },
        ),
    )
    with pytest.raises(GainflowToolError, match="INSUFFICIENT_CREDITS"):
        run(SearchWebTool, {"query": "q"})


def test_missing_key_is_a_clear_error() -> None:
    tool = SearchWebTool.from_credentials({}, user_id="test")
    with pytest.raises(GainflowToolError, match="API key"):
        list(tool.invoke({"query": "q"}))


def test_credentials_are_checked_with_the_balance_call(monkeypatch: pytest.MonkeyPatch) -> None:
    import provider.gainflow as provider_module

    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.headers["authorization"] == f"Bearer {KEY}":
            return httpx.Response(200, json={"data": {"balance": 10}})
        return httpx.Response(
            401,
            json={
                "title": "Invalid API key",
                "status": 401,
                "code": "UNAUTHORIZED",
                "request_id": "r",
            },
        )

    def make_client(api_key: str | None = None, **_options: object) -> GainflowClient:
        return GainflowClient(
            api_key=api_key, http_client=httpx.Client(transport=httpx.MockTransport(handler))
        )

    monkeypatch.setattr(provider_module, "GainflowClient", make_client)
    GainflowProvider().validate_credentials({"gainflow_api_key": KEY})
    assert seen[0].url.path == "/v1/account/balance"
    with pytest.raises(ToolProviderCredentialValidationError, match="rejected"):
        GainflowProvider().validate_credentials({"gainflow_api_key": "bad"})
    with pytest.raises(ToolProviderCredentialValidationError):
        GainflowProvider().validate_credentials({"gainflow_api_key": ""})
