from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_local_env(env_path: Path | None = None) -> None:
    path = env_path or PROJECT_ROOT / ".env"
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _csv_env(name: str, default: str) -> list[str]:
    value = os.getenv(name, default)
    return [part.strip() for part in value.split(",") if part.strip()]


@dataclass(frozen=True)
class Settings:
    database_path: Path
    timezone: str
    daily_time: str
    collect_on_startup: bool
    linux_do_feed_urls: list[str]
    linux_do_user_agent: str
    llm_base_url: str | None
    llm_api_key: str | None
    llm_model: str | None
    cors_origins: list[str]

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_api_key and self.llm_model)


def get_settings() -> Settings:
    load_local_env()
    return Settings(
        database_path=Path(os.getenv("RADAR_DB_PATH", "data/radar.sqlite")).resolve(),
        timezone=os.getenv("RADAR_TIMEZONE", "Asia/Shanghai"),
        daily_time=os.getenv("RADAR_DAILY_TIME", "09:00"),
        collect_on_startup=_bool_env("RADAR_COLLECT_ON_STARTUP", False),
        linux_do_feed_urls=_csv_env(
            "LINUX_DO_FEEDS",
            "https://linux.do/latest.rss,https://linux.do/top.rss",
        ),
        linux_do_user_agent=os.getenv(
            "LINUX_DO_USER_AGENT",
            "DaliyLearningRadar/1.0 (+local personal research radar)",
        ),
        llm_base_url=os.getenv("LLM_BASE_URL") or None,
        llm_api_key=os.getenv("LLM_API_KEY") or None,
        llm_model=os.getenv("LLM_MODEL") or None,
        cors_origins=_csv_env(
            "RADAR_CORS_ORIGINS",
            "http://127.0.0.1:5173,http://localhost:5173",
        ),
    )
