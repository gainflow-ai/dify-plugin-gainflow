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
from tools.formatting import format_scrape, scrape_json


class ScrapeUrlTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        url = required_http_url(tool_parameters.get("url"))
        options: dict[str, Any] = {}
        prompt = optional_text(tool_parameters.get("extract_prompt"))
        if prompt:
            options["extract"] = {"prompt": prompt}
        max_age = optional_int(tool_parameters.get("max_age_sec"), low=0)
        if max_age is not None:
            options["max_age_sec"] = max_age

        def run(client: GainflowClient) -> JsonAnswer:
            response = client.scrape(url, **options)
            return format_scrape(response), scrape_json(response)

        yield from answer(self, run)
