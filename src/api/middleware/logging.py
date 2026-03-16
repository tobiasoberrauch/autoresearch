"""T064: Request logging and audit trail middleware for FR-009 reproducibility."""

import time
import logging
from uuid import uuid4
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("material_discovery.audit")


class AuditLogMiddleware(BaseHTTPMiddleware):
    """Log all API requests for audit and reproducibility (FR-009)."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid4())
        start_time = time.time()

        # Attach request ID to state for downstream use
        request.state.request_id = request_id

        user_id = request.headers.get("X-User-ID", "anonymous")
        logger.info(
            "request_start",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "user_id": user_id,
                "query_params": str(request.query_params),
            },
        )

        response = await call_next(request)

        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.info(
            "request_end",
            extra={
                "request_id": request_id,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        response.headers["X-Request-ID"] = request_id
        return response
