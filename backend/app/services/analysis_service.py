from typing import NoReturn

from app.core.errors import SupportIQAPIError
from app.schemas.analysis import AnalysisRequest


def ensure_analysis_available(payload: AnalysisRequest) -> NoReturn:
    # Intentionally do not log or persist payload.text. Customer messages may
    # contain personal or confidential information.
    del payload
    raise SupportIQAPIError(
        status_code=503,
        code="ANALYSIS_PIPELINE_UNAVAILABLE",
        message=(
            "The analysis pipeline is not available yet. "
            "Train and register a model before requesting predictions."
        ),
        details={"analysis_status": "not_configured"},
    )
