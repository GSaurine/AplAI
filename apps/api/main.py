from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.routers import ai_providers, applications, job_sources, jobs, outreach, profile

REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_migrations() -> None:
    """Applies pending Alembic migrations on startup so `uvicorn
    apps.api.main:app` alone is enough to get a working DB schema."""
    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    command.upgrade(cfg, "head")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _run_migrations()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="AplAI", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(profile.router)
    app.include_router(jobs.router)
    app.include_router(job_sources.router)
    app.include_router(applications.router)
    app.include_router(ai_providers.router)
    app.include_router(outreach.router)

    @app.get("/api/health")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run("apps.api.main:app", host="127.0.0.1", port=8000, reload=False)
