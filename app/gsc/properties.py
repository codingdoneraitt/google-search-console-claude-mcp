"""
PropertyService — manages Search Console site properties.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, asdict
from typing import List

from googleapiclient.errors import HttpError

from gsc.factory import GoogleServiceFactory

logger = logging.getLogger(__name__)


@dataclass
class Property:
    url: str
    permission_level: str


class PropertyService:
    def __init__(self, factory: GoogleServiceFactory) -> None:
        self._factory = factory

    def list_all(self) -> List[Property]:
        svc = self._factory.search_console()
        result = svc.sites().list().execute()
        return [
            Property(url=s["siteUrl"], permission_level=s.get("permissionLevel", ""))
            for s in result.get("siteEntry", [])
        ]

    def get(self, site_url: str) -> dict:
        svc = self._factory.search_console()
        return svc.sites().get(siteUrl=site_url).execute()

    def add(self, site_url: str) -> None:
        svc = self._factory.search_console()
        svc.sites().add(siteUrl=site_url).execute()
        logger.info("Added property: %s", site_url)

    def delete(self, site_url: str) -> None:
        svc = self._factory.search_console()
        svc.sites().delete(siteUrl=site_url).execute()
        logger.warning("Deleted property: %s", site_url)
