
from app.api.dashboard import router as dashboard_router
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.questions import router as questions_router
from app.api.practice import router as practice_router
from app.api.mocks import router as mocks_router
from app.api.academic_mocks import router as academic_mock_router
from app.api.progress import router as progress_router
from app.api.bank import router as bank_router


app = FastAPI(
    title="dMAT Practice API",
    description="Backend API for the dMAT Practice Platform",
    version="1.0.0",
)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "https://miniature-bassoon-97vgjqvj7jg73rp-3000.app.github.dev",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(questions_router)
app.include_router(practice_router)
app.include_router(mocks_router)
app.include_router(academic_mock_router)
app.include_router(progress_router)
app.include_router(bank_router)


@app.get("/")
def root():
    return {
        "message": "dMAT Practice API is running",
        "status": "ok",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }
