from __future__ import annotations

import email.utils
import hashlib
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser

import httpx

from ...domain import CollectionResult, SourceItem


DC_CREATOR = "{http://purl.org/dc/elements/1.1/}creator"
DEFAULT_FEEDS = ["https://linux.do/latest.rss", "https://linux.do/top.rss"]
SOURCE_WEIGHT = 45.0

TOPIC_KEYWORDS: dict[str, list[str]] = {
    "大模型算法": [
        "llm",
        "大模型",
        "语言模型",
        "transformer",
        "gpt",
        "chatgpt",
        "openai",
        "claude",
        "opus",
        "gemini",
        "deepseek",
        "qwen",
        "通义",
        "kimi",
        "豆包",
        "模型",
    ],
    "Agent": [
        "agent",
        "智能体",
        "coding agent",
        "codex",
        "claude code",
        "mcp",
        "browser-use",
        "cline",
    ],
    "RAG": ["rag", "检索增强", "向量数据库", "embedding", "rerank", "召回"],
    "推理优化": [
        "inference",
        "推理",
        "量化",
        "vllm",
        "llama.cpp",
        "ollama",
        "部署",
        "加速",
        "token",
    ],
    "微调": ["fine-tune", "finetune", "微调", "lora", "qlora", "训练"],
    "评测": ["eval", "benchmark", "评测", "测评", "榜单", "排行"],
    "多模态": ["multimodal", "多模态", "图片", "图像", "语音", "视频", "image2api"],
    "开发工具": [
        "api",
        "sdk",
        "github",
        "开源",
        "自托管",
        "docker",
        "fastapi",
        "cursor",
        "vscode",
        "ide",
        "插件",
        "报错",
        "调优",
    ],
    "资源": ["教程", "课程", "资源", "免费", "羊毛", "账号", "key", "仓库", "项目"],
}

CATEGORY_WEIGHTS = {
    "前沿快讯": 1.7,
    "资源荟萃": 1.3,
    "开发调优": 1.1,
    "读书成诗": 0.4,
    "福利羊毛": 0.2,
}

FOCUS_CATEGORIES = {"前沿快讯", "资源荟萃", "开发调优"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"br", "p", "li"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def clean_html(value: str | None) -> str:
    if not value:
        return ""
    parser = _TextExtractor()
    parser.feed(value)
    text = html.unescape(" ".join(parser.parts))
    return re.sub(r"\s+", " ", text).strip()


def parse_rss_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def _text(element: ET.Element, child_name: str) -> str:
    child = element.find(child_name)
    return (child.text or "").strip() if child is not None else ""


def topic_score(title: str, abstract: str, category: str | None) -> tuple[list[str], float]:
    haystack = f"{title}\n{abstract}\n{category or ''}".lower()
    topics: list[str] = []
    score = CATEGORY_WEIGHTS.get(category or "", 0.0)
    for topic, keywords in TOPIC_KEYWORDS.items():
        hits = sum(1 for keyword in keywords if keyword.lower() in haystack)
        if hits:
            topics.append(topic)
            score += min(2.8, 0.9 + hits * 0.9)

    if "ai" in haystack or "aigc" in haystack:
        score += 1.0
    if category in FOCUS_CATEGORIES and not topics:
        topics.append("社区情报")
    return topics, round(score, 2)


def should_keep(category: str | None, relevance_score: float) -> bool:
    if category == "前沿快讯":
        return relevance_score >= 1.8
    if category in FOCUS_CATEGORIES:
        return relevance_score >= 2.3
    return relevance_score >= 2.8


def topic_id_from_link(link: str) -> str:
    match = re.search(r"/t/(?:topic/)?(\d+)", link)
    if match:
        return match.group(1)
    return hashlib.sha1(link.encode("utf-8")).hexdigest()[:16]


def feed_kind(feed_url: str) -> str:
    if "top.rss" in feed_url:
        return "top"
    if "latest.rss" in feed_url:
        return "latest"
    return "rss"


def looks_like_cloudflare_challenge(content: str) -> bool:
    lowered = content[:4000].lower()
    return "just a moment" in lowered and ("cf_chl" in lowered or "cloudflare" in lowered)


def parse_feed(feed_url: str, content: str, fetched_at: str | None = None) -> tuple[list[SourceItem], int]:
    if looks_like_cloudflare_challenge(content):
        raise ValueError("Cloudflare challenge page returned instead of RSS")

    root = ET.fromstring(content)
    fetched_at = fetched_at or datetime.now(timezone.utc).isoformat()
    items: list[SourceItem] = []
    skipped = 0

    for entry in root.findall("./channel/item"):
        title = _text(entry, "title")
        link = _text(entry, "link")
        category = _text(entry, "category") or None
        description = clean_html(_text(entry, "description"))
        creator = entry.find(DC_CREATOR)
        author = clean_html(creator.text if creator is not None else "")
        topics, relevance = topic_score(title, description, category)
        if not title or not link or not should_keep(category, relevance):
            skipped += 1
            continue

        source_weight = SOURCE_WEIGHT + (3.0 if feed_kind(feed_url) == "top" else 0.0)
        item = SourceItem(
            external_id=f"linux_do:{topic_id_from_link(link)}",
            source="linux.do",
            source_kind="community",
            title=title,
            authors=[author] if author else [],
            abstract=description,
            url=link,
            published_at=parse_rss_date(_text(entry, "pubDate")),
            fetched_at=fetched_at,
            topics=topics,
            raw_category=category,
            relevance_score=relevance,
            source_weight=source_weight,
            metadata={
                "feed_url": feed_url,
                "feed_kind": feed_kind(feed_url),
                "access": "public_rss",
            },
        )
        items.append(item)
    return items, skipped


def merge_duplicates(items: list[SourceItem]) -> list[SourceItem]:
    merged: dict[str, SourceItem] = {}
    for item in items:
        existing = merged.get(item.external_id)
        if existing is None:
            item.metadata["feed_urls"] = [item.metadata["feed_url"]]
            merged[item.external_id] = item
            continue

        existing.relevance_score = max(existing.relevance_score, item.relevance_score)
        existing.source_weight = max(existing.source_weight, item.source_weight)
        existing.topics = sorted(set(existing.topics).union(item.topics))
        feed_urls = set(existing.metadata.get("feed_urls", []))
        feed_urls.add(item.metadata["feed_url"])
        existing.metadata["feed_urls"] = sorted(feed_urls)
        existing.metadata["feed_kind"] = "top+latest"
    return list(merged.values())


class LinuxDoSource:
    def __init__(
        self,
        feed_urls: list[str] | None = None,
        user_agent: str = "DaliyLearningRadar/1.0",
        timeout_seconds: float = 20.0,
    ) -> None:
        self.feed_urls = feed_urls or DEFAULT_FEEDS
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds

    async def collect(self) -> CollectionResult:
        fetched_count = 0
        skipped_count = 0
        errors: list[str] = []
        all_items: list[SourceItem] = []
        headers = {"User-Agent": self.user_agent, "Accept": "application/rss+xml, text/xml;q=0.9"}

        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
            for feed_url in self.feed_urls:
                try:
                    response = await client.get(feed_url)
                    response.raise_for_status()
                    parsed_items, skipped = parse_feed(feed_url, response.text)
                    fetched_count += len(parsed_items) + skipped
                    skipped_count += skipped
                    all_items.extend(parsed_items)
                except Exception as exc:
                    errors.append(f"{feed_url}: {exc}")

        items = merge_duplicates(all_items)
        return CollectionResult(
            source="linux.do",
            feed_count=len(self.feed_urls),
            fetched_count=fetched_count,
            kept_count=len(items),
            skipped_count=skipped_count,
            items=items,
            errors=errors,
        )
