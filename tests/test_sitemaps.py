"""Tests for SitemapService."""

from __future__ import annotations

from unittest.mock import MagicMock, call

import pytest

from gsc.sitemaps import SitemapService, _format_sitemap


class TestFormatSitemap:
    def test_formats_correctly(self):
        raw = {
            "path": "https://certcompanion.com/sitemap.xml",
            "lastSubmitted": "2026-01-01T00:00:00Z",
            "lastDownloaded": "2026-01-02T00:00:00Z",
            "isPending": False,
            "isSitemapsIndex": False,
            "warnings": "0",
            "errors": "1",
            "contents": [{"type": "web", "submitted": "100", "indexed": "90"}],
        }
        result = _format_sitemap(raw)
        assert result["path"] == "https://certcompanion.com/sitemap.xml"
        assert result["errors"] == 1
        assert result["contents"][0]["type"] == "web"

    def test_missing_optional_fields(self):
        result = _format_sitemap({"path": "/sitemap.xml"})
        assert result["warnings"] == 0
        assert result["contents"] == []


@pytest.fixture()
def mock_factory():
    factory = MagicMock()
    svc = MagicMock()
    factory.search_console.return_value = svc
    return factory, svc


class TestSitemapService:
    def test_list_all(self, mock_factory):
        factory, svc = mock_factory
        svc.sitemaps().list().execute.return_value = {
            "sitemap": [{"path": "https://certcompanion.com/sitemap.xml"}]
        }
        service = SitemapService(factory)
        result = service.list_all("https://certcompanion.com/")
        assert len(result) == 1
        assert result[0]["path"] == "https://certcompanion.com/sitemap.xml"

    def test_refresh_calls_delete_then_submit(self, mock_factory):
        factory, svc = mock_factory
        service = SitemapService(factory)
        service.refresh("https://certcompanion.com/", "https://certcompanion.com/sitemap.xml")

        delete_call = svc.sitemaps().delete
        submit_call = svc.sitemaps().submit
        delete_call.assert_called_once_with(
            siteUrl="https://certcompanion.com/",
            feedpath="https://certcompanion.com/sitemap.xml",
        )
        submit_call.assert_called_once_with(
            siteUrl="https://certcompanion.com/",
            feedpath="https://certcompanion.com/sitemap.xml",
        )
