from __future__ import annotations

from typing import Any

from ..config import Settings
from ..database import RadarRepository
from .learning_mapper import classify_pending_source_items
from .sources.frontier import FrontierSource
from .sources.linux_do import LinuxDoSource
from .sources.playbook import PlaybookSource


async def collect_linux_do(settings: Settings, repository: RadarRepository) -> dict[str, Any]:
    source = LinuxDoSource(
        feed_urls=settings.linux_do_feed_urls,
        user_agent=settings.linux_do_user_agent,
    )
    result = await source.collect()
    saved_ids = repository.upsert_source_items(result.items)
    classification = await classify_pending_source_items(
        settings,
        repository,
        limit=1000,
        source="linux.do",
    )
    return {
        "source": result.source,
        "feed_count": result.feed_count,
        "fetched_count": result.fetched_count,
        "kept_count": result.kept_count,
        "skipped_count": result.skipped_count,
        "saved_count": len(saved_ids),
        "classified_count": classification["classified_count"],
        "errors": result.errors,
    }


async def collect_frontier(settings: Settings, repository: RadarRepository) -> dict[str, Any]:
    source = FrontierSource(user_agent=settings.linux_do_user_agent)
    result = await source.collect()
    saved_ids = repository.upsert_source_items(result.items)
    classification = await classify_pending_source_items(
        settings,
        repository,
        limit=1000,
        source=None,
    )
    return {
        "source": result.source,
        "feed_count": result.feed_count,
        "fetched_count": result.fetched_count,
        "kept_count": result.kept_count,
        "skipped_count": result.skipped_count,
        "saved_count": len(saved_ids),
        "classified_count": classification["classified_count"],
        "errors": result.errors,
    }


async def collect_playbook(settings: Settings, repository: RadarRepository) -> dict[str, Any]:
    source = PlaybookSource(user_agent=settings.linux_do_user_agent)
    result = await source.collect()
    saved_ids = repository.upsert_source_items(result.items)
    classification = await classify_pending_source_items(
        settings,
        repository,
        limit=250,
        source=None,
        source_kind="playbook",
        use_llm=False,
    )
    return {
        "source": result.source,
        "feed_count": result.feed_count,
        "fetched_count": result.fetched_count,
        "kept_count": result.kept_count,
        "skipped_count": result.skipped_count,
        "saved_count": len(saved_ids),
        "classified_count": classification["classified_count"],
        "errors": result.errors,
    }


async def collect_all(settings: Settings, repository: RadarRepository) -> dict[str, Any]:
    linux_do = await collect_linux_do(settings, repository)
    frontier = await collect_frontier(settings, repository)
    playbook = await collect_playbook(settings, repository)
    return {
        "sources": [linux_do, frontier, playbook],
        "saved_count": linux_do["saved_count"] + frontier["saved_count"] + playbook["saved_count"],
        "classified_count": (
            linux_do.get("classified_count", 0)
            + frontier.get("classified_count", 0)
            + playbook.get("classified_count", 0)
        ),
        "errors": linux_do["errors"] + frontier["errors"] + playbook["errors"],
    }
