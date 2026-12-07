import os
import re
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(BASE)


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


class DocsTest(unittest.TestCase):
    def test_every_profile_candidate_says_unofficial(self):
        sections = re.split(r"^## 案", read(BASE, "PROFILE.md"), flags=re.M)[1:]
        self.assertEqual(len(sections), 3)
        for s in sections:
            self.assertIn("非公式", s)

    def test_monetize_has_no_hardcoded_thresholds(self):
        text = read(BASE, "MONETIZE.md")
        for number in ("4000", "4,000", "1000", "1,000"):
            self.assertNotIn(number, text)

    def test_readme_mentions_all_commands(self):
        text = read(BASE, "README.md")
        for word in ("make_weekly.py", "description.py", "x_post.py", "unittest"):
            self.assertIn(word, text)

    def test_claude_md_points_to_swallows(self):
        self.assertIn("swallows/README.md", read(ROOT, "CLAUDE.md"))

    def test_readme_has_thumbnail_section_with_rules(self):
        text = read(BASE, "README.md")
        section = text.split("## サムネイル", 1)[1].split("\n## ", 1)[0]
        self.assertIn("canva.link/ok1ns2erh42x7v3", section)
        for word in ("非公式ファン", "ロゴ", "マスコット", "右下", "内容と合って"):
            self.assertIn(word, section)

    def test_insights_template_header(self):
        header = read(BASE, "insights", "weekly_template.csv").splitlines()[0]
        self.assertEqual(header, "week_start,x_posts,x_impressions,x_top_post_url,"
                                 "youtube_video_url,youtube_views,youtube_watch_hours,subscribers,notes")


if __name__ == "__main__":
    unittest.main()
