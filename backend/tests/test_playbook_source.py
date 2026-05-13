from __future__ import annotations

import unittest

from backend.app.services.sources.playbook import (
    build_official_item,
    parse_hn_story,
    parse_playbook_feed,
    should_keep_playbook,
)


HF_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Build better coding agent workflows with MCP tools</title>
      <link>https://huggingface.co/blog/coding-agent-mcp</link>
      <description><![CDATA[<p>A practical guide to agent workflow, tool calling and context engineering.</p>]]></description>
      <pubDate>Mon, 04 May 2026 14:27:49 +0000</pubDate>
    </item>
    <item>
      <title>Company picnic photos</title>
      <link>https://huggingface.co/blog/picnic</link>
      <description><![CDATA[<p>Unrelated community update.</p>]]></description>
    </item>
  </channel>
</rss>
"""


class PlaybookSourceTest(unittest.TestCase):
    def test_official_token_efficiency_page_becomes_playbook_item(self) -> None:
        item = build_official_item(
            {
                "slug": "openai-cost-optimization",
                "source": "OpenAI",
                "title": "OpenAI Cost Optimization",
                "url": "https://platform.openai.com/docs/guides/cost-optimization",
                "raw_category": "效率技巧",
                "summary": "Batch API, prompt caching and token cost optimization.",
            },
            "<main><h1>Cost optimization</h1><p>Use prompt caching and Batch API to reduce token cost.</p></main>",
            "2026-05-04T00:00:00+00:00",
        )

        self.assertIsNotNone(item)
        self.assertEqual(item.source_kind, "playbook")
        self.assertIn("Token效率", item.topics)
        self.assertEqual(item.raw_category, "效率技巧")

    def test_feed_parser_keeps_ai_workflow_items_and_filters_noise(self) -> None:
        items = parse_playbook_feed("https://huggingface.co/blog/feed.xml", HF_FEED)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "Hugging Face Blog")
        self.assertIn("AI玩法", items[0].topics)
        self.assertIn("MCP", items[0].topics)

    def test_hn_story_parser_keeps_token_and_agent_topics(self) -> None:
        item = parse_hn_story(
            {
                "id": 123,
                "title": "Prompt caching changed how we run coding agents",
                "url": "https://example.com/prompt-caching-agents",
                "by": "tester",
                "score": 320,
                "time": 1777777777,
            },
            "2026-05-04T00:00:00+00:00",
        )

        self.assertIsNotNone(item)
        self.assertEqual(item.source, "Hacker News")
        self.assertIn("Token效率", item.topics)
        self.assertIn("AI玩法", item.topics)

    def test_noise_is_not_kept(self) -> None:
        self.assertFalse(should_keep_playbook("Launch party photos", "A casual recap", "开发社区"))


if __name__ == "__main__":
    unittest.main()
