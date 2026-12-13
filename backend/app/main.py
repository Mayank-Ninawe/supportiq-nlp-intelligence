\
import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import api_router
from app.core.errors import SupportIQAPIError
from app.core.settings import settings
from app.schemas.errors import APIError, APIErrorResponse

logger = logging.getLogger("supportiq.api")

OPENAPI_TAGS = [
    {"name": "System", "description": "API health, model metadata, taxonomy, published evaluation metrics, and examples."},
    {"name": "Health", "description": "Process liveness and API readiness probes."},
    {"name": "Analysis", "description": "Intent classification using local TF-IDF and DistilBERT providers."},
    {"name": "Extraction", "description": "Deterministic extraction of business objects, structured slots, and lexical signals."},
    {"name": "Business Intelligence", "description": "Explainable intent refinement, issue categorization, priority policy, and review signals."},
    {"name": "Capabilities", "description": "Read-only runtime inventory of backend modules and API endpoints."},
]

app = FastAPI(
    title="SupportIQ API",
    description=(
        "Versioned API for customer-support intent classification, business-detail extraction, "
        "and explainable business-intelligence decisions. Customer text is not persisted by these API layers. "
        "Model scores are uncalibrated and business policies are versioned, manually authored rules."
    ),
    version="0.1.0",
    openapi_tags=OPENAPI_TAGS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time-Ms"],
)


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    """Attach a server-generated request ID and safe operational response headers."""
    request_id = uuid4().hex
    request.state.request_id = request_id
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.3f}"
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    # Support messages can contain personal data; do not let intermediaries cache API payloads.
    response.headers.setdefault("Cache-Control", "no-store")
    return response


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unavailable")


@app.exception_handler(SupportIQAPIError)
async def supportiq_api_error_handler(
    request: Request,
    exc: SupportIQAPIError,
) -> JSONResponse:
    payload = APIErrorResponse(
        error=APIError(
            code=exc.code,
            message=exc.message,
            request_id=_request_id(request),
            details=exc.details,
        )
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=payload.model_dump(exclude_none=True),
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    # Do not echo submitted values: customer messages may contain personal data.
    details = [
        {
            "location": ".".join(str(part) for part in error.get("loc", ())),
            "message": error.get("msg", "Invalid value."),
            "type": error.get("type", "validation_error"),
        }
        for error in exc.errors()
    ]
    payload = APIErrorResponse(
        error=APIError(
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            request_id=_request_id(request),
            details=details,
        )
    )
    return JSONResponse(
        status_code=422,
        content=payload.model_dump(exclude_none=True),
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    payload = APIErrorResponse(
        error=APIError(
            code=f"HTTP_{exc.status_code}",
            message=message,
            request_id=_request_id(request),
        )
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=payload.model_dump(exclude_none=True),
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception(
        "Unhandled SupportIQ API exception",
        extra={"request_id": _request_id(request)},
    )
    payload = APIErrorResponse(
        error=APIError(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected server error occurred.",
            request_id=_request_id(request),
        )
    )
    return JSONResponse(status_code=500, content=payload.model_dump(exclude_none=True))


@app.get("/", tags=["System"])
async def root():
    # Kept for backwards compatibility with the Phase 1 health test.
    return {
        "application": "SupportIQ",
        "service": "API",
        "version": app.version,
        "status": "running",
    }


app.include_router(api_router)
