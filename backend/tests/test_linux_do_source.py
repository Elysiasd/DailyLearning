from __future__ import annotations

import unittest

from backend.app.services.sources.linux_do import (
    looks_like_cloudflare_challenge,
    merge_duplicates,
    parse_feed,
)


RSS = """<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <item>
      <title>佬友们现在都用哪些 Coding Agent 应用写代码？有没有推荐的？</title>
      <dc:creator><![CDATA[tester]]></dc:creator>
      <category>搞七捻三</category>
      <description><![CDATA[<p>想比较 Codex、Claude Code 和 Cursor 的实际体验。</p>]]></description>
      <link>https://linux.do/t/topic/2109707</link>
      <pubDate>Mon, 04 May 2026 14:27:49 +0000</pubDate>
    </item>
    <item>
      <title>Vaultwarden 本地部署自托管服务报错求助</title>
      <dc:creator><![CDATA[dev]]></dc:creator>
      <category>开发调优</category>
      <description><![CDATA[<p>Docker 部署时 API 报错。</p>]]></description>
      <link>https://linux.do/t/topic/2109759</link>
      <pubDate>Mon, 04 May 2026 14:37:58 +0000</pubDate>
    </item>
    <item>
      <title>洛克王国异色格兰种子点击就送</title>
      <dc:creator><![CDATA[player]]></dc:creator>
      <category>搞七捻三</category>
      <description><![CDATA[<p>游戏好友福利。</p>]]></description>
      <link>https://linux.do/t/topic/2109774</link>
      <pubDate>Mon, 04 May 2026 14:41:21 +0000</pubDate>
    </item>
  </channel>
</rss>
"""


class LinuxDoSourceTest(unittest.TestCase):
    def test_parse_feed_filters_ai_and_dev_items(self) -> None:
        items, skipped = parse_feed("https://linux.do/latest.rss", RSS, "2026-05-04T00:00:00+00:00")

        self.assertEqual(skipped, 1)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].external_id, "linux_do:2109707")
        self.assertIn("Agent", items[0].topics)
        self.assertIn("开发工具", items[1].topics)
        self.assertEqual(items[0].source, "linux.do")
        self.assertEqual(items[0].source_kind, "community")

    def test_merge_duplicates_keeps_one_item_and_combines_feeds(self) -> None:
        latest_items, _ = parse_feed("https://linux.do/latest.rss", RSS, "2026-05-04T00:00:00+00:00")
        top_items, _ = parse_feed("https://linux.do/top.rss", RSS, "2026-05-04T00:00:00+00:00")

        merged = merge_duplicates(latest_items + top_items)

        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0].metadata["feed_kind"], "top+latest")
        self.assertGreaterEqual(merged[0].source_weight, 48.0)

    def test_cloudflare_challenge_is_detected(self) -> None:
        self.assertTrue(
            looks_like_cloudflare_challenge("<html><title>Just a moment...</title>cf_chl</html>")
        )


if __name__ == "__main__":
    unittest.main()
