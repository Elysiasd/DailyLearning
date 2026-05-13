from __future__ import annotations

import tempfile
import unittest
import asyncio
from pathlib import Path

from backend.app.config import Settings
from backend.app.database import RadarRepository
from backend.app.domain import SourceItem
from backend.app.domain import LearningActionCard
from backend.app.services.learning_mapper import classify_information_quality, classify_pending_source_items
from backend.app.services.learning_seed import load_learning_seed
from backend.app.services.sources.frontier import parse_arxiv_feed, parse_github_items, parse_huggingface_models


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
    def test_quality_classifier_uses_action_verbs_from_triage_workflow(self) -> None:
        tool_quality = classify_information_quality(item("Claude Code API 配置教程"), None, 0.8)
        self.assertEqual(tool_quality[:2], ("工具动态", "转任务"))

        learning = item("Agent 学习路线和开源项目汇总")
        learning.abstract = "这是一份包含课程、论文、GitHub 项目和复现实验的长篇学习指南。" * 20
        learning_quality = classify_information_quality(learning, None, 0.7)
        self.assertEqual(learning_quality[:2], ("高价值学习线索", "收藏"))

    def test_classification_works_without_llm_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "radar.sqlite"
            repo = RadarRepository(db_path)
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            repo.upsert_source_items([item("Claude Code API 配置教程")])
            settings = Settings(
                database_path=db_path,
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

            result = asyncio.run(classify_pending_source_items(settings, repo, limit=5, source="linux.do"))
            inbox = repo.list_inbox(quality="工具动态")

            self.assertFalse(result["llm_configured"])
            self.assertEqual(result["classified_count"], 1)
            self.assertEqual(inbox[0]["action_card"]["recommended_action"], "转任务")

    def test_frontier_source_parsers_create_standard_source_items(self) -> None:
        arxiv_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2605.00001v1</id>
            <title>Agentic Retrieval Augmented Generation for LLMs</title>
            <summary>A paper about LLM agents, RAG, evaluation, and tool use.</summary>
            <published>2026-05-01T00:00:00Z</published>
            <author><name>Ada Researcher</name></author>
          </entry>
        </feed>
        """
        github_payload = {
            "items": [
                {
                    "id": 123,
                    "full_name": "example/agent-rag",
                    "html_url": "https://github.com/example/agent-rag",
                    "description": "Open source LLM Agent and RAG toolkit.",
                    "topics": ["llm", "agent", "rag"],
                    "stargazers_count": 500,
                    "pushed_at": "2026-05-01T00:00:00Z",
                    "owner": {"login": "example"},
                    "language": "Python",
                }
            ]
        }
        hf_payload = [
            {
                "modelId": "example/llm-agent-model",
                "pipeline_tag": "text-generation",
                "tags": ["llm", "agent"],
                "likes": 12,
                "downloads": 1000,
                "lastModified": "2026-05-01T00:00:00Z",
            }
        ]

        arxiv_item = parse_arxiv_feed(arxiv_xml)[0]
        github_item = parse_github_items(github_payload)[0]
        hf_item = parse_huggingface_models(hf_payload)[0]

        self.assertEqual(arxiv_item.source_kind, "paper")
        self.assertEqual(github_item.source_kind, "code")
        self.assertEqual(hf_item.source_kind, "model")
        self.assertIn("Agent", set(arxiv_item.topics + github_item.topics + hf_item.topics))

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

    def test_dashboard_returns_stable_learning_summary(self) -> None:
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
            repo.update_progress("coding-agent-workflow", {"status": "active", "mastery_score": 0.4})

            dashboard = repo.dashboard()
            self.assertGreaterEqual(dashboard["stats"]["tracks"], 1)
            self.assertIsNotNone(dashboard["learning_focus"])
            self.assertGreaterEqual(len(dashboard["recent_resources"]), 1)
            self.assertGreaterEqual(len(dashboard["next_tasks"]), 1)
            self.assertGreaterEqual(len(dashboard["inbox_highlights"]), 1)
            self.assertIn("percent", dashboard["completion"])

    def test_study_today_returns_focused_learning_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            source_id = repo.upsert_source_items([item("Agent 工具调用实践")])[0]
            playbook = item("Prompt Caching 和 Coding Agent token 成本优化")
            playbook.external_id = "playbook:official:prompt-caching"
            playbook.source = "OpenAI"
            playbook.source_kind = "playbook"
            playbook.abstract = "Use prompt caching, context engineering and Batch API to reduce token cost."
            playbook.url = "https://platform.openai.com/docs/guides/prompt-caching"
            playbook.topics = ["Token效率", "上下文工程", "AI玩法"]
            playbook.raw_category = "效率技巧"
            playbook.relevance_score = 8.0
            playbook_id = repo.upsert_source_items([playbook])[0]
            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=source_id,
                    node_slug="tool-calling",
                    node_title="Tool Calling 与函数调用",
                    track_slug="agent-architecture",
                    track_title="Agent 架构",
                    action_type="try",
                    headline="把这条信息归到「Tool Calling 与函数调用」",
                    why_relevant="适合做工具调用练习。",
                    next_action="先看原帖，再写一个工具 schema。",
                    difficulty=2,
                    estimated_minutes=25,
                    confidence=0.8,
                    status="ready",
                    generated_by="rules",
                )
            )
            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=playbook_id,
                    node_slug="tokenization-context",
                    node_title="Tokenizer 与上下文管理",
                    track_slug="llm-foundations",
                    track_title="大模型基础",
                    action_type="try",
                    headline="把这条信息归到「Tokenizer 与上下文管理」",
                    why_relevant="它直接关系到 token 预算。",
                    next_action="提取一个能立刻节省 token 的做法。",
                    difficulty=2,
                    estimated_minutes=20,
                    confidence=0.9,
                    status="ready",
                    generated_by="rules",
                    quality_label="高价值学习线索",
                    recommended_action="转任务",
                )
            )
            task = repo.list_tasks(status="not_started")[0]
            repo.update_task_status(task["id"], "active")

            today = repo.study_today()

            self.assertIn("focus_node", today)
            self.assertIn("lesson", today)
            self.assertIn("task_counts", today)
            self.assertLessEqual(len(today["resources"]), 2)
            self.assertLessEqual(len(today["inbox"]), 3)
            self.assertLessEqual(len(today["play_radar"]), 3)
            self.assertEqual(today["play_radar"][0]["id"], playbook_id)
            self.assertTrue(today["lesson"]["headline"])
            self.assertLessEqual(len(today["lesson"]["terms"]), 5)

    def test_task_status_updates_node_progress(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())

            task = repo.list_tasks(status="not_started")[0]
            active = repo.update_task_status(task["id"], "active")
            self.assertEqual(active["status"], "active")

            progress = repo.list_progress()
            node = next(item for item in progress if item["node_slug"] == task["node_slug"])
            self.assertEqual(node["status"], "active")
            self.assertGreater(node["mastery_score"], 0)

            done = repo.update_task_status(task["id"], "done")
            self.assertEqual(done["status"], "done")
            node = next(item for item in repo.list_progress() if item["node_slug"] == task["node_slug"])
            self.assertIn(node["status"], {"active", "done"})
            self.assertGreaterEqual(node["done_task_count"], 1)

    def test_progress_start_does_not_leave_active_node_at_full_mastery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())

            repo.update_progress("transformer-attention", {"status": "done", "mastery_score": 1})
            active = repo.update_progress("transformer-attention", {"status": "active"})

            self.assertEqual(active["status"], "active")
            self.assertLess(active["mastery_score"], 1)

    def test_inbox_quality_filter_hides_noise_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            high_id = repo.upsert_source_items([item("Agent 学习路线和开源项目汇总")])[0]
            noise = item("抽奖红包闲聊")
            noise.external_id = "linux_do:noise"
            noise.abstract = "抽奖红包口令，和学习目标无关。"
            noise_id = repo.upsert_source_items([noise])[0]
            tool = item("Claude Code API 代理配置技巧")
            tool.external_id = "linux_do:tool"
            tool.abstract = "讨论 Claude Code、API、base_url 和本地开发工具配置。"
            tool_id = repo.upsert_source_items([tool])[0]

            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=high_id,
                    node_slug="react-planning",
                    node_title="ReAct 与任务规划",
                    track_slug="agent-architecture",
                    track_title="Agent 架构",
                    action_type="study",
                    headline="Agent 学习路线",
                    why_relevant="高价值学习线索",
                    next_action="阅读并收藏。",
                    quality_label="高价值学习线索",
                    recommended_action="学习",
                )
            )
            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=noise_id,
                    node_slug=None,
                    node_title=None,
                    track_slug=None,
                    track_title=None,
                    action_type="read",
                    headline="闲聊噪声",
                    why_relevant="噪声",
                    next_action="忽略。",
                    status="low_priority",
                    quality_label="闲聊噪声",
                    recommended_action="忽略",
                )
            )
            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=tool_id,
                    node_slug="api-integration",
                    node_title="OpenAI 兼容 API 集成",
                    track_slug="ai-dev-skills",
                    track_title="AI 开发技巧",
                    action_type="try",
                    headline="工具动态",
                    why_relevant="工具动态",
                    next_action="转成本地实验。",
                    quality_label="工具动态",
                    recommended_action="转任务",
                )
            )

            default_items = repo.list_inbox()
            self.assertTrue(any(entry["id"] == high_id for entry in default_items))
            self.assertFalse(any(entry["id"] == noise_id for entry in default_items))
            self.assertFalse(any(entry["id"] == tool_id for entry in default_items))

            noise_items = repo.list_inbox(quality="闲聊噪声", include_noise=True)
            self.assertEqual(noise_items[0]["id"], noise_id)
            tool_items = repo.list_inbox(quality="工具动态")
            self.assertEqual(tool_items[0]["id"], tool_id)

    def test_new_ambiguous_action_cards_are_not_reclassified_forever(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            source_id = repo.upsert_source_items([item("模型能力闲聊")])[0]

            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=source_id,
                    node_slug=None,
                    node_title=None,
                    track_slug=None,
                    track_title=None,
                    action_type="read",
                    headline="待智能归类的学习线索",
                    why_relevant="标题或内容命中了 大模型算法 相关线索。",
                    next_action="快速浏览原文。",
                    difficulty=2,
                    estimated_minutes=15,
                    confidence=0.5,
                    status="ready",
                    generated_by="rules",
                    quality_label="待判断",
                    recommended_action="阅读",
                )
            )
            self.assertEqual(len(repo.list_unclassified_source_items(limit=5, source="linux.do")), 1)

            repo.upsert_learning_action_card(
                LearningActionCard(
                    source_item_id=source_id,
                    node_slug=None,
                    node_title=None,
                    track_slug=None,
                    track_title=None,
                    action_type="read",
                    headline="待智能归类的学习线索",
                    why_relevant="规则无法确定价值，适合快速 triage。 命中主题: 大模型算法。",
                    next_action="快速浏览原文。",
                    difficulty=2,
                    estimated_minutes=15,
                    confidence=0.5,
                    status="ready",
                    generated_by="rules",
                    quality_label="待判断",
                    recommended_action="阅读",
                )
            )
            self.assertEqual(repo.list_unclassified_source_items(limit=5, source="linux.do"), [])

    def test_resource_filters_by_track_difficulty_and_time(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())

            resources = repo.list_resources(
                track_slug="llm-foundations",
                difficulty=3,
                max_minutes=500,
            )
            self.assertGreaterEqual(len(resources), 1)
            self.assertTrue(all(resource["track_slug"] == "llm-foundations" for resource in resources))
            self.assertTrue(all(resource["difficulty"] <= 3 for resource in resources))

    def test_dashboard_today_fills_two_resource_slots_when_possible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = RadarRepository(Path(tmp) / "radar.sqlite")
            repo.initialize()
            repo.seed_learning_content(load_learning_seed())
            repo.update_progress("deep-learning-basics", {"status": "active"})

            today = repo.dashboard()["today"]
            self.assertIsNotNone(today["focus_node"])
            self.assertGreaterEqual(len(today["resources"]), 2)


if __name__ == "__main__":
    unittest.main()
