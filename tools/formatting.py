"""Turn Gainflow API answers into short text and small JSON objects for Dify."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from gainflow import GainflowApiError

MAX_MARKDOWN_CHARS = 40_000
BRAND_KEYS = ("name", "domain", "slogan", "description", "colors", "fonts", "social_links")
KYB_KEYS = ("business_model", "naics_2022", "sic", "mcc", "legal_entity", "red_flags")


def _data(response: Mapping[str, Any]) -> Mapping[str, Any]:
    data = response.get("data")
    return data if isinstance(data, Mapping) else response


def credits_used(response: Mapping[str, Any]) -> int | None:
    meta = response.get("meta")
    if isinstance(meta, Mapping):
        used = meta.get("credits_used")
        if isinstance(used, int | float):
            return int(used)
    return None


def _credits_line(response: Mapping[str, Any]) -> str:
    used = credits_used(response)
    return f"\n\n(Gainflow credits used: {used})" if used is not None else ""


def scrape_json(response: Mapping[str, Any]) -> dict[str, Any]:
    data = _data(response)
    markdown = str(data.get("markdown") or "")
    truncated = len(markdown) > MAX_MARKDOWN_CHARS
    return {
        "url": data.get("final_url") or data.get("url") or "",
        "title": data.get("title") or "",
        "markdown": markdown[:MAX_MARKDOWN_CHARS],
        "truncated": truncated,
        "extracted": data.get("extracted"),
        "credits_used": credits_used(response),
    }


def format_scrape(response: Mapping[str, Any]) -> str:
    """The page as Markdown with its title and source, cut to a size a model can read."""
    page = scrape_json(response)
    markdown = str(page["markdown"])
    if page["truncated"]:
        markdown += "\n\n[cut: the page is longer]"
    title = page["title"]
    head = f"# {title}\nSource: {page['url']}\n\n" if title else f"Source: {page['url']}\n\n"
    extracted = page["extracted"]
    tail = f"\n\nExtracted fields:\n{json.dumps(extracted, indent=2)}" if extracted else ""
    return head + markdown + tail + _credits_line(response)


def search_json(response: Mapping[str, Any]) -> dict[str, Any]:
    results = _data(response).get("results") or []
    items = [
        {
            "title": item.get("title") or "",
            "url": item.get("url") or "",
            "snippet": " ".join(str(item.get("snippet") or "").split())[:500],
        }
        for item in results
        if isinstance(item, Mapping)
    ]
    return {"results": items, "credits_used": credits_used(response)}


def format_search(response: Mapping[str, Any]) -> str:
    """Numbered results with title, URL and snippet."""
    items = search_json(response)["results"]
    if not items:
        return "No results." + _credits_line(response)
    lines: list[str] = []
    for index, item in enumerate(items, start=1):
        lines.append(f"{index}. {item['title'] or item['url']}\n   {item['url']}")
        if item["snippet"]:
            lines.append(f"   {item['snippet']}")
    return "\n".join(lines) + _credits_line(response)


def map_json(response: Mapping[str, Any]) -> dict[str, Any]:
    links = _data(response).get("links") or []
    urls = [str(link.get("url")) for link in links if isinstance(link, Mapping) and link.get("url")]
    return {"urls": urls, "credits_used": credits_used(response)}


def format_map(response: Mapping[str, Any]) -> str:
    """One URL per line."""
    urls = map_json(response)["urls"]
    if not urls:
        return "No URLs found." + _credits_line(response)
    return "\n".join(urls) + _credits_line(response)


def brand_json(response: Mapping[str, Any]) -> dict[str, Any]:
    """The brand kit and KYB fields that matter."""
    data = _data(response)
    brand: dict[str, Any] = {key: data[key] for key in BRAND_KEYS if data.get(key)}
    logos = data.get("logos")
    if isinstance(logos, list) and logos:
        brand["logos"] = logos[:4]
    kyb = data.get("kyb")
    if isinstance(kyb, Mapping):
        brand["kyb"] = {key: kyb[key] for key in KYB_KEYS if kyb.get(key)}
    brand["credits_used"] = credits_used(response)
    return brand


def format_brand(response: Mapping[str, Any]) -> str:
    brand = brand_json(response)
    used = brand.pop("credits_used", None)
    text = json.dumps(brand, indent=2, ensure_ascii=False)
    return text + (f"\n\n(Gainflow credits used: {used})" if used is not None else "")


def describe_error(error: GainflowApiError) -> str:
    """A short message that says what to change."""
    text = f"Gainflow error {error.status} {error.code}: {error.title}"
    if error.detail:
        text += f". {error.detail}"
    return text
