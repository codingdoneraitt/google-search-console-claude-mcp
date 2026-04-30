"""Tests for AnalyticsService."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from gsc.analytics import AnalyticsService, _parse_dimensions, _build_dimension_filter


# ─── Unit tests ──────────────────────────────────────────────────────────────


class TestParseDimensions:
    def test_single_valid(self):
        assert _parse_dimensions("query") == ["query"]

    def test_multiple_valid(self):
        assert _parse_dimensions("query, page") == ["query", "page"]

    def test_invalid_raises(self):
        with pytest.raises(ValueError, match="Invalid dimensions"):
            _parse_dimensions("invalid_dim")


class TestBuildDimensionFilter:
    def test_no_filters(self):
        assert _build_dimension_filter(None, None, None, None) is None

    def test_page_filter(self):
        result = _build_dimension_filter("/exams", None, None, None)
        assert result is not None
        assert result[0]["filters"][0]["dimension"] == "page"
        assert result[0]["filters"][0]["expression"] == "/exams"

    def test_device_validation(self):
        with pytest.raises(ValueError, match="Invalid device filter"):
            _build_dimension_filter(None, None, None, "INVALID")

    def test_country_uppercased(self):
        result = _build_dimension_filter(None, None, "ind", None)
        assert result[0]["filters"][0]["expression"] == "IND"


# ─── Integration-style tests (mocked API) ────────────────────────────────────


@pytest.fixture()
def mock_factory():
    factory = MagicMock()
    svc = MagicMock()
    factory.search_console.return_value = svc
    svc.searchanalytics.return_value.query.return_value.execute.return_value = {
        "rows": [
            {
                "keys": ["example keyword query"],
                "clicks": 11,
                "impressions": 400,
                "ctr": 0.0275,
                "position": 8.5,
            },
            {
                "keys": ["another keyword query"],
                "clicks": 4,
                "impressions": 120,
                "ctr": 0.033,
                "position": 12.1,
            },
        ]
    }
    return factory


class TestAnalyticsService:
    def test_query_returns_formatted_rows(self, mock_factory):
        svc = AnalyticsService(mock_factory)
        result = svc.query("https://example.com/", dimensions="query", row_limit=10)
        assert result["total_rows"] == 2
        assert result["rows"][0]["query"] == "example keyword query"
        assert result["rows"][0]["clicks"] == 11
        assert result["rows"][0]["ctr"] == 2.75  # ×100

    def test_query_invalid_search_type_raises(self, mock_factory):
        svc = AnalyticsService(mock_factory)
        with pytest.raises(ValueError, match="Invalid search_type"):
            svc.query("https://example.com/", search_type="fax")

    def test_row_limit_clamped(self, mock_factory):
        svc = AnalyticsService(mock_factory)
        svc.query("https://example.com/", row_limit=99999)
        # Check the API was called with clamped limit
        call_body = (
            mock_factory.search_console().searchanalytics().query.call_args[1]["body"]
        )
        assert call_body["rowLimit"] == 25_000

    def test_compare_periods(self, mock_factory):
        # Make the mock return different data for two calls
        mock_factory.search_console().searchanalytics().query().execute.side_effect = [
            {
                "rows": [
                    {
                        "keys": ["exam prep"],
                        "clicks": 5,
                        "impressions": 100,
                        "ctr": 0.05,
                        "position": 10.0,
                    }
                ]
            },
            {
                "rows": [
                    {
                        "keys": ["exam prep"],
                        "clicks": 8,
                        "impressions": 150,
                        "ctr": 0.053,
                        "position": 9.0,
                    }
                ]
            },
        ]
        svc = AnalyticsService(mock_factory)
        result = svc.compare_periods(
            "https://example.com/",
            period1_start="2026-01-01",
            period1_end="2026-01-28",
            period2_start="2026-02-01",
            period2_end="2026-02-28",
        )
        assert result["comparison"][0]["click_change"] == 3
        assert result["comparison"][0]["click_change_pct"] == 60.0
