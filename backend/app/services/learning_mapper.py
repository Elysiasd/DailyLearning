from __future__ import annotations

from typing import Any

from ..config import Settings
from ..database import RadarRepository
from ..domain import LearningActionCard, SourceItem
from .llm import LLMClient


NODE_KEYWORDS: dict[str, list[str]] = {
    "transformer-attention": ["transformer", "attention", "架构", "上下文窗口", "context window"],
    "tokenization-context": ["token", "上下文", "prompt", "提示词", "context", "压缩"],
    "instruction-tuning": ["sft", "rlhf", "dpo", "指令微调", "对齐", "alignment"],
    "deep-learning-basics": ["训练", "反向传播", "优化器", "loss", "神经网络", "深度学习"],
    "classic-algorithms": ["算法", "数据结构", "leetcode", "动态规划", "图", "搜索"],
    "embeddings-vector-search": ["embedding", "向量", "检索", "召回", "rerank", "vector"],
    "rag-evaluation": ["rag", "评测", "eval", "幻觉", "答案质量", "benchmark"],
    "lora-finetuning": ["lora", "qlora", "微调", "fine-tune", "finetune"],
    "tool-calling": ["tool calling", "function calling", "工具调用", "api", "sdk"],
    "react-planning": ["react", "规划", "plan", "agent", "智能体", "multi-agent", "多智能体"],
    "mcp-protocol": ["mcp", "model context protocol", "server", "资源", "工具"],
    "coding-agent-workflow": ["codex", "claude code", "cursor", "coding agent", "cline", "代码助手"],
    "prompt-context-engineering": ["prompt", "提示词", "上下文工程", "system prompt"],
    "api-integration": ["base_url", "api key", "apikey", "openai", "兼容", "接口", "报错"],
    "local-ai-web-app": ["fastapi", "sqlite", "react", "vite", "本地", "web 应用", "部署"],
}

TOPIC_NODE_HINTS: dict[str, list[str]] = {
    "Agent": ["tool-calling", "react-planning", "coding-agent-workflow"],
    "RAG": ["embeddings-vector-search", "rag-evaluation"],
    "微调": ["lora-finetuning", "instruction-tuning"],
    "评测": ["rag-evaluation", "instruction-tuning"],
    "开发工具": ["api-integration", "coding-agent-workflow", "local-ai-web-app"],
    "开发技巧": ["coding-agent-workflow", "prompt-context-engineering", "api-integration"],
    "大模型算法": ["transformer-attention", "instruction-tuning"],
    "推理优化": ["react-planning", "api-integration"],
    "多模态": ["instruction-tuning", "transformer-attention"],
}


def _clamp_int(value: Any, low: int, high: int, fallback: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def _clamp_float(value: Any, low: float, high: float, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def _haystack(item: SourceItem) -> str:
    return f"{item.title}\n{item.abstract}\n{' '.join(item.topics)}\n{item.raw_category or ''}".lower()


def choose_node_by_rules(item: SourceItem, nodes: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, float]:
    by_slug = {node["slug"]: node for node in nodes}
    scores: dict[str, float] = {}
    haystack = _haystack(item)

    for slug, keywords in NODE_KEYWORDS.items():
        hits = sum(1 for keyword in keywords if keyword.lower() in haystack)
        if hits:
            scores[slug] = scores.get(slug, 0.0) + hits * 1.4

    for topic in item.topics:
        for slug in TOPIC_NODE_HINTS.get(topic, []):
            scores[slug] = scores.get(slug, 0.0) + 1.1

    if item.source_kind == "community":
        for slug in ("coding-agent-workflow", "api-integration", "local-ai-web-app"):
            if slug in scores:
                scores[slug] += 0.4

    ranked = sorted(
        ((score, slug) for slug, score in scores.items() if slug in by_slug),
        reverse=True,
    )
    if not ranked:
        return None, 0.0
    score, slug = ranked[0]
    confidence = min(0.92, 0.35 + score / 8)
    return by_slug[slug], round(confidence, 2)


def build_rule_action(source_item_id: int, item: SourceItem, node: dict[str, Any] | None, confidence: float) -> LearningActionCard:
    if node:
        headline = f"把这条信息归到「{node['title']}」"
        why = f"标题或内容命中了 {', '.join(item.topics[:3]) or node['title']} 相关线索。"
        next_action = f"先看原文 10 分钟，记录它对「{node['title']}」的一个可实践启发。"
        difficulty = max(1, min(5, int(node.get("difficulty", 2))))
        estimated = 30 if item.source_kind == "community" else 60
        return LearningActionCard(
            source_item_id=source_item_id,
            node_slug=node["slug"],
            node_title=node["title"],
            track_slug=node.get("track_slug"),
            track_title=node.get("track_title"),
            action_type="try" if item.source_kind == "community" else "study",
            headline=headline,
            why_relevant=why,
            next_action=next_action,
            difficulty=difficulty,
            estimated_minutes=estimated,
            confidence=confidence,
            status="ready",
            generated_by="rules",
        )

    return LearningActionCard(
        source_item_id=source_item_id,
        node_slug=None,
        node_title=None,
        track_slug=None,
        track_title=None,
        action_type="read",
        headline="待智能归类的学习线索",
        why_relevant="规则分类没有找到足够明确的学习节点，但条目已通过信息源筛选。",
        next_action="快速浏览原文，确认是否值得收藏；如果有价值，再手动归入学习路线。",
        difficulty=2,
        estimated_minutes=15,
        confidence=0.1,
        status="pending",
        generated_by="rules",
    )


def normalize_llm_action(
    source_item_id: int,
    item: SourceItem,
    data: dict[str, Any],
    nodes: list[dict[str, Any]],
    fallback: LearningActionCard,
) -> LearningActionCard:
    by_slug = {node["slug"]: node for node in nodes}
    node_slug = data.get("node_slug")
    node = by_slug.get(str(node_slug)) if node_slug else None
    if node is None:
        return fallback

    action_type = str(data.get("action_type") or fallback.action_type)
    if action_type not in {"read", "study", "try", "fix", "reproduce", "compare"}:
        action_type = fallback.action_type

    return LearningActionCard(
        source_item_id=source_item_id,
        node_slug=node["slug"],
        node_title=node["title"],
        track_slug=node.get("track_slug"),
        track_title=node.get("track_title"),
        action_type=action_type,
        headline=str(data.get("headline") or fallback.headline)[:140],
        why_relevant=str(data.get("why_relevant") or fallback.why_relevant)[:260],
        next_action=str(data.get("next_action") or fallback.next_action)[:260],
        difficulty=_clamp_int(data.get("difficulty"), 1, 5, fallback.difficulty),
        estimated_minutes=_clamp_int(data.get("estimated_minutes"), 5, 240, fallback.estimated_minutes),
        confidence=_clamp_float(data.get("confidence"), 0, 1, max(fallback.confidence, 0.5)),
        status="ready",
        generated_by="llm",
    )


async def classify_source_item(
    settings: Settings,
    repository: RadarRepository,
    source_item_id: int,
) -> dict[str, Any] | None:
    item_data = repository.get_item(source_item_id)
    if not item_data:
        return None
    item = SourceItem(
        external_id=item_data["external_id"],
        source=item_data["source"],
        source_kind=item_data["source_kind"],
        title=item_data["title"],
        authors=item_data["authors"],
        abstract=item_data["abstract"],
        url=item_data["url"],
        code_url=item_data["code_url"],
        published_at=item_data["published_at"],
        fetched_at=item_data["fetched_at"],
        topics=item_data["topics"],
        raw_category=item_data["raw_category"],
        relevance_score=item_data["relevance_score"],
        source_weight=item_data["source_weight"],
        metadata=item_data["metadata"],
    )
    card = await build_action_card(settings, repository, source_item_id, item)
    repository.upsert_learning_action_card(card)
    return repository.get_inbox_item(source_item_id)


async def build_action_card(
    settings: Settings,
    repository: RadarRepository,
    source_item_id: int,
    item: SourceItem,
) -> LearningActionCard:
    nodes = repository.list_nodes_for_mapping()
    node, confidence = choose_node_by_rules(item, nodes)
    fallback = build_rule_action(source_item_id, item, node, confidence)

    llm = LLMClient(settings)
    if not llm.configured or not node:
        return fallback

    try:
        data = await llm.build_learning_action(item, nodes)
    except Exception:
        return fallback
    if not data:
        return fallback
    return normalize_llm_action(source_item_id, item, data, nodes, fallback)


async def classify_pending_source_items(
    settings: Settings,
    repository: RadarRepository,
    *,
    limit: int = 50,
    source: str | None = None,
) -> dict[str, Any]:
    pending = repository.list_unclassified_source_items(limit=limit, source=source)
    generated = 0
    for source_item_id, item in pending:
        card = await build_action_card(settings, repository, source_item_id, item)
        repository.upsert_learning_action_card(card)
        generated += 1
    return {
        "attempted_count": len(pending),
        "classified_count": generated,
        "llm_configured": settings.llm_configured,
    }
