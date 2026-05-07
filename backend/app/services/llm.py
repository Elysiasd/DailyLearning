from __future__ import annotations

import json
from typing import Any

import httpx

from ..config import Settings
from ..domain import SourceItem


class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return self.settings.llm_configured

    async def build_digest(self, item: SourceItem) -> dict[str, Any] | None:
        if not self.configured:
            return None

        abstract = item.abstract.strip()
        if len(abstract) > 2200:
            abstract = f"{abstract[:2200]}\n\n[原始内容较长，以上为前 2200 字节选。]"
        prompt = (
            "你是 AI 研究学习助手。请把下面的信息转成初学者友好的中文导读。"
            "只返回 JSON，字段为 one_liner, beginner_guide, prerequisites, "
            "why_matters, worth_reading, reading_order, related_links, importance_score。"
            "每个字段都要简洁，beginner_guide 控制在 120 字以内。不要输出多余文字。\n\n"
            f"标题: {item.title}\n"
            f"来源: {item.source}\n"
            f"主题: {', '.join(item.topics)}\n"
            f"摘要: {abstract}\n"
            f"链接: {item.url}\n"
        )
        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": "你只输出严格 JSON，不要 Markdown，不要解释。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 900,
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        url = f"{self.settings.llm_base_url.rstrip('/')}/chat/completions"
        timeout = httpx.Timeout(30.0, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"].strip()
        content = content.removeprefix("```json").removesuffix("```").strip()
        data = json.loads(content)
        if "related_links" not in data:
            data["related_links"] = [{"label": "原帖", "url": item.url}]
        if "importance_score" not in data:
            data["importance_score"] = max(1.0, min(10.0, item.relevance_score))
        return data

    async def build_learning_action(
        self,
        item: SourceItem,
        nodes: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        if not self.configured:
            return None

        abstract = item.abstract.strip()
        if len(abstract) > 2200:
            abstract = f"{abstract[:2200]}\n\n[原始内容较长，以上为前 2200 字节选。]"
        node_lines = []
        for node in nodes[:12]:
            node_lines.append(
                f"- {node['slug']} | {node['title']} | {node.get('phase', '')} | {', '.join(node.get('topics', []))}"
            )
        prompt = (
            "你是 AI 学习路线助手。请把下面条目转换成学习动作卡，帮助初学者决定该看哪个节点以及下一步做什么。"
            "只返回 JSON，字段为 node_slug, action_type, headline, why_relevant, next_action, difficulty, estimated_minutes, confidence。"
            "action_type 只可取 read, study, try, fix, reproduce, compare。headline 和 next_action 要简短具体。\n\n"
            "可选学习节点:\n"
            + "\n".join(node_lines)
            + "\n\n"
            f"标题: {item.title}\n"
            f"来源: {item.source}\n"
            f"主题: {', '.join(item.topics)}\n"
            f"摘要: {abstract}\n"
            f"链接: {item.url}\n"
        )
        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": "你只输出严格 JSON，不要 Markdown，不要解释。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 600,
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        url = f"{self.settings.llm_base_url.rstrip('/')}/chat/completions"
        timeout = httpx.Timeout(30.0, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"].strip()
        content = content.removeprefix("```json").removesuffix("```").strip()
        return json.loads(content)

    async def build_digest_with_fallback(self, item: SourceItem) -> dict[str, Any] | None:
        try:
            return await self.build_digest(item)
        except Exception:
            return None
