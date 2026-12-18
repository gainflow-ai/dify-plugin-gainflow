from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from gainflow import GainflowClient

from tools.base import (
    JsonAnswer,
    answer,
    optional_int,
    optional_text,
    required_http_url,
)
from tools.formatting import format_map, map_json

DEFAULT_LIMIT = 100


class MapSiteTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        url = required_http_url(tool_parameters.get("url"))
        options: dict[str, Any] = {
            "limit": optional_int(tool_parameters.get("limit"), low=1, high=5000) or DEFAULT_LIMIT
        }
        search = optional_text(tool_parameters.get("search"))
        if search:
            options["search"] = search

        def run(client: GainflowClient) -> JsonAnswer:
            response = client.map(url, **options)
            return format_map(response), map_json(response)

        yield from answer(self, run)
