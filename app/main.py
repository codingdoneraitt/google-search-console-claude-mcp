"""
Entry point — starts the MCP server with streamable-http transport.
AWS Lambda Web Adapter translates Lambda invocations into HTTP requests
directed at this server on PORT (default 8080).

Bearer token auth is enforced when MCP_API_KEY is set in the environment.
"""

from __future__ import annotations

import logging
import os
import sys

from typing import Any, cast

import uvicorn

from auth.middleware import BearerTokenMiddleware
from server import create_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    stream=sys.stdout,
)

logger = logging.getLogger(__name__)


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    api_key = os.environ.get("MCP_API_KEY", "")

    mcp = create_server()
    app = cast(Any, mcp).streamable_http_app()

    if api_key:
        app.add_middleware(BearerTokenMiddleware, api_key=api_key)
        logger.info("Bearer token authentication enabled")
    else:
        logger.warning("MCP_API_KEY not set — server is unauthenticated!")

    logger.info("Starting GSC MCP server on %s:%d", host, port)
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
