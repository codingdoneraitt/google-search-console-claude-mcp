"""
IndexingService — wraps the Google Indexing API (indexing v3).

The Indexing API allows submitting URL_UPDATED and URL_DELETED notifications.
Officially it supports pages with JobPosting or BroadcastEvent schema, but
works for general pages when using a service account.
Requires the 'indexing' OAuth scope.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from googleapiclient.errors import HttpError

from gsc.factory import GoogleServiceFactory

logger = logging.getLogger(__name__)

_VALID_TYPES = frozenset({"URL_UPDATED", "URL_DELETED"})


class IndexingService:
    def __init__(self, factory: GoogleServiceFactory) -> None:
        self._factory = factory

    def notify(
        self, url: str, notification_type: str = "URL_UPDATED"
    ) -> Dict[str, Any]:
        """
        Publish an indexing notification for a single URL.

        Args:
            url: The canonical page URL.
            notification_type: 'URL_UPDATED' (request indexing) or 'URL_DELETED'.
        """
        if notification_type not in _VALID_TYPES:
            raise ValueError(f"notification_type must be one of {_VALID_TYPES}")

        svc = self._factory.indexing()
        result = (
            svc.urlNotifications()
            .publish(
                body={
                    "url": url,
                    "type": notification_type,
                }
            )
            .execute()
        )

        metadata = result.get("urlNotificationMetadata", {})
        latest = metadata.get("latestUpdate", {})
        return {
            "url": url,
            "type": notification_type,
            "notify_time": latest.get("notifyTime"),
        }

    def batch_notify(
        self, urls: List[str], notification_type: str = "URL_UPDATED"
    ) -> List[Dict[str, Any]]:
        """Publish indexing notifications for multiple URLs."""
        if notification_type not in _VALID_TYPES:
            raise ValueError(f"notification_type must be one of {_VALID_TYPES}")

        svc = self._factory.indexing()
        results = []
        for url in urls:
            try:
                result = (
                    svc.urlNotifications()
                    .publish(body={"url": url, "type": notification_type})
                    .execute()
                )
                metadata = result.get("urlNotificationMetadata", {})
                latest = metadata.get("latestUpdate", {})
                results.append(
                    {
                        "url": url,
                        "success": True,
                        "notify_time": latest.get("notifyTime"),
                    }
                )
            except HttpError as exc:
                logger.warning(
                    "Indexing notification failed for %s: %s", url, exc.status_code
                )
                results.append(
                    {"url": url, "success": False, "error": f"HTTP {exc.status_code}"}
                )
        return results

    def get_metadata(self, url: str) -> Dict[str, Any]:
        """Get indexing notification metadata for a URL."""
        svc = self._factory.indexing()
        return svc.urlNotifications().getMetadata(url=url).execute()  # type: ignore[no-any-return]
