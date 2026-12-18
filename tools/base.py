"""Shared client handling for the four Gainflow tools."""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from gainflow import GainflowApiError, GainflowClient

from tools.formatting import describe_error

JsonAnswer = tuple[str, dict[str, Any]]


class GainflowToolError(Exception):
    """An error message Dify shows to the person running the tool."""


def optional_int(value: object, *, low: int, high: int | None = None) -> int | None:
    """A Dify number field arrives as a float or nothing; keep it as a bounded int."""
    if value is None or value == "":
        return None
    if not isinstance(value, int | float | str):
        return None
    number = max(low, int(float(value)))
    return min(number, high) if high is not None else number


def optional_text(value: object) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def required_http_url(value: object) -> str:
    url = str(value or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        raise GainflowToolError("Enter a full URL that starts with http:// or https://.")
    return url


def build_client(tool: Tool) -> GainflowClient:
    """A client for the credential from the provider setup."""
    api_key = str(tool.runtime.credentials.get("gainflow_api_key") or "").strip()
    if not api_key:
        raise GainflowToolError("The Gainflow API key is missing. Add it in the plugin settings.")
    return GainflowClient(api_key=api_key)


def answer(
    tool: Tool, run: Callable[[GainflowClient], JsonAnswer]
) -> Generator[ToolInvokeMessage, None, None]:
    """Run one Gainflow call and yield its text answer and JSON object."""
    try:
        with build_client(tool) as client:
            text, payload = run(client)
    except GainflowApiError as error:
        raise GainflowToolError(describe_error(error)) from error
    yield tool.create_text_message(text)
    yield tool.create_json_message(payload)
