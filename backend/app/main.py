import logging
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

app = FastAPI(
    title="SupportIQ API",
    description=(
        "Versioned API for customer-support intent classification, "
        "business-detail extraction and explainable priority analysis."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request.state.request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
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
