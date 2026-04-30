"""
Credential management using the Strategy pattern.

Two strategies are supported:
  - SecretsManagerStrategy: loads from AWS Secrets Manager (production)
  - EnvVarStrategy: loads from environment variables (local dev)

The CredentialProvider selects the strategy at construction time and
returns refreshed google.oauth2.credentials.Credentials objects.
Credentials are cached and automatically refreshed before expiry.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, cast

import boto3
from botocore.exceptions import ClientError
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/webmasters",
    "https://www.googleapis.com/auth/indexing",
]

_REFRESH_BUFFER_SECONDS = 300  # refresh 5 min before expiry


# ---------------------------------------------------------------------------
# Strategy interface
# ---------------------------------------------------------------------------


class _CredentialStrategy(ABC):
    """Abstract strategy for loading raw credential data."""

    @abstractmethod
    def load(self) -> dict[str, Any]:
        """
        Return a dict with keys: client_id, client_secret, refresh_token.
        Must never log or expose secret values.
        """


# ---------------------------------------------------------------------------
# Concrete strategies
# ---------------------------------------------------------------------------


class _SecretsManagerStrategy(_CredentialStrategy):
    """Loads credentials from AWS Secrets Manager."""

    def __init__(self, secret_name: str, region: str) -> None:
        self._secret_name = secret_name
        self._region = region

    def load(self) -> dict[str, Any]:
        client = boto3.client("secretsmanager", region_name=self._region)
        try:
            response = client.get_secret_value(SecretId=self._secret_name)
        except ClientError as exc:
            # Never include the raw error message in user-facing output.
            code = exc.response["Error"]["Code"]
            raise RuntimeError(
                f"Could not retrieve secret '{self._secret_name}' (AWS error code: {code})"
            ) from exc

        data = cast(dict[str, Any], json.loads(response["SecretString"]))
        _validate_credential_payload(data)
        return data


class _EnvVarStrategy(_CredentialStrategy):
    """Loads credentials from individual environment variables (local dev)."""

    _REQUIRED = ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN")

    def load(self) -> dict[str, Any]:
        missing = [k for k in self._REQUIRED if not os.environ.get(k)]
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}"
            )
        return {
            "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
        }


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _validate_credential_payload(data: dict[str, Any]) -> None:
    required = {"client_id", "client_secret", "refresh_token"}
    missing = required - set(data.keys())
    if missing:
        raise ValueError(f"Credential payload missing fields: {missing}")


# ---------------------------------------------------------------------------
# Provider (uses strategy + caching)
# ---------------------------------------------------------------------------


class CredentialProvider:
    """
    Thread-safe credential provider with automatic refresh caching.

    Usage:
        provider = CredentialProvider.from_environment()
        creds = provider.get()   # always returns valid, refreshed Credentials
    """

    def __init__(self, strategy: _CredentialStrategy) -> None:
        self._strategy = strategy
        self._credentials: Credentials | None = None
        self._lock = threading.Lock()

    # -- Factory constructors -----------------------------------------------

    @classmethod
    def from_environment(cls) -> "CredentialProvider":
        """
        Select strategy based on environment:
          - If GOOGLE_CREDENTIALS_SECRET_NAME is set → SecretsManagerStrategy
          - Otherwise → EnvVarStrategy
        """
        secret_name = os.environ.get("GOOGLE_CREDENTIALS_SECRET_NAME")
        if secret_name:
            region = os.environ.get("AWS_REGION", "eu-central-1")
            logger.info("Using SecretsManagerStrategy (secret: %s)", secret_name)
            strategy: _CredentialStrategy = _SecretsManagerStrategy(secret_name, region)
        else:
            logger.info("Using EnvVarStrategy")
            strategy = _EnvVarStrategy()
        return cls(strategy)

    # -- Public API ---------------------------------------------------------

    def get(self) -> Credentials:
        """Return valid, refreshed Google credentials (thread-safe)."""
        with self._lock:
            if self._needs_refresh():
                self._credentials = self._build_and_refresh()
            return self._credentials  # type: ignore[return-value]

    # -- Private helpers ----------------------------------------------------

    def _needs_refresh(self) -> bool:
        if self._credentials is None:
            return True
        if not self._credentials.valid:  # type: ignore[union-attr]
            return True
        if self._credentials.expiry:  # type: ignore[union-attr]
            remaining: float = (
                self._credentials.expiry.replace(tzinfo=timezone.utc)  # type: ignore[union-attr]
                - datetime.now(timezone.utc)
            ).total_seconds()
            return bool(remaining < _REFRESH_BUFFER_SECONDS)
        return False

    def _build_and_refresh(self) -> Credentials:
        data = self._strategy.load()
        creds = Credentials(  # type: ignore[no-untyped-call]
            token=None,
            refresh_token=data["refresh_token"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=data["client_id"],
            client_secret=data["client_secret"],
            scopes=SCOPES,
        )
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            raise RuntimeError(
                "Failed to refresh Google OAuth token. "
                "The refresh_token may be expired or revoked."
            ) from exc
        logger.info("Google credentials refreshed, expiry: %s", creds.expiry)
        return creds
