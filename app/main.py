"""
Entry point — starts the MCP server with streamable-http transport.
AWS Lambda Web Adapter translates Lambda invocations into HTTP requests
directed at this server on PORT (default 8080).
"""

from __future__ import annotations

import logging
import os
import sys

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

    logger.info("Starting GSC MCP server on %s:%d", host, port)
    mcp = create_server()
    mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
