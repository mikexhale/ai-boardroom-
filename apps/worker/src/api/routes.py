"""FastAPI surface consumed by the Next.js dashboard."""
from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException

from src.config import settings
from src.jobs.daily_run import run as run_daily

app = FastAPI(title="AI Investment Hub Worker", version="0.0.1")


def _auth(authorization: str | None = Header(default=None)) -> None:
    expected = f"Bearer {settings.worker_bearer_token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="unauthorized")


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "mode": settings.trading_mode.value,
        "kill_switch": settings.kill_switch,
        "model_screen": settings.model_screen,
        "model_deep": settings.model_deep,
    }


@app.post("/run/daily", dependencies=[Depends(_auth)])
def run_daily_endpoint(top: int = 10, dry_run: bool = False) -> dict:
    return run_daily(top_n=top, dry_run=dry_run)


@app.post("/kill", dependencies=[Depends(_auth)])
def kill() -> dict:
    settings.kill_switch = True
    return {"kill_switch": True}


@app.post("/kill/release", dependencies=[Depends(_auth)])
def release() -> dict:
    settings.kill_switch = False
    return {"kill_switch": False}
