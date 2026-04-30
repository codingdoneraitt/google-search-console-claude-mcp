"""
Integration tests — exercises real Google API calls using credentials from .env.

Run locally (requires valid credentials in .env):
    cd google-search-console
    source .env
    pytest tests/test_integration.py -v -m integration

All tests are skipped automatically in CI when credentials are absent.
"""

from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

# app/ is already on sys.path via conftest.py, but guard in case tests run standalone
_APP_DIR = str(Path(__file__).parent.parent / "app")
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)


# ---------------------------------------------------------------------------
# Load .env for local runs (does not override existing env vars)
# ---------------------------------------------------------------------------


def _load_dotenv() -> None:
    env_file = Path(__file__).parent.parent / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


# ---------------------------------------------------------------------------
# Skip when credentials are absent (CI)
# ---------------------------------------------------------------------------

_REQUIRED_ENV = (
    "GOOGLE_CLIENT_ID",
    "GOOGLE_CLIENT_SECRET",
    "GOOGLE_REFRESH_TOKEN",
    "GSC_SITE_URL",
    "GSC_HOME_URL",
)
_HAS_CREDS = all(os.environ.get(k) for k in _REQUIRED_ENV)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not _HAS_CREDS, reason="Google credentials not in environment"),
]

# ---------------------------------------------------------------------------
# Fixtures (module-scoped — one auth round-trip per test run)
# ---------------------------------------------------------------------------

SITE_URL = os.environ.get("GSC_SITE_URL", "")
HOME_URL = os.environ.get("GSC_HOME_URL", "")


@pytest.fixture(scope="module")
def credential_provider() -> Any:
    from auth.credentials import CredentialProvider

    return CredentialProvider.from_environment()


@pytest.fixture(scope="module")
def factory(credential_provider: Any) -> Any:
    from gsc.factory import GoogleServiceFactory

    return GoogleServiceFactory(credential_provider)


@pytest.fixture(scope="module")
def property_svc(factory: Any) -> Any:
    from gsc.properties import PropertyService

    return PropertyService(factory)


@pytest.fixture(scope="module")
def analytics_svc(factory: Any) -> Any:
    from gsc.analytics import AnalyticsService

    return AnalyticsService(factory)


@pytest.fixture(scope="module")
def sitemap_svc(factory: Any) -> Any:
    from gsc.sitemaps import SitemapService

    return SitemapService(factory)


@pytest.fixture(scope="module")
def inspection_svc(factory: Any) -> Any:
    from gsc.inspection import InspectionService

    return InspectionService(factory)


@pytest.fixture(scope="module")
def indexing_svc(factory: Any) -> Any:
    from gsc.indexing import IndexingService

    return IndexingService(factory)


def _date_range(days_back_end: int = 3, window: int = 28) -> tuple[str, str]:
    end = date.today() - timedelta(days=days_back_end)
    start = end - timedelta(days=window - 1)
    return str(start), str(end)


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


class TestProperties:
    def test_list_returns_nonempty(self, property_svc: Any) -> None:
        props = property_svc.list_all()
        assert len(props) > 0

    def test_site_url_in_properties(self, property_svc: Any) -> None:
        props = property_svc.list_all()
        urls = [p.url for p in props]
        assert SITE_URL in urls, f"{SITE_URL} not found among properties: {urls}"

    def test_get_property_returns_dict(self, property_svc: Any) -> None:
        result = property_svc.get(SITE_URL)
        assert isinstance(result, dict)
        assert "siteUrl" in result


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------


class TestAnalytics:
    def test_top_queries(self, analytics_svc: Any) -> None:
        start, end = _date_range()
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="query",
            row_limit=10,
        )
        assert result["site_url"] == SITE_URL
        assert "rows" in result
        assert isinstance(result["rows"], list)

    def test_top_pages(self, analytics_svc: Any) -> None:
        start, end = _date_range()
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="page",
            row_limit=10,
        )
        assert isinstance(result["rows"], list)

    def test_daily_trend(self, analytics_svc: Any) -> None:
        start, end = _date_range(days_back_end=3, window=7)
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="date",
        )
        assert isinstance(result["rows"], list)

    def test_country_breakdown(self, analytics_svc: Any) -> None:
        start, end = _date_range()
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="country",
            row_limit=10,
        )
        assert isinstance(result["rows"], list)

    def test_device_breakdown(self, analytics_svc: Any) -> None:
        start, end = _date_range()
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="device",
        )
        assert isinstance(result["rows"], list)

    def test_row_fields(self, analytics_svc: Any) -> None:
        """Each row must contain the expected metric fields."""
        start, end = _date_range()
        result = analytics_svc.query(
            SITE_URL,
            start_date=start,
            end_date=end,
            dimensions="query",
            row_limit=5,
        )
        for row in result["rows"]:
            assert "clicks" in row
            assert "impressions" in row
            assert "ctr" in row
            assert "position" in row

    def test_compare_periods(self, analytics_svc: Any) -> None:
        end1 = date.today() - timedelta(days=3)
        start1 = end1 - timedelta(days=13)
        end2 = start1 - timedelta(days=1)
        start2 = end2 - timedelta(days=13)
        result = analytics_svc.compare_periods(
            SITE_URL,
            period1_start=str(start1),
            period1_end=str(end1),
            period2_start=str(start2),
            period2_end=str(end2),
            dimensions="query",
            row_limit=5,
        )
        assert "comparison" in result
        assert "period1" in result
        assert "period2" in result


# ---------------------------------------------------------------------------
# Sitemaps
# ---------------------------------------------------------------------------


class TestSitemaps:
    def test_list_sitemaps(self, sitemap_svc: Any) -> None:
        result = sitemap_svc.list_all(SITE_URL)
        assert isinstance(result, list)

    def test_sitemap_fields(self, sitemap_svc: Any) -> None:
        sitemaps = sitemap_svc.list_all(SITE_URL)
        if not sitemaps:
            pytest.skip("No sitemaps registered for this property")
        sm = sitemaps[0]
        assert "path" in sm
        assert "errors" in sm
        assert "warnings" in sm

    def test_get_sitemap(self, sitemap_svc: Any) -> None:
        sitemaps = sitemap_svc.list_all(SITE_URL)
        if not sitemaps:
            pytest.skip("No sitemaps registered for this property")
        path = sitemaps[0].get("path", "")
        if not path:
            pytest.skip("Sitemap has no path")
        result = sitemap_svc.get(SITE_URL, path)
        assert isinstance(result, dict)
        assert result.get("path") == path


# ---------------------------------------------------------------------------
# URL Inspection
# ---------------------------------------------------------------------------


class TestInspection:
    def test_inspect_home_page(self, inspection_svc: Any) -> None:
        result = inspection_svc.inspect(
            site_url=SITE_URL,
            page_url=HOME_URL,
        )
        assert isinstance(result, dict)
        assert result["page_url"] == HOME_URL
        assert "verdict" in result
        assert "indexing" in result
        assert "mobile_usability" in result

    def test_batch_inspect(self, inspection_svc: Any) -> None:
        urls = [HOME_URL, HOME_URL.rstrip("/") + "/pricing"]
        results = inspection_svc.batch_inspect(site_url=SITE_URL, urls=urls)
        assert len(results) == len(urls)
        for r in results:
            assert "url" in r
            # Either succeeded (has verdict) or failed gracefully (has error)
            assert "verdict" in r or "error" in r


# ---------------------------------------------------------------------------
# Indexing API
# ---------------------------------------------------------------------------


class TestIndexing:
    def test_get_metadata(self, indexing_svc: Any) -> None:
        """Metadata lookup should succeed for a known page."""
        result = indexing_svc.get_metadata(HOME_URL)
        assert isinstance(result, dict)

    def test_notify_url_updated(self, indexing_svc: Any) -> None:
        """Submit an indexing notification and verify the response structure."""
        result = indexing_svc.notify(HOME_URL, notification_type="URL_UPDATED")
        assert result["url"] == HOME_URL
        assert result["type"] == "URL_UPDATED"
        # notify_time may be None if the API omits it, but key must exist
        assert "notify_time" in result
