from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.firebase_setup import initialize_firebase
from app.routers import auth, projects, snippets
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Firebase services on startup and clean up on shutdown.

    Future consideration: add connection pool warming, background task
    schedulers, or health-check pings to Firebase on startup.
    """
    initialize_firebase(
        settings.firebase_service_account_path,
        settings.firebase_storage_bucket,
    )
    print("Firebase initialized successfully")
    yield
    print("Shutting down")


app = FastAPI(
    title="Musical Projects API",
    description="Lightweight backend for managing musical projects, notes, and audio snippets. "
    "Designed to serve both a JUCE DAW plugin and a React Native mobile app.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(snippets.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
async def health_check():
    """Return a simple health status for uptime monitoring and container orchestration probes.

    Future consideration: check Firebase connectivity and return degraded
    status if downstream services are unreachable.
    """
    return {"status": "healthy", "version": "0.1.0"}