"""
MCP server composition root.

Wires together:
  CredentialProvider → GoogleServiceFactory → *Service → register tools on FastMCP

This module is the single place where dependencies are assembled (Composition Root pattern).
Nothing else in the codebase instantiates services directly.
"""

from __future__ import annotations

import logging

from fastmcp import FastMCP

from auth.credentials import CredentialProvider
from gsc.factory import GoogleServiceFactory
from gsc.analytics import AnalyticsService
from gsc.indexing import IndexingService
from gsc.inspection import InspectionService
from gsc.properties import PropertyService
from gsc.sitemaps import SitemapService
import tools.analytics as t_analytics
import tools.indexing as t_indexing
import tools.inspection as t_inspection
import tools.properties as t_properties
import tools.sitemaps as t_sitemaps

logger = logging.getLogger(__name__)


def create_server() -> FastMCP:
    """
    Build and return a fully configured FastMCP instance.

    Raises RuntimeError if credentials cannot be loaded.
    """
    mcp = FastMCP(
        "google-search-console",
        stateless_http=True,
        json_response=True,
    )

    credential_provider = CredentialProvider.from_environment()
    factory = GoogleServiceFactory(credential_provider)

    t_properties.register(mcp, PropertyService(factory))
    t_analytics.register(mcp, AnalyticsService(factory))
    t_inspection.register(mcp, InspectionService(factory))
    t_indexing.register(mcp, IndexingService(factory))
    t_sitemaps.register(mcp, SitemapService(factory))

    logger.info("MCP server configured with %d tool modules", 5)
    return mcp
