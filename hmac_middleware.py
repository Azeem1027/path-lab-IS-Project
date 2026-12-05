"""HMAC-SHA256 request verification middleware with anti-replay protection."""

import hashlib
import hmac
import os
import time
from dotenv import load_dotenv
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH, override=False)

HTML_PAGE_PATHS = {
    "/",
    "/admin",
    "/admin-dashboard",
    "/doctor-dashboard",
    "/technician-dashboard",
    "/patient-dashboard",
}

DOCS_PATHS = {"/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc"}

STATIC_EXTENSIONS = (".html", ".js", ".css")


def _should_skip_verification(request: Request) -> bool:
    """Return True for static assets, HTML pages, API docs, and CORS preflight."""
    if request.method == "OPTIONS":
        return True

    path = request.url.path
    if path in HTML_PAGE_PATHS or path in DOCS_PATHS or path == "/favicon.ico":
        return True

    if path.startswith("/static/"):
        return True

    if path.endswith(STATIC_EXTENSIONS):
        return True

    return False


class HMACVerificationMiddleware(BaseHTTPMiddleware):
    """Verify X-Timestamp and X-Signature (HMAC-SHA256) on incoming API requests."""

    async def dispatch(self, request: Request, call_next):
        hmac_enabled = os.getenv("HMAC_ENABLED", "true").strip().lower()
        if hmac_enabled == "false" or _should_skip_verification(request):
            return await call_next(request)

        hmac_secret = os.getenv("HMAC_SECRET", "")
        if not hmac_secret:
            return JSONResponse(
                status_code=500,
                content={"detail": "HMAC_SECRET is not configured on the server"},
            )

        timestamp_header = request.headers.get("X-Timestamp")
        signature_header = request.headers.get("X-Signature")
        if not timestamp_header or not signature_header:
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing HMAC headers"},
            )

        try:
            timestamp = int(timestamp_header)
        except ValueError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid HMAC timestamp"},
            )

        if abs(time.time() - timestamp) > 60:
            return JSONResponse(
                status_code=401,
                content={"detail": "Request timestamp expired"},
            )

        body = await request.body()

        # Re-inject body into receive so downstream handlers can always read it
        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        request._receive = receive

        message = f"{timestamp}.".encode("utf-8") + body
        expected_signature = hmac.new(
            hmac_secret.encode("utf-8"),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature_header.strip().lower()):
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid HMAC signature"},
            )

        return await call_next(request)
