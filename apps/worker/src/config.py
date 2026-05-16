from enum import Enum

from pydantic_settings import BaseSettings, SettingsConfigDict


class TradingMode(str, Enum):
    DRY_RUN = "DRY_RUN"
    PAPER = "PAPER"
    LIVE_MANUAL = "LIVE_MANUAL"
    LIVE_AUTO = "LIVE_AUTO"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""

    alpaca_api_key_paper: str = ""
    alpaca_secret_paper: str = ""
    alpaca_api_key_live: str = ""
    alpaca_secret_live: str = ""

    supabase_url: str = ""
    supabase_service_key: str = ""

    slack_webhook_url: str = ""

    worker_bearer_token: str = "changeme"

    trading_mode: TradingMode = TradingMode.DRY_RUN
    kill_switch: bool = False
    portfolio_nav: float = 500_000.0

    max_position_pct: float = 0.05
    max_sector_pct: float = 0.25
    daily_loss_halt_pct: float = 0.02
    min_price: float = 5.0
    min_adv_usd: float = 5_000_000.0

    model_screen: str = "claude-haiku-4-5-20251001"
    model_deep: str = "claude-sonnet-4-6"
    model_review: str = "claude-opus-4-7"

    @property
    def is_live(self) -> bool:
        return self.trading_mode in (TradingMode.LIVE_MANUAL, TradingMode.LIVE_AUTO)


settings = Settings()
