from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.app.config import Settings
from backend.app.database import RadarRepository
from backend.app.domain import SourceItem
from backend.app.services.learning_mapper import build_action_card
from backend.app.services.learning_seed import load_learning_seed


class LearningMapperTest(unittest.TestCase):
    def test_rule_mapper_places_agent_item_into_agent_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            lesson = repo.get_lesson("tool-calling")
            self.assertIsNotNone(lesson)
            self.assertIn("Tool Calling", lesson["node_title"])
            item = SourceItem(
                external_id="linux_do:test",
                source="linux.do",
                source_kind="community",
                title="Codex 和 Claude Code 的工作流怎么配合",
                authors=["tester"],
                abstract="讨论 coding agent、上下文工程、API 调试和开发技巧。",
                url="https://linux.do/t/topic/1",
                published_at="2026-05-05T00:00:00+00:00",
                fetched_at="2026-05-05T00:10:00+00:00",
                topics=["Agent", "开发工具"],
                raw_category="开发调优",
                relevance_score=5.0,
                source_weight=45.0,
                metadata={},
            )
            settings = Settings(
                database_path=Path(tmp) / "radar.sqlite",
                timezone="Asia/Shanghai",
                daily_time="09:00",
                collect_on_startup=False,
                linux_do_feed_urls=[],
                linux_do_user_agent="test",
                llm_base_url=None,
                llm_api_key=None,
                llm_model=None,
                cors_origins=[],
            )

            card = asyncio.run(build_action_card(settings, repo, 1, item))

            self.assertEqual(card.node_slug, "coding-agent-workflow")
            self.assertEqual(card.track_slug, "agent-workflow")
            self.assertEqual(card.status, "ready")

    def test_rule_mapper_places_token_efficiency_playbook_into_context_node(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            settings = Settings(
                database_path=Path(tmp) / "radar.sqlite",
                timezone="Asia/Shanghai",
                daily_time="09:00",
                collect_on_startup=False,
                linux_do_feed_urls=[],
                linux_do_user_agent="test",
                llm_base_url=None,
                llm_api_key=None,
                llm_model=None,
                cors_origins=[],
            )
            item = SourceItem(
                external_id="playbook:test",
                source="OpenAI",
                source_kind="playbook",
                title="Prompt Caching and Batch API cost optimization",
                authors=["OpenAI"],
                abstract="Use prompt caching and context engineering to reduce token cost and latency.",
                url="https://platform.openai.com/docs/guides/prompt-caching",
                published_at=None,
                fetched_at="2026-05-05T00:10:00+00:00",
                topics=["Token效率", "上下文工程"],
                raw_category="效率技巧",
                relevance_score=8.0,
                source_weight=66.0,
                metadata={},
            )

            card = asyncio.run(build_action_card(settings, repo, 1, item))

            self.assertEqual(card.node_slug, "tokenization-context")
            self.assertEqual(card.action_type, "try")
            self.assertEqual(card.recommended_action, "转任务")
            self.assertIn("token", card.next_action.lower())


if __name__ == "__main__":
    unittest.main()
