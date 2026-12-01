import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes.detection import router as detection_router

app = FastAPI(
    title="Disaster Assessment & Emergency Response System",
    version="0.1.0",
    description="Foundational API for disaster assessment and emergency response workflows.",
)
app.include_router(detection_router)

frontend_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
]
if not frontend_origins:
    frontend_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["status"])
async def root() -> dict[str, str]:
    return {
        "message": "Disaster Assessment & Emergency Response System API",
        "status": "available",
        "docs": "/docs",
    }


@app.get("/health", tags=["status"])
async def health() -> dict[str, str]:
    return {"status": "healthy", "version": app.version}
