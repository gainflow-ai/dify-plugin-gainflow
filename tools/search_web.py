from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from gainflow import GainflowClient

from tools.base import GainflowToolError, JsonAnswer, answer, optional_int
from tools.formatting import format_search, search_json

DEFAULT_LIMIT = 5


class SearchWebTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = str(tool_parameters.get("query") or "").strip()
        if not query:
            raise GainflowToolError("Enter what to search for.")
        limit = optional_int(tool_parameters.get("limit"), low=1, high=20) or DEFAULT_LIMIT

        def run(client: GainflowClient) -> JsonAnswer:
            response = client.search(query, limit=limit)
            return format_search(response), search_json(response)

        yield from answer(self, run)
