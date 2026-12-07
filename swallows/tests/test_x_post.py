import unittest

from x_post import PostTooLong, build_post, weighted_length


class WeightedLengthTest(unittest.TestCase):
    def test_japanese_is_two_ascii_is_one(self):
        self.assertEqual(weighted_length("あ" * 140), 280)
        self.assertEqual(weighted_length("abc"), 3)

    def test_url_is_23(self):
        self.assertEqual(weighted_length("https://example.com/" + "a" * 100), 23)
        self.assertEqual(weighted_length("本文 https://example.com/x"), 2 * 2 + 1 + 23)

    def test_mixed_and_emoji_do_not_crash(self):
        self.assertIsInstance(weighted_length("燕Swallows⚾"), int)
        self.assertEqual(weighted_length("⚾"), 2)

    def test_newline_is_one(self):
        self.assertEqual(weighted_length("a\nb"), 3)


class BuildPostTest(unittest.TestCase):
    URL = "https://example.com/a"

    def test_format(self):
        self.assertEqual(
            build_post("見出し", "感想です", self.URL),
            f"見出し\n感想です\n出典：{self.URL}",
        )

    def test_unconfirmed_prefix(self):
        post = build_post("見出し", "感想", self.URL, status="unconfirmed")
        self.assertTrue(post.startswith("【未確認】見出し"))

    def test_hashtags_appended(self):
        post = build_post("見出し", "感想", self.URL, hashtags=("#swallows", "#燕"))
        self.assertTrue(post.endswith("\n#swallows #燕"))

    def test_over_limit_raises(self):
        with self.assertRaises(PostTooLong):
            build_post("見出し", "あ" * 141, self.URL)

    def test_exactly_at_limit_passes(self):
        # 見出し(6)+改行(1)+感想+改行(1)+"出典："(6)+URL(23)=280 → 感想=243→ 全角121字+半角1字
        opinion = "あ" * 121 + "a"
        self.assertEqual(weighted_length(build_post("見出し", opinion, self.URL)), 280)

    def test_non_https_url_raises(self):
        with self.assertRaises(ValueError):
            build_post("見出し", "感想", "http://example.com/a")

    def test_bad_status_raises(self):
        with self.assertRaises(ValueError):
            build_post("見出し", "感想", self.URL, status="maybe")


if __name__ == "__main__":
    unittest.main()
