"""MCP tools — Property management."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from fastmcp import FastMCP
from googleapiclient.errors import HttpError

if TYPE_CHECKING:
    from gsc.properties import PropertyService


def register(mcp: FastMCP, service: "PropertyService") -> None:
    """Register all property tools on the given FastMCP instance."""

    @mcp.tool()
    def list_properties() -> str:
        """List all Google Search Console properties (sites) in the account."""
        try:
            props = service.list_all()
            return json.dumps(
                {
                    "total": len(props),
                    "properties": [
                        {"url": p.url, "permission_level": p.permission_level}
                        for p in props
                    ],
                },
                indent=2,
            )
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_property(site_url: str) -> str:
        """
        Get details for a specific Search Console property.

        Args:
            site_url: Property URL e.g. 'https://example.com/' or 'sc-domain:example.com'
        """
        try:
            return json.dumps(service.get(site_url), indent=2, default=str)
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def add_property(site_url: str) -> str:
        """
        Add a new property to Search Console.

        Args:
            site_url: Full URL including protocol e.g. 'https://example.com/'
        """
        try:
            service.add(site_url)
            return json.dumps({"success": True, "added": site_url})
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def delete_property(site_url: str) -> str:
        """
        Remove a property from Search Console. Does NOT affect the website itself.

        Args:
            site_url: Property URL to remove
        """
        try:
            service.delete(site_url)
            return json.dumps({"success": True, "deleted": site_url})
        except (HttpError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})
