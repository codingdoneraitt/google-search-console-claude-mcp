"""
InspectionService — wraps the URL Inspection API (searchconsole v1).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from googleapiclient.errors import HttpError

from gsc.factory import GoogleServiceFactory

logger = logging.getLogger(__name__)


def _safe_str(val: object) -> Optional[str]:
    return str(val) if val is not None else None


class InspectionService:
    def __init__(self, factory: GoogleServiceFactory) -> None:
        self._factory = factory

    def inspect(
        self, site_url: str, page_url: str, language_code: str = "en-US"
    ) -> Dict[str, Any]:
        """Full URL inspection. Returns structured result."""
        svc = self._factory.url_inspection()
        raw = (
            svc.urlInspection()
            .index()
            .inspect(
                body={
                    "inspectionUrl": page_url,
                    "siteUrl": site_url,
                    "languageCode": language_code,
                }
            )
            .execute()
        )

        ir = raw.get("inspectionResult", {})
        idx = ir.get("indexStatusResult", {})
        mob = ir.get("mobileUsabilityResult", {})
        rich = ir.get("richResultsResult", {})
        amp = ir.get("ampResult", {})

        return {
            "page_url": page_url,
            "verdict": idx.get("verdict"),
            "indexing": {
                "coverage_state": idx.get("coverageState"),
                "indexing_state": idx.get("indexingState"),
                "last_crawl_time": _safe_str(idx.get("lastCrawlTime")),
                "page_fetch_state": idx.get("pageFetchState"),
                "google_canonical": idx.get("googleCanonical"),
                "user_canonical": idx.get("userCanonical"),
                "robots_txt_state": idx.get("robotsTxtState"),
                "crawled_as": idx.get("crawledAs"),
                "sitemaps": idx.get("sitemap", []),
                "referring_urls": idx.get("referringUrls", []),
            },
            "mobile_usability": {
                "verdict": mob.get("verdict"),
                "issues": [i.get("issueType") for i in mob.get("issues", [])],
            },
            "rich_results": {
                "verdict": rich.get("verdict"),
                "detected_items": [
                    {
                        "name": item.get("name"),
                        "issues": [
                            i.get("issueMessage") for i in item.get("items", [])
                        ],
                    }
                    for item in rich.get("detectedItems", [])
                ],
            },
            "amp": {
                "verdict": amp.get("verdict"),
                "amp_url": amp.get("ampUrl"),
                "amp_index_state": amp.get("ampIndexingState"),
                "issues": [i.get("issueMessage") for i in amp.get("issues", [])],
            },
        }

    def batch_inspect(self, site_url: str, urls: List[str]) -> List[Dict[str, Any]]:
        """Inspect multiple URLs. Returns summary for each."""
        results = []
        svc = self._factory.url_inspection()
        for url in urls:
            try:
                raw = (
                    svc.urlInspection()
                    .index()
                    .inspect(
                        body={
                            "inspectionUrl": url,
                            "siteUrl": site_url,
                        }
                    )
                    .execute()
                )
                idx = raw.get("inspectionResult", {}).get("indexStatusResult", {})
                results.append(
                    {
                        "url": url,
                        "verdict": idx.get("verdict"),
                        "coverage_state": idx.get("coverageState"),
                        "indexing_state": idx.get("indexingState"),
                        "last_crawl": _safe_str(idx.get("lastCrawlTime")),
                        "page_fetch_state": idx.get("pageFetchState"),
                        "robots_txt_state": idx.get("robotsTxtState"),
                        "google_canonical": idx.get("googleCanonical"),
                    }
                )
            except HttpError as exc:
                logger.warning("Inspection failed for %s: %s", url, exc.status_code)
                results.append({"url": url, "error": f"HTTP {exc.status_code}"})
        return results
