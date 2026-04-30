"""MCP tools — URL Inspection."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from fastmcp import FastMCP
from googleapiclient.errors import HttpError

if TYPE_CHECKING:
    from gsc.inspection import InspectionService


def register(mcp: FastMCP, service: "InspectionService") -> None:

    @mcp.tool()
    def inspect_url(site_url: str, page_url: str) -> str:
        """
        Full URL inspection: indexing state, coverage, crawl info, mobile usability,
        rich results, and AMP status.

        Args:
            site_url: Property URL e.g. 'https://example.com/'
            page_url: Exact page URL e.g. 'https://example.com/some-page'
        """
        try:
            result = service.inspect(site_url, page_url)
            return json.dumps(result, indent=2, default=str)
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def batch_inspect_urls(site_url: str, urls: str) -> str:
        """
        Inspect multiple URLs at once and return a summary of indexing state for each.
        Maximum 10 URLs per call.

        Args:
            site_url: Property URL
            urls: Comma-separated list of page URLs to inspect
        """
        url_list = [u.strip() for u in urls.split(",") if u.strip()][:10]
        if not url_list:
            return json.dumps({"error": "No valid URLs provided."})
        try:
            results = service.batch_inspect(site_url, url_list)
            return json.dumps(
                {"site_url": site_url, "total": len(results), "results": results},
                indent=2,
                default=str,
            )
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})
