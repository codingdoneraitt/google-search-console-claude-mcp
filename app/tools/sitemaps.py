"""MCP tools — Sitemap management."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Optional

from fastmcp import FastMCP
from googleapiclient.errors import HttpError

if TYPE_CHECKING:
    from gsc.sitemaps import SitemapService


def register(mcp: FastMCP, service: "SitemapService") -> None:

    @mcp.tool()
    def list_sitemaps(site_url: str, sitemap_index: Optional[str] = None) -> str:
        """
        List all sitemaps submitted to Search Console for a property.

        Args:
            site_url: Property URL
            sitemap_index: Optional sitemap index URL to filter by
        """
        try:
            sitemaps = service.list_all(site_url, sitemap_index)
            return json.dumps(
                {"total": len(sitemaps), "sitemaps": sitemaps}, indent=2, default=str
            )
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_sitemap(site_url: str, sitemap_url: str) -> str:
        """
        Get detailed information about a specific sitemap including errors and content counts.

        Args:
            site_url: Property URL
            sitemap_url: Full sitemap URL e.g. 'https://example.com/sitemap.xml'
        """
        try:
            result = service.get(site_url, sitemap_url)
            return json.dumps(result, indent=2, default=str)
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def submit_sitemap(site_url: str, sitemap_url: str) -> str:
        """
        Submit a sitemap to Google Search Console.

        Args:
            site_url: Property URL
            sitemap_url: Full URL of the sitemap to submit
        """
        try:
            service.submit(site_url, sitemap_url)
            return json.dumps(
                {"success": True, "submitted": sitemap_url, "property": site_url}
            )
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def delete_sitemap(site_url: str, sitemap_url: str) -> str:
        """
        Remove/unsubmit a sitemap from Search Console.

        Args:
            site_url: Property URL
            sitemap_url: Full URL of the sitemap to remove
        """
        try:
            service.delete(site_url, sitemap_url)
            return json.dumps({"success": True, "deleted": sitemap_url})
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def refresh_sitemap(site_url: str, sitemap_url: str) -> str:
        """
        Force re-submission of a sitemap (delete then resubmit) to trigger a fresh crawl.

        Args:
            site_url: Property URL
            sitemap_url: Full URL of the sitemap to refresh
        """
        try:
            service.refresh(site_url, sitemap_url)
            return json.dumps({"success": True, "refreshed": sitemap_url})
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})
