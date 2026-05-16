"""FastAPI surface consumed by the Next.js dashboard."""
from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from src.config import settings
from src.jobs.daily_run import run as run_daily

app = FastAPI(title="AI Investment Hub Worker", version="0.0.1")


class DailyRunRequest(BaseModel):
    tickers: list[str] | None = None
    top: int = 10
    dry_run: bool = False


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
        "anthropic_key_set": bool(settings.anthropic_api_key),
    }


@app.post("/run/daily", dependencies=[Depends(_auth)])
def run_daily_endpoint(req: DailyRunRequest) -> dict:
    return run_daily(tickers=req.tickers, top_n=req.top, dry_run=req.dry_run)


@app.post("/kill", dependencies=[Depends(_auth)])
def kill() -> dict:
    settings.kill_switch = True
    return {"kill_switch": True}


@app.post("/kill/release", dependencies=[Depends(_auth)])
def release() -> dict:
    settings.kill_switch = False
    return {"kill_switch": False}
