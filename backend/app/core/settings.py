import os
from dataclasses import dataclass


DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)


def _read_cors_origins() -> tuple[str, ...]:
    raw_value = os.getenv("SUPPORTIQ_CORS_ORIGINS", "")
    if not raw_value.strip():
        return DEFAULT_CORS_ORIGINS

    origins = tuple(
        origin.strip().rstrip("/")
        for origin in raw_value.split(",")
        if origin.strip()
    )
    if not origins:
        return DEFAULT_CORS_ORIGINS
    if "*" in origins:
        raise ValueError(
            "SUPPORTIQ_CORS_ORIGINS must list explicit origins; "
            "wildcard origins are not allowed with credentialed CORS."
        )
    return origins


@dataclass(frozen=True)
class Settings:
    cors_allowed_origins: tuple[str, ...]


settings = Settings(cors_allowed_origins=_read_cors_origins())
