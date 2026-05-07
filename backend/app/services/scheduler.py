from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..config import Settings
from ..database import RadarRepository
from .radar import collect_all


def seconds_until_next_run(daily_time: str, timezone_name: str) -> float:
    hour_text, minute_text = daily_time.split(":", 1)
    zone = ZoneInfo(timezone_name)
    now = datetime.now(zone)
    target = now.replace(hour=int(hour_text), minute=int(minute_text), second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return max(1.0, (target - now).total_seconds())


async def daily_scheduler(settings: Settings, repository: RadarRepository) -> None:
    while True:
        await asyncio.sleep(seconds_until_next_run(settings.daily_time, settings.timezone))
        try:
            await collect_all(settings, repository)
        except Exception:
            # The API endpoints still expose manual collection; the scheduler must not kill the app.
            continue
