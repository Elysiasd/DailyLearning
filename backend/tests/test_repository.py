from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.app.database import RadarRepository
from backend.app.domain import SourceItem
from backend.app.domain import LearningActionCard
from backend.app.services.learning_seed import load_learning_seed


def item(title: str = "Codex 桌面版插件问题") -> SourceItem:
    return SourceItem(
        external_id="linux_do:1",
        source="linux.do",
        source_kind="community",
        title=title,
        authors=["tester"],
        abstract="讨论 Codex、ChatGPT 和插件登录问题。",
        url="https://linux.do/t/topic/1",
        published_at="2026-05-04T00:00:00+00:00",
        fetched_at="2026-05-04T01:00:00+00:00",
        topics=["Agent", "开发工具"],
        raw_category="开发调优",
        relevance_score=5.0,
        source_weight=45.0,
        metadata={"access": "public_rss"},
    )


class RepositoryTest(unittest.TestCase):
    def test_upsert_creates_pending_digest_and_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()

            repo.upsert_source_items([item()])
            repo.upsert_source_items([item("Codex 桌面版登录问题更新")])
            rows = repo.list_radar()

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["title"], "Codex 桌面版登录问题更新")
            self.assertEqual(rows[0]["digest"]["status"], "pending")
            self.assertIn("原帖", rows[0]["digest"]["related_links"][0]["label"])

    def test_user_signal_drives_learning_queue_and_ignore_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            source_id = repo.upsert_source_items([item()])[0]

            repo.update_signal(source_id, {"favorite": True, "difficulty_rating": 3})
            queue = repo.learning_queue()
            self.assertEqual(len(queue), 1)
            self.assertTrue(queue[0]["user_signal"]["favorite"])

            repo.update_signal(source_id, {"ignored": True})
            self.assertEqual(repo.list_radar(), [])

    def test_pending_items_can_be_loaded_and_marked_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            source_id = repo.upsert_source_items([item()])[0]

            pending = repo.list_pending_digest_source_items(limit=5, source="linux.do")
            self.assertEqual(len(pending), 1)
            self.assertEqual(pending[0][0], source_id)
            self.assertEqual(pending[0][1].title, "Codex 桌面版插件问题")

            repo.upsert_digest_card(
                source_id,
                {
                    "one_liner": "这是一条 Codex 插件登录问题的排查线索。",
                    "beginner_guide": "先确认登录态，再看插件权限。",
                    "prerequisites": ["Codex", "开发工具"],
                    "why_matters": "它能帮助定位桌面端插件使用问题。",
                    "worth_reading": "值得遇到同类问题时查看。",
                    "reading_order": "先看错误提示，再看回复。",
                    "related_links": [{"label": "原帖", "url": "https://linux.do/t/topic/1"}],
                    "importance_score": 7,
                },
                status="ready",
            )

            rows = repo.list_radar()
            self.assertEqual(rows[0]["digest"]["status"], "ready")
            self.assertEqual(repo.list_pending_digest_source_items(limit=5, source="linux.do"), [])

    def test_seed_learning_content_creates_tracks_and_resources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()

            result = repo.seed_learning_content(load_learning_seed())
            self.assertGreaterEqual(result["tracks"], 1)
            self.assertGreaterEqual(result["nodes"], 1)
            self.assertGreaterEqual(result["lessons"], 1)
            self.assertGreaterEqual(result["resources"], 1)
            self.assertGreaterEqual(result["tasks"], 1)

            second_result = repo.seed_learning_content(load_learning_seed())
            self.assertEqual(second_result["lessons"], result["lessons"])

            tracks = repo.list_tracks()
            self.assertGreaterEqual(len(tracks), 1)
            detail = repo.get_track_detail("agent-architecture")
            self.assertIsNotNone(detail)
            self.assertGreaterEqual(len(detail["nodes"]), 1)
            self.assertGreaterEqual(len(detail["resources"]), 1)
            self.assertGreaterEqual(len(detail["tasks"]), 1)

            lessons = repo.list_lessons(query="RAG")
            self.assertGreaterEqual(len(lessons), 1)
            self.assertTrue(any(lesson["node_slug"] == "rag-evaluation" for lesson in lessons))
            lesson = repo.get_lesson("transformer-attention")
            self.assertIsNotNone(lesson)
            self.assertEqual(lesson["node_title"], "Transformer 与 Attention")
            self.assertGreaterEqual(len(lesson["key_terms"]), 1)

    def test_progress_and_inbox_item_queries_work(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            source_id = repo.upsert_source_items([item()])[0]
            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=source_id,
                    node_slug="coding-agent-workflow",
                    node_title="Coding Agent 工作流",
                    track_slug="agent-workflow",
                    track_title="Agent 使用技巧",
                    action_type="try",
                    headline="把这条信息归到「Coding Agent 工作流」",
                    why_relevant="测试动作卡",
                    next_action="先看原文。",
                    difficulty=2,
                    estimated_minutes=20,
                    confidence=0.8,
                    status="ready",
                    generated_by="rules",
                )
            )

            inbox_item = repo.get_inbox_item(source_id)
            self.assertIsNotNone(inbox_item)
            self.assertEqual(inbox_item["action_card"]["node_slug"], "coding-agent-workflow")

            progress = repo.update_progress("coding-agent-workflow", {"status": "done", "mastery_score": 1})
            self.assertEqual(progress["status"], "done")
            items = repo.list_progress()
            self.assertGreaterEqual(len(items), 1)

    def test_lesson_listing_can_filter_by_track(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())

            lessons = repo.list_lessons(track_slug="agent-architecture")
            self.assertGreaterEqual(len(lessons), 3)
            self.assertTrue(all(lesson["track_slug"] == "agent-architecture" for lesson in lessons))

    def test_lesson_generation_endpoint_can_be_wired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())

            lesson = repo.get_lesson("api-integration")
            self.assertIsNotNone(lesson)
            self.assertIn("OpenAI 兼容 API 集成", lesson["node_title"])


if __name__ == "__main__":
    unittest.main()
