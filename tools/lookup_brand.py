from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from gainflow import GainflowClient

from tools.base import GainflowToolError, JsonAnswer, answer
from tools.formatting import brand_json, format_brand


class LookupBrandTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        domain = str(tool_parameters.get("domain") or "").strip()
        if not domain:
            raise GainflowToolError("Enter the company's domain, for example gainflow.ai.")
        include_kyb = tool_parameters.get("include_kyb")
        include = ["styleguide", "kyb"] if include_kyb is None or include_kyb else ["styleguide"]

        def run(client: GainflowClient) -> JsonAnswer:
            response = client.brands.lookup(domain=domain, include=include)
            return format_brand(response), brand_json(response)

        yield from answer(self, run)
