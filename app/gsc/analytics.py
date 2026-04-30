"""
AnalyticsService — wraps the Search Analytics (searchanalytics.query) endpoint.

Dimension constants are kept here so callers don't use raw strings.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from gsc.factory import GoogleServiceFactory

logger = logging.getLogger(__name__)

# Valid single dimensions accepted by the API
VALID_DIMENSIONS = frozenset(
    {"query", "page", "country", "device", "date", "searchAppearance"}
)
VALID_SEARCH_TYPES = frozenset(
    {"web", "image", "video", "news", "discover", "googleNews"}
)
VALID_AGGREGATION_TYPES = frozenset({"auto", "byPage", "byProperty"})


def _default_dates() -> tuple[str, str]:
    today = date.today()
    return str(today - timedelta(days=28)), str(today - timedelta(days=1))


def _parse_dimensions(raw: str) -> List[str]:
    dims = [d.strip() for d in raw.split(",") if d.strip()]
    invalid = [d for d in dims if d not in VALID_DIMENSIONS]
    if invalid:
        raise ValueError(
            f"Invalid dimensions: {invalid}. Valid: {sorted(VALID_DIMENSIONS)}"
        )
    return dims


def _build_dimension_filter(
    filter_page: Optional[str],
    filter_query: Optional[str],
    filter_country: Optional[str],
    filter_device: Optional[str],
) -> Optional[list[dict[str, Any]]]:
    filters = []
    if filter_page:
        filters.append(
            {"dimension": "page", "operator": "contains", "expression": filter_page}
        )
    if filter_query:
        filters.append(
            {"dimension": "query", "operator": "contains", "expression": filter_query}
        )
    if filter_country:
        filters.append(
            {
                "dimension": "country",
                "operator": "equals",
                "expression": filter_country.upper(),
            }
        )
    if filter_device:
        valid_devices = {"DESKTOP", "MOBILE", "TABLET"}
        dev = filter_device.upper()
        if dev not in valid_devices:
            raise ValueError(
                f"Invalid device filter '{filter_device}'. Must be one of {valid_devices}."
            )
        filters.append({"dimension": "device", "operator": "equals", "expression": dev})
    return [{"filters": filters}] if filters else None


class AnalyticsService:
    def __init__(self, factory: GoogleServiceFactory) -> None:
        self._factory = factory

    def query(
        self,
        site_url: str,
        *,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        dimensions: str = "query",
        row_limit: int = 25,
        search_type: str = "web",
        aggregation_type: str = "auto",
        filter_page: Optional[str] = None,
        filter_query: Optional[str] = None,
        filter_country: Optional[str] = None,
        filter_device: Optional[str] = None,
        start_row: int = 0,
    ) -> Dict[str, Any]:
        """
        Execute a flexible searchanalytics.query request.

        Returns a dict with 'rows' (formatted) and metadata.
        """
        if search_type not in VALID_SEARCH_TYPES:
            raise ValueError(
                f"Invalid search_type '{search_type}'. Valid: {sorted(VALID_SEARCH_TYPES)}"
            )
        if aggregation_type not in VALID_AGGREGATION_TYPES:
            raise ValueError(f"Invalid aggregation_type '{aggregation_type}'.")

        sd, ed = _default_dates()
        start_date = start_date or sd
        end_date = end_date or ed
        dims = _parse_dimensions(dimensions)
        row_limit = max(1, min(row_limit, 25_000))

        body: Dict[str, Any] = {
            "startDate": start_date,
            "endDate": end_date,
            "dimensions": dims,
            "rowLimit": row_limit,
            "startRow": start_row,
            "searchType": search_type,
            "aggregationType": aggregation_type,
        }

        filter_groups = _build_dimension_filter(
            filter_page, filter_query, filter_country, filter_device
        )
        if filter_groups:
            body["dimensionFilterGroups"] = filter_groups

        svc = self._factory.search_console()
        result = svc.searchanalytics().query(siteUrl=site_url, body=body).execute()

        rows = []
        for row in result.get("rows", []):
            entry: Dict[str, Any] = dict(zip(dims, row["keys"]))
            entry["clicks"] = int(row.get("clicks", 0))
            entry["impressions"] = int(row.get("impressions", 0))
            entry["ctr"] = round(row.get("ctr", 0) * 100, 2)
            entry["position"] = round(row.get("position", 0), 1)
            rows.append(entry)

        return {
            "site_url": site_url,
            "period": f"{start_date} to {end_date}",
            "search_type": search_type,
            "dimensions": dims,
            "total_rows": len(rows),
            "rows": rows,
        }

    def compare_periods(
        self,
        site_url: str,
        period1_start: str,
        period1_end: str,
        period2_start: str,
        period2_end: str,
        dimensions: str = "query",
        row_limit: int = 25,
    ) -> Dict[str, Any]:
        dims = _parse_dimensions(dimensions)

        def _fetch(start: str, end: str) -> dict[str, dict[str, Any]]:
            result = self.query(
                site_url,
                start_date=start,
                end_date=end,
                dimensions=dimensions,
                row_limit=row_limit,
            )
            return {
                "|".join(str(row[d]) for d in dims): {
                    "clicks": row["clicks"],
                    "impressions": row["impressions"],
                    "ctr": row["ctr"],
                    "position": row["position"],
                }
                for row in result["rows"]
            }

        p1 = _fetch(period1_start, period1_end)
        p2 = _fetch(period2_start, period2_end)

        all_keys = sorted(set(p1) | set(p2))
        _zero = {"clicks": 0, "impressions": 0, "ctr": 0.0, "position": 0.0}
        comparison = []
        for key in all_keys:
            dim_vals = dict(zip(dims, key.split("|")))
            r1, r2 = p1.get(key, _zero), p2.get(key, _zero)
            click_diff = r2["clicks"] - r1["clicks"]
            comparison.append(
                {
                    **dim_vals,
                    "period1": r1,
                    "period2": r2,
                    "click_change": click_diff,
                    "click_change_pct": round(click_diff / r1["clicks"] * 100, 1)
                    if r1["clicks"]
                    else None,
                }
            )

        comparison.sort(key=lambda x: abs(x["click_change"]), reverse=True)
        return {
            "site_url": site_url,
            "period1": f"{period1_start} to {period1_end}",
            "period2": f"{period2_start} to {period2_end}",
            "total": len(comparison),
            "comparison": comparison[:row_limit],
        }
