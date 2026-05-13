from __future__ import annotations

import asyncio
import hashlib
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any

import httpx

from ...domain import CollectionResult, SourceItem
from .frontier import parse_github_items


ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
PLAYBOOK_WEIGHT = 58.0
MAX_FEED_ITEMS = 12
MAX_GITHUB_ITEMS_PER_QUERY = 8
MAX_HN_ITEMS_PER_ENDPOINT = 20

PLAYBOOK_KEYWORDS: dict[str, list[str]] = {
    "AI玩法": [
        "agent",
        "workflow",
        "playbook",
        "tool use",
        "computer use",
        "coding agent",
        "claude code",
        "codex",
        "cursor",
        "cline",
        "mcp",
        "automation",
        "工作流",
        "玩法",
        "实践",
    ],
    "Token效率": [
        "token",
        "cost",
        "pricing",
        "batch",
        "flex",
        "cache",
        "caching",
        "prompt caching",
        "context caching",
        "token-efficient",
        "latency",
        "成本",
        "省 token",
        "缓存",
    ],
    "上下文工程": [
        "context engineering",
        "context window",
        "context management",
        "context pruning",
        "context compression",
        "prompt",
        "system prompt",
        "上下文",
        "提示词",
    ],
    "Tool Use": [
        "tool calling",
        "function calling",
        "structured outputs",
        "json schema",
        "tools",
        "函数调用",
        "工具调用",
    ],
    "Agent工作流": [
        "agent",
        "multi-agent",
        "planner",
        "react",
        "handoff",
        "memory",
        "智能体",
        "任务规划",
    ],
    "MCP": ["mcp", "model context protocol"],
    "RAG实践": ["rag", "retrieval", "embedding", "rerank", "vector search"],
    "开发技巧": ["api", "sdk", "github", "openai", "anthropic", "gemini", "debug", "deploy", "开发", "调试"],
}

OFFICIAL_PAGES = [
    {
        "slug": "openai-changelog",
        "source": "OpenAI",
        "title": "OpenAI API Changelog",
        "url": "https://platform.openai.com/docs/changelog",
        "raw_category": "官方更新",
        "summary": "OpenAI API 最新能力、模型、工具调用和平台更新入口。",
    },
    {
        "slug": "openai-cost-optimization",
        "source": "OpenAI",
        "title": "OpenAI Cost Optimization",
        "url": "https://platform.openai.com/docs/guides/cost-optimization",
        "raw_category": "效率技巧",
        "summary": "OpenAI 官方成本优化指南，覆盖模型选择、token 预算、Batch 和缓存等策略。",
    },
    {
        "slug": "openai-prompt-caching",
        "source": "OpenAI",
        "title": "OpenAI Prompt Caching",
        "url": "https://platform.openai.com/docs/guides/prompt-caching",
        "raw_category": "效率技巧",
        "summary": "OpenAI Prompt Caching 指南，适合学习如何复用长上下文降低延迟和成本。",
    },
    {
        "slug": "anthropic-release-notes",
        "source": "Anthropic",
        "title": "Anthropic API Release Notes",
        "url": "https://docs.anthropic.com/en/release-notes/api",
        "raw_category": "官方更新",
        "summary": "Anthropic API 发布说明，追踪 Claude、工具调用和缓存相关更新。",
    },
    {
        "slug": "anthropic-prompt-caching",
        "source": "Anthropic",
        "title": "Anthropic Prompt Caching",
        "url": "https://platform.claude.com/docs/en/build-with-claude/prompt-caching",
        "raw_category": "效率技巧",
        "summary": "Anthropic Prompt Caching 指南，适合学习多轮任务和长上下文的缓存设计。",
    },
    {
        "slug": "gemini-release-notes",
        "source": "Google AI",
        "title": "Gemini API Release Notes",
        "url": "https://ai.google.dev/gemini-api/docs/changelog",
        "raw_category": "官方更新",
        "summary": "Gemini API 发布说明，追踪模型、上下文窗口、工具和平台更新。",
    },
    {
        "slug": "gemini-context-caching",
        "source": "Google AI",
        "title": "Gemini Context Caching",
        "url": "https://ai.google.dev/gemini-api/docs/caching",
        "raw_category": "效率技巧",
        "summary": "Gemini Context Caching 指南，适合学习长上下文复用和成本优化。",
    },
    {
        "slug": "hf-trending-papers",
        "source": "Hugging Face",
        "title": "Hugging Face Trending Papers",
        "url": "https://huggingface.co/papers/trending",
        "raw_category": "前沿玩法",
        "summary": "Hugging Face Trending Papers，追踪社区正在讨论的模型、Agent 和工程实践论文。",
    },
]

FEED_URLS = [
    "https://huggingface.co/blog/feed.xml",
    "https://huggingface.co/blog/rss.xml",
]

GITHUB_QUERIES = [
    "prompt caching OR context engineering llm stars:>30",
    "mcp agent workflow stars:>30",
    "coding agent workflow llm stars:>30",
]


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"br", "p", "li", "h1", "h2", "h3"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def _html_text(value: str | None) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    return _clean(" ".join(parser.parts))


def _stable_id(prefix: str, value: str) -> str:
    return f"{prefix}:{hashlib.sha1(value.encode('utf-8')).hexdigest()[:16]}"


def classify_playbook(title: str, abstract: str, raw_category: str | None = None) -> tuple[list[str], float]:
    haystack = f"{title}\n{abstract}\n{raw_category or ''}".lower()
    topics: list[str] = []
    score = 0.0
    for topic, keywords in PLAYBOOK_KEYWORDS.items():
        hits = sum(1 for keyword in keywords if keyword.lower() in haystack)
        if hits:
            topics.append(topic)
            score += min(4.0, 1.1 + hits * 0.8)
    if raw_category in {"官方更新", "效率技巧"}:
        score += 1.6
    if "release note" in haystack or "changelog" in haystack:
        score += 0.8
    return topics, round(score, 2)


def should_keep_playbook(title: str, abstract: str, raw_category: str | None = None) -> bool:
    topics, score = classify_playbook(title, abstract, raw_category)
    if raw_category in {"官方更新", "效率技巧", "前沿玩法"} and topics:
        return True
    return score >= 3.0 and bool(topics)


def build_official_item(page: dict[str, str], content: str | None = None, fetched_at: str | None = None) -> SourceItem | None:
    fetched_at = fetched_at or _now()
    title = page["title"]
    page_text = _html_text(content or "")
    abstract = _clean(page_text[:520]) or page["summary"]
    topics, relevance = classify_playbook(title, f"{page['summary']} {abstract}", page["raw_category"])
    if not topics:
        return None
    return SourceItem(
        external_id=f"playbook:official:{page['slug']}",
        source=page["source"],
        source_kind="playbook",
        title=title,
        authors=[page["source"]],
        abstract=abstract,
        url=page["url"],
        published_at=None,
        fetched_at=fetched_at,
        topics=topics,
        raw_category=page["raw_category"],
        relevance_score=max(relevance, 5.0),
        source_weight=PLAYBOOK_WEIGHT + 8,
        metadata={"access": "public_web", "provider": page["source"].lower(), "playbook_channel": "official"},
    )


def parse_playbook_feed(feed_url: str, content: str, fetched_at: str | None = None) -> list[SourceItem]:
    fetched_at = fetched_at or _now()
    root = ET.fromstring(content)
    items: list[SourceItem] = []

    rss_entries = root.findall("./channel/item")
    atom_entries = root.findall("atom:entry", ATOM_NS)
    for entry in rss_entries:
        title = _clean(entry.findtext("title", default=""))
        link = _clean(entry.findtext("link", default=""))
        description = _html_text(entry.findtext("description", default=""))
        published = _clean(entry.findtext("pubDate", default="")) or None
        if not title or not link or not should_keep_playbook(title, description, "玩法指南"):
            continue
        topics, relevance = classify_playbook(title, description, "玩法指南")
        items.append(
            SourceItem(
                external_id=_stable_id("playbook:hf-blog", link),
                source="Hugging Face Blog",
                source_kind="playbook",
                title=title,
                authors=["Hugging Face"],
                abstract=description,
                url=link,
                published_at=published,
                fetched_at=fetched_at,
                topics=topics,
                raw_category="玩法指南",
                relevance_score=relevance,
                source_weight=PLAYBOOK_WEIGHT,
                metadata={"access": "public_rss", "feed_url": feed_url, "playbook_channel": "blog"},
            )
        )

    for entry in atom_entries:
        title = _clean(entry.findtext("atom:title", default="", namespaces=ATOM_NS))
        link_node = entry.find("atom:link", ATOM_NS)
        link = _clean(link_node.attrib.get("href", "")) if link_node is not None else ""
        summary = _html_text(entry.findtext("atom:summary", default="", namespaces=ATOM_NS))
        published = _clean(entry.findtext("atom:published", default="", namespaces=ATOM_NS)) or None
        if not title or not link or not should_keep_playbook(title, summary, "玩法指南"):
            continue
        topics, relevance = classify_playbook(title, summary, "玩法指南")
        items.append(
            SourceItem(
                external_id=_stable_id("playbook:hf-blog", link),
                source="Hugging Face Blog",
                source_kind="playbook",
                title=title,
                authors=["Hugging Face"],
                abstract=summary,
                url=link,
                published_at=published,
                fetched_at=fetched_at,
                topics=topics,
                raw_category="玩法指南",
                relevance_score=relevance,
                source_weight=PLAYBOOK_WEIGHT,
                metadata={"access": "public_rss", "feed_url": feed_url, "playbook_channel": "blog"},
            )
        )
    return items


def parse_hn_story(payload: dict[str, Any], fetched_at: str | None = None) -> SourceItem | None:
    fetched_at = fetched_at or _now()
    story_id = payload.get("id")
    title = _clean(str(payload.get("title") or ""))
    url = _clean(str(payload.get("url") or f"https://news.ycombinator.com/item?id={story_id}"))
    text = _html_text(str(payload.get("text") or ""))
    abstract = text or f"Hacker News discussion: {title}"
    if not story_id or not title or not should_keep_playbook(title, abstract, "开发社区"):
        return None
    topics, relevance = classify_playbook(title, abstract, "开发社区")
    score = int(payload.get("score") or 0)
    relevance = round(relevance + min(2.0, score / 250), 2)
    return SourceItem(
        external_id=f"playbook:hn:{story_id}",
        source="Hacker News",
        source_kind="playbook",
        title=title,
        authors=[str(payload.get("by") or "")] if payload.get("by") else [],
        abstract=abstract,
        url=url,
        published_at=datetime.fromtimestamp(int(payload.get("time") or 0), timezone.utc).isoformat()
        if payload.get("time")
        else None,
        fetched_at=fetched_at,
        topics=topics,
        raw_category="开发社区",
        relevance_score=relevance,
        source_weight=PLAYBOOK_WEIGHT - 8,
        metadata={
            "access": "public_api",
            "provider": "hacker_news",
            "discussion_url": f"https://news.ycombinator.com/item?id={story_id}",
            "score": score,
            "playbook_channel": "community",
        },
    )


def parse_github_playbook_items(payload: dict[str, Any], fetched_at: str | None = None) -> list[SourceItem]:
    items: list[SourceItem] = []
    for item in parse_github_items(payload, fetched_at=fetched_at):
        topics, relevance = classify_playbook(item.title, item.abstract, "GitHub 工具玩法")
        if not topics or relevance < 3:
            continue
        item.external_id = item.external_id.replace("github:", "playbook:github:", 1)
        item.source_kind = "playbook"
        item.raw_category = "GitHub 工具玩法"
        item.topics = sorted(set(item.topics).union(topics))
        item.relevance_score = round(max(item.relevance_score, relevance), 2)
        item.source_weight = PLAYBOOK_WEIGHT - 2
        item.metadata = {**item.metadata, "playbook_channel": "github"}
        items.append(item)
    return items


def merge_duplicates(items: list[SourceItem]) -> list[SourceItem]:
    merged: dict[str, SourceItem] = {}
    for item in items:
        existing = merged.get(item.external_id)
        if existing is None:
            merged[item.external_id] = item
            continue
        existing.topics = sorted(set(existing.topics).union(item.topics))
        existing.relevance_score = max(existing.relevance_score, item.relevance_score)
        existing.source_weight = max(existing.source_weight, item.source_weight)
        if len(item.abstract) > len(existing.abstract):
            existing.abstract = item.abstract
    return list(merged.values())


class PlaybookSource:
    def __init__(self, user_agent: str = "DaliyLearningRadar/1.0", timeout_seconds: float = 8.0) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds

    async def _fetch_official_item(
        self,
        client: httpx.AsyncClient,
        page: dict[str, str],
    ) -> tuple[SourceItem | None, str | None, bool]:
        try:
            response = await client.get(page["url"])
            response.raise_for_status()
            return build_official_item(page, response.text), None, False
        except Exception as exc:
            return build_official_item(page), f"{page['title']}: {exc}", True

    async def _fetch_hn_items(
        self,
        client: httpx.AsyncClient,
        endpoint: str,
        max_items: int = MAX_HN_ITEMS_PER_ENDPOINT,
    ) -> tuple[list[SourceItem], list[str]]:
        errors: list[str] = []
        items: list[SourceItem] = []
        try:
            response = await client.get(f"https://hacker-news.firebaseio.com/v0/{endpoint}.json")
            response.raise_for_status()
            ids = response.json()
            story_ids = ids[:max_items] if isinstance(ids, list) else []
            responses = await asyncio.gather(
                *[client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json") for story_id in story_ids],
                return_exceptions=True,
            )
            for story_response in responses:
                if isinstance(story_response, Exception):
                    errors.append(f"Hacker News item: {story_response}")
                    continue
                try:
                    story_response.raise_for_status()
                    payload = story_response.json()
                    if isinstance(payload, dict):
                        item = parse_hn_story(payload)
                        if item:
                            items.append(item)
                except Exception as exc:
                    errors.append(f"Hacker News item: {exc}")
        except Exception as exc:
            errors.append(f"Hacker News {endpoint}: {exc}")
        return items, errors

    async def collect(self) -> CollectionResult:
        fetched_count = 0
        skipped_count = 0
        errors: list[str] = []
        all_items: list[SourceItem] = []
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json, application/rss+xml;q=0.9, application/xml;q=0.8, text/html;q=0.7",
        }

        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers, follow_redirects=True) as client:
            official_results = await asyncio.gather(
                *[self._fetch_official_item(client, page) for page in OFFICIAL_PAGES],
                return_exceptions=True,
            )
            for result in official_results:
                fetched_count += 1
                if isinstance(result, Exception):
                    errors.append(f"Official playbook page: {result}")
                    skipped_count += 1
                    continue
                item, error, _used_fallback = result
                if error:
                    errors.append(error)
                if item:
                    all_items.append(item)
                else:
                    skipped_count += 1

            for feed_url in FEED_URLS:
                try:
                    response = await client.get(feed_url)
                    response.raise_for_status()
                    parsed = parse_playbook_feed(feed_url, response.text)[:MAX_FEED_ITEMS]
                    fetched_count += len(parsed)
                    all_items.extend(parsed)
                    if parsed:
                        break
                except Exception as exc:
                    errors.append(f"{feed_url}: {exc}")

            for query in GITHUB_QUERIES:
                try:
                    response = await client.get(
                        "https://api.github.com/search/repositories",
                        params={
                            "q": query,
                            "sort": "updated",
                            "order": "desc",
                            "per_page": str(MAX_GITHUB_ITEMS_PER_QUERY),
                        },
                    )
                    response.raise_for_status()
                    parsed = parse_github_playbook_items(response.json())
                    fetched_count += len(parsed)
                    all_items.extend(parsed)
                except Exception as exc:
                    errors.append(f"GitHub playbook {query}: {exc}")

            for endpoint in ("newstories", "topstories"):
                hn_items, hn_errors = await self._fetch_hn_items(client, endpoint)
                fetched_count += len(hn_items)
                all_items.extend(hn_items)
                errors.extend(hn_errors)

        items = merge_duplicates(all_items)
        return CollectionResult(
            source="playbook",
            feed_count=len(OFFICIAL_PAGES) + len(FEED_URLS) + len(GITHUB_QUERIES) + 2,
            fetched_count=fetched_count,
            kept_count=len(items),
            skipped_count=skipped_count,
            items=items,
            errors=errors,
        )
