"""MCP tools — Search Analytics."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import TYPE_CHECKING, Optional

from fastmcp import FastMCP
from googleapiclient.errors import HttpError

if TYPE_CHECKING:
    from gsc.analytics import AnalyticsService


def register(mcp: FastMCP, service: "AnalyticsService") -> None:

    @mcp.tool()
    def get_search_performance(
        site_url: str,
        dimensions: str = "query",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        row_limit: int = 25,
        search_type: str = "web",
        aggregation_type: str = "auto",
        filter_page: Optional[str] = None,
        filter_query: Optional[str] = None,
        filter_country: Optional[str] = None,
        filter_device: Optional[str] = None,
        start_row: int = 0,
    ) -> str:
        """
        Query Search Console analytics with full dimension and filter support.

        Args:
            site_url: Property URL e.g. 'https://example.com/'
            dimensions: Comma-separated — query, page, country, device, date, searchAppearance
            start_date: YYYY-MM-DD (default: 28 days ago)
            end_date: YYYY-MM-DD (default: yesterday)
            row_limit: Max rows 1–25000 (default 25)
            search_type: web | image | video | news | discover | googleNews
            aggregation_type: auto | byPage | byProperty
            filter_page: Filter results to URLs containing this string
            filter_query: Filter results to queries containing this string
            filter_country: Filter by 3-letter country code e.g. 'IND', 'USA'
            filter_device: Filter by device: DESKTOP | MOBILE | TABLET
            start_row: Pagination offset (default 0)
        """
        try:
            result = service.query(
                site_url,
                start_date=start_date,
                end_date=end_date,
                dimensions=dimensions,
                row_limit=row_limit,
                search_type=search_type,
                aggregation_type=aggregation_type,
                filter_page=filter_page,
                filter_query=filter_query,
                filter_country=filter_country,
                filter_device=filter_device,
                start_row=start_row,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_top_queries(
        site_url: str,
        days: int = 28,
        row_limit: int = 25,
        search_type: str = "web",
        filter_page: Optional[str] = None,
    ) -> str:
        """
        Get top search queries by clicks.

        Args:
            site_url: Property URL
            days: Past N days (default 28)
            row_limit: Max results (default 25)
            search_type: web | image | video | news
            filter_page: Restrict to queries landing on this page substring
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="query",
                row_limit=row_limit,
                search_type=search_type,
                filter_page=filter_page,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_top_pages(
        site_url: str,
        days: int = 28,
        row_limit: int = 25,
        search_type: str = "web",
        filter_query: Optional[str] = None,
    ) -> str:
        """
        Get top performing pages by clicks.

        Args:
            site_url: Property URL
            days: Past N days (default 28)
            row_limit: Max results (default 25)
            search_type: web | image | video | news
            filter_query: Restrict to pages ranking for this query substring
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="page",
                row_limit=row_limit,
                search_type=search_type,
                filter_query=filter_query,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_performance_by_country(
        site_url: str, days: int = 28, row_limit: int = 50
    ) -> str:
        """
        Click/impression breakdown by country.

        Args:
            site_url: Property URL
            days: Past N days
            row_limit: Max results
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="country",
                row_limit=row_limit,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_performance_by_device(site_url: str, days: int = 28) -> str:
        """
        Click/impression breakdown by device (desktop, mobile, tablet).

        Args:
            site_url: Property URL
            days: Past N days
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="device",
                row_limit=10,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_daily_trend(
        site_url: str,
        days: int = 28,
        filter_page: Optional[str] = None,
        filter_query: Optional[str] = None,
    ) -> str:
        """
        Daily click/impression trend data.

        Args:
            site_url: Property URL
            days: Past N days
            filter_page: Optional page URL substring filter
            filter_query: Optional query substring filter
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="date",
                row_limit=days + 5,
                filter_page=filter_page,
                filter_query=filter_query,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_page_queries(
        site_url: str,
        page_url: str,
        days: int = 28,
        row_limit: int = 25,
    ) -> str:
        """
        Get all queries driving traffic to a specific page.

        Args:
            site_url: Property URL
            page_url: Exact page URL to analyse
            days: Past N days
            row_limit: Max results
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="query",
                row_limit=row_limit,
                filter_page=page_url,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def get_search_appearance_breakdown(site_url: str, days: int = 28) -> str:
        """
        Performance by search appearance type (web, AMP, rich results, image pack, etc.).

        Args:
            site_url: Property URL
            days: Past N days
        """
        today = date.today()
        try:
            result = service.query(
                site_url,
                start_date=str(today - timedelta(days=days)),
                end_date=str(today - timedelta(days=1)),
                dimensions="searchAppearance",
                row_limit=50,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})

    @mcp.tool()
    def compare_periods(
        site_url: str,
        period1_start: str,
        period1_end: str,
        period2_start: str,
        period2_end: str,
        dimensions: str = "query",
        row_limit: int = 25,
    ) -> str:
        """
        Compare search performance between two date ranges.

        Args:
            site_url: Property URL
            period1_start: First period start YYYY-MM-DD
            period1_end: First period end YYYY-MM-DD
            period2_start: Second period start YYYY-MM-DD
            period2_end: Second period end YYYY-MM-DD
            dimensions: query | page | country | device
            row_limit: Max rows per period
        """
        try:
            result = service.compare_periods(
                site_url,
                period1_start=period1_start,
                period1_end=period1_end,
                period2_start=period2_start,
                period2_end=period2_end,
                dimensions=dimensions,
                row_limit=row_limit,
            )
            return json.dumps(result, indent=2, default=str)
        except (HttpError, ValueError, RuntimeError) as exc:
            return json.dumps({"error": str(exc)})
