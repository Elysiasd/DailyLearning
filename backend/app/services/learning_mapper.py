from __future__ import annotations

from typing import Any

from ..config import Settings
from ..database import RadarRepository
from ..domain import LearningActionCard, SourceItem
from .llm import LLMClient


NODE_KEYWORDS: dict[str, list[str]] = {
    "transformer-attention": ["transformer", "attention", "self-attention", "q/k/v", "位置编码"],
    "tokenization-context": [
        "token",
        "上下文",
        "prompt",
        "提示词",
        "context",
        "压缩",
        "prompt caching",
        "context caching",
        "token-efficient",
        "cost optimization",
        "batch api",
        "flex processing",
    ],
    "instruction-tuning": ["sft", "rlhf", "dpo", "指令微调", "对齐", "alignment"],
    "deep-learning-basics": ["训练", "反向传播", "优化器", "loss", "神经网络", "深度学习"],
    "classic-algorithms": ["算法", "数据结构", "leetcode", "动态规划", "图", "搜索"],
    "embeddings-vector-search": ["embedding", "向量", "检索", "召回", "rerank", "vector"],
    "rag-evaluation": ["rag", "评测", "eval", "幻觉", "答案质量", "benchmark"],
    "lora-finetuning": ["lora", "qlora", "微调", "fine-tune", "finetune"],
    "tool-calling": ["tool calling", "function calling", "structured outputs", "json schema", "工具调用", "api", "sdk"],
    "react-planning": ["react", "规划", "plan", "agent", "智能体", "multi-agent", "多智能体"],
    "mcp-protocol": ["mcp", "model context protocol", "server", "资源", "工具"],
    "coding-agent-workflow": ["codex", "claude code", "cursor", "coding agent", "cline", "代码助手", "code agent workflow"],
    "prompt-context-engineering": [
        "prompt",
        "提示词",
        "上下文工程",
        "system prompt",
        "context engineering",
        "context pruning",
        "context compression",
    ],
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
    "AI玩法": ["coding-agent-workflow", "react-planning", "prompt-context-engineering"],
    "Token效率": ["tokenization-context", "prompt-context-engineering", "api-integration"],
    "上下文工程": ["tokenization-context", "prompt-context-engineering", "coding-agent-workflow"],
    "Tool Use": ["tool-calling", "api-integration"],
    "Agent工作流": ["react-planning", "coding-agent-workflow", "tool-calling"],
    "MCP": ["mcp-protocol", "tool-calling"],
    "RAG实践": ["embeddings-vector-search", "rag-evaluation"],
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


def classify_information_quality(item: SourceItem, node: dict[str, Any] | None, confidence: float) -> tuple[str, str, str]:
    text = _haystack(item)
    if item.source_kind == "playbook":
        token_terms = [
            "token",
            "cost",
            "pricing",
            "cache",
            "caching",
            "batch",
            "flex",
            "latency",
            "成本",
            "缓存",
        ]
        agent_terms = ["agent", "mcp", "tool calling", "coding agent", "claude code", "codex", "智能体"]
        if any(term in text for term in token_terms):
            return "高价值学习线索", "转任务", "它直接关系到 token 预算、缓存或调用成本，适合转成一个优化实验。"
        if any(term in text for term in agent_terms):
            return "高价值学习线索", "转任务", "它可能代表新的 AI 工作流或 Agent 用法，适合快速试一次。"
        return "待判断", "重新归类", "它来自玩法雷达，但学习价值还需要快速确认。"

    if item.source_kind != "community":
        return "高价值学习线索", "阅读", "来源是论文、代码或模型类信息，优先进入学习流程。"

    noise_terms = ["抽奖", "红包", "口令", "灌水", "水帖", "闲聊", "求赞", "招聘", "招募令"]
    tool_terms = [
        "codex", "claude code", "cursor", "api", "base_url", "apikey", "key", "反代",
        "配置", "部署", "报错", "插件", "skill", "sdk", "模型供应商", "代理"
    ]
    learning_terms = [
        "学习路线", "教程", "指南", "论文", "paper", "github", "开源", "复现",
        "agent", "rag", "mcp", "lora", "微调", "评测", "benchmark", "课程", "资源"
    ]

    has_noise = any(term in text for term in noise_terms)
    has_tool = any(term in text for term in tool_terms)
    has_learning = any(term in text for term in learning_terms)
    content_size = len(item.abstract or "")

    if has_noise and not has_learning and not has_tool:
        return "闲聊噪声", "忽略", "内容更像社区互动，暂不进入主学习流。"
    if has_tool:
        return "工具动态", "转任务", "它可能影响本地 AI 开发工具链，适合转成小实验。"
    if has_learning and (confidence >= 0.45 or item.relevance_score >= 8 or content_size >= 800):
        return "高价值学习线索", "收藏", "它包含可挂到路线节点的学习材料或实践经验。"
    if item.relevance_score < 5 and content_size < 300:
        return "闲聊噪声", "忽略", "有效学习信号较弱，默认降到低优先级。"
    return "待判断", "重新归类", "规则无法确定价值，适合快速 triage。"


def choose_node_by_rules(item: SourceItem, nodes: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, float]:
    by_slug = {node["slug"]: node for node in nodes}
    scores: dict[str, float] = {}
    title = item.title.lower()
    abstract = (item.abstract or "").lower()
    category = (item.raw_category or "").lower()
    haystack = f"{title}\n{abstract}\n{category}"

    for slug, keywords in NODE_KEYWORDS.items():
        score = 0.0
        for keyword in keywords:
            lowered = keyword.lower()
            if lowered in title:
                score += 2.4
            if lowered in abstract:
                score += 0.9
            if lowered in category:
                score += 0.4
        if score:
            scores[slug] = scores.get(slug, 0.0) + score

    for topic in item.topics:
        for slug in TOPIC_NODE_HINTS.get(topic, []):
            scores[slug] = scores.get(slug, 0.0) + 0.45

    if item.source_kind == "community":
        for slug in ("coding-agent-workflow", "api-integration", "local-ai-web-app"):
            if slug in scores:
                scores[slug] += 0.7
        if "开发调优" in (item.raw_category or ""):
            for slug in ("api-integration", "coding-agent-workflow"):
                scores[slug] = scores.get(slug, 0.0) + 1.2
    elif item.source_kind == "playbook":
        for slug in ("tokenization-context", "prompt-context-engineering", "coding-agent-workflow", "tool-calling"):
            if slug in scores:
                scores[slug] += 0.8
        if any(topic in item.topics for topic in ("Token效率", "上下文工程")):
            scores["tokenization-context"] = scores.get("tokenization-context", 0.0) + 1.4
            scores["prompt-context-engineering"] = scores.get("prompt-context-engineering", 0.0) + 1.0
        if any(topic in item.topics for topic in ("AI玩法", "Agent工作流", "MCP")):
            scores["coding-agent-workflow"] = scores.get("coding-agent-workflow", 0.0) + 1.1

    if "agent" in title or "智能体" in title:
        scores["react-planning"] = scores.get("react-planning", 0.0) + 1.6
    if "codex" in title or "claude code" in title or "cursor" in title:
        scores["coding-agent-workflow"] = scores.get("coding-agent-workflow", 0.0) + 2.2
    if "api" in title or "key" in title or "base_url" in title or "反代" in title:
        scores["api-integration"] = scores.get("api-integration", 0.0) + 2.0

    ranked = sorted(
        ((score, slug) for slug, score in scores.items() if slug in by_slug),
        reverse=True,
    )
    if not ranked:
        return None, 0.0
    score, slug = ranked[0]
    if score < 1.6:
        return None, 0.18
    confidence = min(0.92, 0.28 + score / 9)
    return by_slug[slug], round(confidence, 2)


def build_rule_action(source_item_id: int, item: SourceItem, node: dict[str, Any] | None, confidence: float) -> LearningActionCard:
    quality_label, recommended_action, quality_reason = classify_information_quality(item, node, confidence)
    if node:
        headline = f"把这条信息归到「{node['title']}」"
        why = f"{quality_reason} 命中主题: {', '.join(item.topics[:3]) or node['title']}。"
        if recommended_action == "转任务":
            next_action = f"打开原文，抽取一个能在本地复现的小步骤，挂到「{node['title']}」。"
        elif recommended_action == "收藏":
            next_action = f"先收藏原文，再提取它对「{node['title']}」最有价值的一条学习材料。"
        elif recommended_action == "重新归类":
            next_action = "快速核对标题、板块和正文片段，必要时重新归入更合适的学习节点。"
        elif recommended_action == "忽略":
            next_action = "低优先级处理；除非标题强相关，否则直接忽略。"
        else:
            next_action = f"先看原文 10 分钟，记录它对「{node['title']}」的一个可实践启发。"
        difficulty = max(1, min(5, int(node.get("difficulty", 2))))
        estimated = 20 if item.source_kind == "playbook" else (30 if item.source_kind == "community" else 60)
        action_type = "try" if item.source_kind in {"community", "playbook"} else "study"
        if item.source_kind == "playbook" and recommended_action == "转任务":
            if "Token效率" in item.topics:
                next_action = f"用 20 分钟打开原文，提取一个能立刻节省 token 或降低延迟的做法，挂到「{node['title']}」。"
            else:
                next_action = f"用 20 分钟试一个最小工作流，把可复用步骤记录到「{node['title']}」。"
        return LearningActionCard(
            source_item_id=source_item_id,
            node_slug=node["slug"],
            node_title=node["title"],
            track_slug=node.get("track_slug"),
            track_title=node.get("track_title"),
            action_type=action_type,
            headline=headline,
            why_relevant=why,
            next_action=next_action,
            difficulty=difficulty,
            estimated_minutes=estimated,
            confidence=confidence,
            status="low_priority" if quality_label == "闲聊噪声" else "ready",
            generated_by="rules",
            quality_label=quality_label,
            recommended_action=recommended_action,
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
        status="low_priority" if quality_label == "闲聊噪声" else "pending",
        generated_by="rules",
        quality_label=quality_label,
        recommended_action=recommended_action,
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
        quality_label=fallback.quality_label,
        recommended_action=fallback.recommended_action,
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
    *,
    use_llm: bool = True,
) -> LearningActionCard:
    nodes = repository.list_nodes_for_mapping()
    node, confidence = choose_node_by_rules(item, nodes)
    fallback = build_rule_action(source_item_id, item, node, confidence)

    llm = LLMClient(settings)
    if not use_llm or not llm.configured or not node:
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
    source_kind: str | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    pending = repository.list_unclassified_source_items(limit=limit, source=source, source_kind=source_kind)
    generated = 0
    for source_item_id, item in pending:
        card = await build_action_card(settings, repository, source_item_id, item, use_llm=use_llm)
        repository.upsert_learning_action_card(card)
        generated += 1
    return {
        "attempted_count": len(pending),
        "classified_count": generated,
        "llm_configured": settings.llm_configured,
    }
