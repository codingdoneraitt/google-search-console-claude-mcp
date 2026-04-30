"""
Google API Service Factory.

Centralises construction of all Google API client objects so services
never need to know about credential management directly.
Follows the Factory pattern and Dependency Inversion principle.
"""

from __future__ import annotations

import logging
from typing import Any

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from auth.credentials import CredentialProvider

logger = logging.getLogger(__name__)


class GoogleServiceFactory:
    """
    Builds authenticated Google API service objects on demand.

    All services share the same CredentialProvider instance, so
    token refreshes are coordinated and not duplicated.
    """

    def __init__(self, credential_provider: CredentialProvider) -> None:
        self._provider = credential_provider

    def _creds(self) -> Credentials:
        """Return fresh credentials from the provider."""
        return self._provider.get()

    def search_console(self) -> Any:
        """webmasters v3 — search analytics, sites, sitemaps."""
        return build("webmasters", "v3", credentials=self._creds(), cache_discovery=False)  # type: ignore[no-untyped-call]

    def url_inspection(self) -> Any:
        """searchconsole v1 — URL Inspection API."""
        return build("searchconsole", "v1", credentials=self._creds(), cache_discovery=False)  # type: ignore[no-untyped-call]

    def indexing(self) -> Any:
        """indexing v3 — Google Indexing API."""
        return build("indexing", "v3", credentials=self._creds(), cache_discovery=False)  # type: ignore[no-untyped-call]
