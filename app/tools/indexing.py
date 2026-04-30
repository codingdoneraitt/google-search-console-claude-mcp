"""MCP tools — Indexing API."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from fastmcp import FastMCP
from googleapiclient.errors import HttpError

if TYPE_CHECKING:
    from gsc.indexing import IndexingService


def register(mcp: FastMCP, service: "IndexingService") -> None:

    @mcp.tool()
    def request_indexing(url: str) -> str:
        """
        Ask Google to index (or re-index) a URL using the Indexing API.

        Requires the 'indexing' OAuth scope. Officially for JobPosting/BroadcastEvent pages,
        but works for general pages with appropriate service account or user permissions.

        Args:
            url: Exact canonical page URL to submit
        """
        try:
            result = service.notify(url, "URL_UPDATED")
            return json.dumps({"success": True, **result}, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def batch_request_indexing(urls: str) -> str:
        """
        Request indexing for multiple URLs at once.

        Args:
            urls: Comma-separated list of page URLs to submit
        """
        url_list = [u.strip() for u in urls.split(",") if u.strip()]
        if not url_list:
            return json.dumps({"error": "No valid URLs provided."})
        try:
            results = service.batch_notify(url_list, "URL_UPDATED")
            success = sum(1 for r in results if r.get("success"))
            return json.dumps(
                {
                    "total": len(results),
                    "success": success,
                    "failed": len(results) - success,
                    "results": results,
                },
                indent=2,
                default=str,
            )
        except (ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def notify_url_deleted(url: str) -> str:
        """
        Notify Google that a URL has been deleted/removed so it can be de-indexed faster.

        Args:
            url: Exact canonical page URL that was deleted
        """
        try:
            result = service.notify(url, "URL_DELETED")
            return json.dumps({"success": True, **result}, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_indexing_status(url: str) -> str:
        """
        Get the status of a previous indexing notification for a URL.

        Args:
            url: The page URL to check
        """
        try:
            result = service.get_metadata(url)
            return json.dumps(result, indent=2, default=str)
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})
