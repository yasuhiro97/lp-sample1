import unittest

from description import DISCLAIMER, build_description
from script_io import Scene


def scene(n, kind="news", status="confirmed", name="媒体A", url="https://example.com/a"):
    return Scene("w01", n, 5.0, kind, f"見出し{n}", "本文", status,
                 name if kind == "news" else "", url if kind == "news" else "")


class DescriptionTest(unittest.TestCase):
    def test_starts_with_disclaimer(self):
        self.assertTrue(build_description([scene(1)]).startswith(DISCLAIMER))
        self.assertIn("非公式", DISCLAIMER)

    def test_sources_listed_once_in_order(self):
        text = build_description([
            scene(1, url="https://example.com/a"),
            scene(2, name="媒体B", url="https://example.com/b"),
            scene(3, url="https://example.com/a"),
        ])
        self.assertEqual(text.count("https://example.com/a"), 1)
        self.assertLess(text.index("https://example.com/a"), text.index("https://example.com/b"))
        self.assertIn("・媒体A https://example.com/a", text)

    def test_unconfirmed_notice_only_when_present(self):
        self.assertNotIn("未確認", build_description([scene(1)]))
        self.assertIn("未確認", build_description([scene(1), scene(2, status="unconfirmed")]))

    def test_no_news_scenes_has_no_source_section(self):
        text = build_description([scene(1, kind="title"), scene(2, kind="opinion")])
        self.assertNotIn("出典", text.replace("転載", ""))

    def test_ends_with_not_a_repost_note(self):
        self.assertTrue(build_description([scene(1)]).rstrip().endswith("記事の転載ではありません。"))


if __name__ == "__main__":
    unittest.main()
