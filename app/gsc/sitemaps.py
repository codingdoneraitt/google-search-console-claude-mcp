"""
SitemapService — wraps the Sitemaps resource of the webmasters v3 API.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from googleapiclient.errors import HttpError

from gsc.factory import GoogleServiceFactory

logger = logging.getLogger(__name__)


def _format_sitemap(s: dict[str, Any]) -> Dict[str, Any]:
    return {
        "path": s.get("path"),
        "last_submitted": s.get("lastSubmitted"),
        "last_downloaded": s.get("lastDownloaded"),
        "is_pending": s.get("isPending", False),
        "is_sitemaps_index": s.get("isSitemapsIndex", False),
        "warnings": int(s.get("warnings", 0)),
        "errors": int(s.get("errors", 0)),
        "contents": [
            {
                "type": c.get("type"),
                "submitted": c.get("submitted"),
                "indexed": c.get("indexed"),
            }
            for c in s.get("contents", [])
        ],
    }


class SitemapService:
    def __init__(self, factory: GoogleServiceFactory) -> None:
        self._factory = factory

    def list_all(self, site_url: str, sitemap_index: Optional[str] = None) -> List[Dict[str, Any]]:
        svc = self._factory.search_console()
        kwargs: Dict[str, Any] = {"siteUrl": site_url}
        if sitemap_index:
            kwargs["sitemapIndex"] = sitemap_index
        result = svc.sitemaps().list(**kwargs).execute()
        return [_format_sitemap(s) for s in result.get("sitemap", [])]

    def get(self, site_url: str, sitemap_url: str) -> Dict[str, Any]:
        svc = self._factory.search_console()
        raw = svc.sitemaps().get(siteUrl=site_url, feedpath=sitemap_url).execute()
        return _format_sitemap(raw)

    def submit(self, site_url: str, sitemap_url: str) -> None:
        svc = self._factory.search_console()
        svc.sitemaps().submit(siteUrl=site_url, feedpath=sitemap_url).execute()
        logger.info("Submitted sitemap %s for %s", sitemap_url, site_url)

    def delete(self, site_url: str, sitemap_url: str) -> None:
        svc = self._factory.search_console()
        svc.sitemaps().delete(siteUrl=site_url, feedpath=sitemap_url).execute()
        logger.info("Deleted sitemap %s for %s", sitemap_url, site_url)

    def refresh(self, site_url: str, sitemap_url: str) -> None:
        """Delete then resubmit a sitemap to force a fresh crawl."""
        self.delete(site_url, sitemap_url)
        self.submit(site_url, sitemap_url)
        logger.info("Refreshed sitemap %s for %s", sitemap_url, site_url)
