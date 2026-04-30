"""
Bearer token authentication middleware.

Uses constant-time comparison to prevent timing attacks.
All rejected requests return an identical 401 response to avoid
leaking whether the token format was wrong vs the value.
"""

from __future__ import annotations

import secrets
from typing import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

_UNAUTHORIZED = Response(
    content='{"error":"Unauthorized"}',
    status_code=401,
    media_type="application/json",
)

_PREFIX = "Bearer "


class BearerTokenMiddleware(BaseHTTPMiddleware):
    """
    Validates Authorization: Bearer <token> on every incoming request.

    Uses secrets.compare_digest for constant-time comparison.
    Health/readiness probes on non-POST methods bypass auth.
    """

    def __init__(self, app: ASGIApp, api_key: str) -> None:
        super().__init__(app)
        if not api_key:
            raise ValueError("api_key must not be empty")
        self._api_key_bytes = api_key.encode("utf-8")

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Allow OPTIONS (CORS pre-flight) and GET without auth
        # so Claude can reach the MCP discovery endpoint.
        if request.method in {"OPTIONS", "GET"}:
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith(_PREFIX):
            return _UNAUTHORIZED

        token = auth_header[len(_PREFIX) :]
        if not secrets.compare_digest(token.encode("utf-8"), self._api_key_bytes):
            return _UNAUTHORIZED

        return await call_next(request)
