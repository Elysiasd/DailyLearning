from __future__ import annotations

import argparse
import asyncio
import json

from .config import get_settings
from .database import RadarRepository
from .services.digest import generate_pending_digests
from .services.lesson_generator import generate_lessons, sync_lessons_seed_from_repository
from .services.learning_mapper import classify_pending_source_items
from .services.learning_seed import load_learning_seed
from .services.radar import collect_all


async def _collect() -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    result = await collect_all(settings, repository)
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def _generate(limit: int, concurrency: int) -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    result = await generate_pending_digests(
        settings,
        repository,
        limit=limit,
        concurrency=concurrency,
        source="linux.do",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def _seed_resources() -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    result = repository.seed_learning_content(load_learning_seed())
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def _classify(limit: int, source: str | None) -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    repository.seed_learning_content(load_learning_seed())
    result = await classify_pending_source_items(
        settings,
        repository,
        limit=limit,
        source=source,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def _generate_lessons(
    limit: int,
    node_slug: str | None,
    write_seed: bool,
    concurrency: int,
    only_short: bool,
) -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    repository.seed_learning_content(load_learning_seed())
    result = await generate_lessons(
        settings,
        repository,
        limit=limit,
        node_slug=node_slug,
        write_seed=write_seed,
        concurrency=concurrency,
        only_short=only_short,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def _sync_lessons_seed() -> None:
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    count = sync_lessons_seed_from_repository(repository)
    print(json.dumps({"synced_lessons": count}, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="本地 AI 学习系统 CLI")
    parser.add_argument(
        "command",
        choices=[
            "collect",
            "generate-digests",
            "seed-resources",
            "classify-items",
            "generate-lessons",
            "sync-lessons-seed",
        ],
    )
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--source", default=None)
    parser.add_argument("--node-slug", default=None)
    parser.add_argument("--write-seed", action="store_true")
    parser.add_argument("--only-short", action="store_true")
    args = parser.parse_args()
    if args.command == "collect":
        asyncio.run(_collect())
    if args.command == "generate-digests":
        asyncio.run(_generate(args.limit, args.concurrency))
    if args.command == "seed-resources":
        asyncio.run(_seed_resources())
    if args.command == "classify-items":
        asyncio.run(_classify(args.limit, args.source))
    if args.command == "generate-lessons":
        asyncio.run(
            _generate_lessons(
                args.limit,
                args.node_slug,
                args.write_seed,
                args.concurrency,
                args.only_short,
            )
        )
    if args.command == "sync-lessons-seed":
        asyncio.run(_sync_lessons_seed())


if __name__ == "__main__":
    main()
