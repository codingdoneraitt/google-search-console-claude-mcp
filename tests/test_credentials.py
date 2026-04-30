"""Tests for CredentialProvider."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from auth.credentials import CredentialProvider, _validate_credential_payload


class TestValidatePayload:
    def test_valid(self):
        _validate_credential_payload(
            {"client_id": "x", "client_secret": "y", "refresh_token": "z"}
        )

    def test_missing_key_raises(self):
        with pytest.raises(ValueError, match="missing fields"):
            _validate_credential_payload({"client_id": "x"})


class TestCredentialProvider:
    def test_env_var_strategy_missing_vars_raises(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
        monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
        monkeypatch.delenv("GOOGLE_REFRESH_TOKEN", raising=False)
        monkeypatch.delenv("GOOGLE_CREDENTIALS_SECRET_NAME", raising=False)

        provider = CredentialProvider.from_environment()
        with pytest.raises(
            EnvironmentError, match="Missing required environment variables"
        ):
            provider._build_and_refresh()

    def test_secrets_manager_strategy_selected_when_env_var_set(self, monkeypatch):
        monkeypatch.setenv("GOOGLE_CREDENTIALS_SECRET_NAME", "my-secret")
        from auth.credentials import _SecretsManagerStrategy

        provider = CredentialProvider.from_environment()
        assert isinstance(provider._strategy, _SecretsManagerStrategy)

    def test_env_var_strategy_selected_when_no_secret_name(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CREDENTIALS_SECRET_NAME", raising=False)
        from auth.credentials import _EnvVarStrategy

        provider = CredentialProvider.from_environment()
        assert isinstance(provider._strategy, _EnvVarStrategy)

    def test_credentials_cached(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CREDENTIALS_SECRET_NAME", raising=False)
        provider = CredentialProvider.from_environment()

        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_creds.expiry = None
        provider._credentials = mock_creds

        result = provider.get()
        assert result is mock_creds
