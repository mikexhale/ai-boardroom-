from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Action = Literal["BUY", "HOLD", "SELL", "TRIM"]


class CouncilVote(BaseModel):
    role: str
    decision: str
    rationale: str


class Recommendation(BaseModel):
    ticker: str
    action: Action
    conviction: float = Field(ge=0.0, le=1.0)
    size_pct_nav: float = Field(ge=0.0, le=0.5)
    entry: float
    stop_loss: float
    target: float
    horizon_days: int = Field(gt=0, le=365)
    rationale: str
    risk_flags: list[str] = []
    council_votes: list[CouncilVote] = []
