from __future__ import annotations

import asyncio
from typing import Any

from ..config import Settings
from ..database import RadarRepository
from ..domain import SourceItem
from .llm import LLMClient


def normalize_digest(item: SourceItem, digest: dict[str, Any]) -> dict[str, Any]:
    related_links = digest.get("related_links")
    if not isinstance(related_links, list):
        related_links = [{"label": "原帖", "url": item.url}]

    prerequisites = digest.get("prerequisites")
    if not isinstance(prerequisites, list):
        prerequisites = item.topics[:3] or ["AI 基础概念"]

    importance_score = digest.get("importance_score", max(1.0, min(10.0, item.relevance_score)))
    try:
        importance_score = float(importance_score)
    except (TypeError, ValueError):
        importance_score = max(1.0, min(10.0, item.relevance_score))

    return {
        "one_liner": str(digest.get("one_liner") or f"一条关于 {item.title} 的社区动态。"),
        "beginner_guide": str(digest.get("beginner_guide") or item.abstract[:280]),
        "prerequisites": prerequisites,
        "why_matters": str(digest.get("why_matters") or "可作为 AI 学习和工具实践的社区线索。"),
        "worth_reading": str(digest.get("worth_reading") or "建议先快速浏览原帖，再决定是否深入。"),
        "reading_order": str(digest.get("reading_order") or "先读标题和首段，再看原帖讨论。"),
        "related_links": related_links or [{"label": "原帖", "url": item.url}],
        "importance_score": max(1.0, min(10.0, importance_score)),
    }


def fallback_digest(item: SourceItem) -> dict[str, Any]:
    return {
        "one_liner": f"这是一条来自 linux.do 的社区线索: {item.title}",
        "beginner_guide": item.abstract[:180] or "原帖摘要较少，建议打开原帖查看上下文。",
        "prerequisites": item.topics[:3] or ["AI 基础概念"],
        "why_matters": "模型未能稳定生成导读，但该条目已通过主题筛选，仍可能包含可跟进的学习或工具信息。",
        "worth_reading": "建议快速浏览原帖标题、首段和高赞回复，再决定是否收藏。",
        "reading_order": "先读原帖摘要，再看讨论中出现的工具、模型或项目链接。",
        "related_links": [{"label": "原帖", "url": item.url}],
        "importance_score": max(1.0, min(10.0, item.relevance_score)),
    }


async def generate_pending_digests(
    settings: Settings,
    repository: RadarRepository,
    *,
    limit: int = 10,
    source: str | None = "linux.do",
    concurrency: int = 2,
) -> dict[str, Any]:
    llm = LLMClient(settings)
    if not llm.configured:
        return {
            "configured": False,
            "attempted_count": 0,
            "generated_count": 0,
            "failed_count": 0,
            "errors": ["LLM is not configured"],
        }

    pending = repository.list_pending_digest_source_items(limit=limit, source=source)
    semaphore = asyncio.Semaphore(max(1, concurrency))
    errors: list[str] = []

    async def generate(source_item_id: int, item: SourceItem) -> bool:
        async with semaphore:
            try:
                digest = await llm.build_digest_with_fallback(item)
                if not digest:
                    repository.upsert_digest_card(
                        source_item_id,
                        fallback_digest(item),
                        status="ready",
                    )
                    errors.append(f"{source_item_id}: used fallback digest")
                    return True
                repository.upsert_digest_card(
                    source_item_id,
                    normalize_digest(item, digest),
                    status="ready",
                )
                return True
            except Exception as exc:
                errors.append(f"{source_item_id}: {type(exc).__name__}: {str(exc)[:200]}")
                return False

    if not pending:
        return {
            "configured": True,
            "attempted_count": 0,
            "generated_count": 0,
            "failed_count": 0,
            "errors": [],
        }

    results = await asyncio.gather(*(generate(source_item_id, item) for source_item_id, item in pending))
    generated_count = sum(1 for result in results if result)
    return {
        "configured": True,
        "attempted_count": len(pending),
        "generated_count": generated_count,
        "failed_count": len(pending) - generated_count,
        "errors": errors[:10],
    }
