from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

import httpx

from ...domain import CollectionResult, SourceItem
from .linux_do import topic_score


ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _topics(title: str, abstract: str, category: str) -> tuple[list[str], float]:
    topics, score = topic_score(title, abstract, category)
    if category and category not in topics:
        topics.append(category)
    return topics, max(score, 5.0 if topics else 2.0)


def parse_arxiv_feed(content: str, fetched_at: str | None = None) -> list[SourceItem]:
    root = ET.fromstring(content)
    fetched_at = fetched_at or _now()
    items: list[SourceItem] = []
    for entry in root.findall("atom:entry", ARXIV_NS):
        title = _clean(entry.findtext("atom:title", default="", namespaces=ARXIV_NS))
        summary = _clean(entry.findtext("atom:summary", default="", namespaces=ARXIV_NS))
        url = _clean(entry.findtext("atom:id", default="", namespaces=ARXIV_NS))
        published = _clean(entry.findtext("atom:published", default="", namespaces=ARXIV_NS))
        authors = [
            _clean(author.findtext("atom:name", default="", namespaces=ARXIV_NS))
            for author in entry.findall("atom:author", ARXIV_NS)
        ]
        authors = [author for author in authors if author]
        if not title or not url:
            continue
        arxiv_id = url.rstrip("/").split("/")[-1]
        topics, relevance = _topics(title, summary, "论文")
        items.append(
            SourceItem(
                external_id=f"arxiv:{arxiv_id}",
                source="arXiv",
                source_kind="paper",
                title=title,
                authors=authors,
                abstract=summary,
                url=url,
                published_at=published or None,
                fetched_at=fetched_at,
                topics=topics,
                raw_category="paper",
                relevance_score=relevance,
                source_weight=72.0,
                metadata={"access": "public_api", "provider": "arxiv"},
            )
        )
    return items


def parse_github_items(payload: dict[str, Any], fetched_at: str | None = None) -> list[SourceItem]:
    fetched_at = fetched_at or _now()
    items: list[SourceItem] = []
    for repo in payload.get("items") or []:
        title = str(repo.get("full_name") or repo.get("name") or "").strip()
        url = str(repo.get("html_url") or "").strip()
        if not title or not url:
            continue
        description = _clean(repo.get("description") or "")
        topics_raw = repo.get("topics") if isinstance(repo.get("topics"), list) else []
        topics, relevance = _topics(title, f"{description} {' '.join(topics_raw)}", "代码")
        stars = int(repo.get("stargazers_count") or 0)
        relevance = round(relevance + min(4.0, stars / 2500), 2)
        items.append(
            SourceItem(
                external_id=f"github:{repo.get('id')}",
                source="GitHub",
                source_kind="code",
                title=title,
                authors=[str((repo.get("owner") or {}).get("login") or "")],
                abstract=description,
                url=url,
                published_at=repo.get("pushed_at") or repo.get("updated_at"),
                fetched_at=fetched_at,
                topics=topics,
                raw_category="repository",
                relevance_score=relevance,
                source_weight=64.0,
                metadata={
                    "access": "public_api",
                    "provider": "github",
                    "stars": stars,
                    "language": repo.get("language"),
                },
            )
        )
    return items


def parse_huggingface_models(payload: list[dict[str, Any]], fetched_at: str | None = None) -> list[SourceItem]:
    fetched_at = fetched_at or _now()
    items: list[SourceItem] = []
    for model in payload:
        model_id = str(model.get("modelId") or model.get("id") or "").strip()
        if not model_id:
            continue
        tags = model.get("tags") if isinstance(model.get("tags"), list) else []
        pipeline = str(model.get("pipeline_tag") or "").strip()
        summary = _clean(f"{pipeline} {' '.join(str(tag) for tag in tags[:12])}")
        topics, relevance = _topics(model_id, summary, "模型")
        likes = int(model.get("likes") or 0)
        downloads = int(model.get("downloads") or 0)
        relevance = round(relevance + min(3.0, likes / 500) + min(2.0, downloads / 100000), 2)
        items.append(
            SourceItem(
                external_id=f"huggingface:model:{model_id}",
                source="Hugging Face",
                source_kind="model",
                title=model_id,
                authors=[model_id.split("/")[0]] if "/" in model_id else [],
                abstract=summary or "Hugging Face Hub model update.",
                url=f"https://huggingface.co/{model_id}",
                published_at=model.get("lastModified") or None,
                fetched_at=fetched_at,
                topics=topics,
                raw_category="model",
                relevance_score=relevance,
                source_weight=62.0,
                metadata={
                    "access": "public_api",
                    "provider": "huggingface",
                    "likes": likes,
                    "downloads": downloads,
                    "pipeline_tag": pipeline,
                },
            )
        )
    return items


class FrontierSource:
    def __init__(self, user_agent: str = "DaliyLearningRadar/1.0", timeout_seconds: float = 20.0) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds

    async def collect(self) -> CollectionResult:
        fetched_count = 0
        errors: list[str] = []
        items: list[SourceItem] = []
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json, application/atom+xml;q=0.9, text/xml;q=0.8",
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers, follow_redirects=True) as client:
            try:
                response = await client.get(
                    "https://export.arxiv.org/api/query",
                    params={
                        "search_query": 'all:"large language model" OR all:"agent" OR all:"retrieval augmented generation"',
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                        "max_results": "20",
                    },
                )
                response.raise_for_status()
                parsed = parse_arxiv_feed(response.text)
                fetched_count += len(parsed)
                items.extend(parsed)
            except Exception as exc:
                errors.append(f"arXiv: {exc}")

            try:
                response = await client.get(
                    "https://api.github.com/search/repositories",
                    params={
                        "q": "llm agent rag stars:>50",
                        "sort": "updated",
                        "order": "desc",
                        "per_page": "20",
                    },
                )
                response.raise_for_status()
                parsed = parse_github_items(response.json())
                fetched_count += len(parsed)
                items.extend(parsed)
            except Exception as exc:
                errors.append(f"GitHub: {exc}")

            try:
                response = await client.get(
                    "https://huggingface.co/api/models",
                    params={"sort": "downloads", "direction": "-1", "limit": "20"},
                )
                response.raise_for_status()
                payload = response.json()
                parsed = parse_huggingface_models(payload if isinstance(payload, list) else [])
                fetched_count += len(parsed)
                items.extend(parsed)
            except Exception as exc:
                errors.append(f"Hugging Face: {exc}")

        return CollectionResult(
            source="frontier",
            feed_count=3,
            fetched_count=fetched_count,
            kept_count=len(items),
            skipped_count=0,
            items=items,
            errors=errors,
        )
