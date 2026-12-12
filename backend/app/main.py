from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="SupportIQ API",
    description=(
        "Customer Support Intelligence "
        "and NLP Analysis API."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
async def root():
    return {
        "application": "SupportIQ",
        "service": "API",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health/live", tags=["Health"])
async def health_live():
    return {
        "status": "alive",
        "service": "SupportIQ API",
    }
