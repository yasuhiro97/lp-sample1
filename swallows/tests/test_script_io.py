import os
import tempfile
import unittest

from script_io import Scene, ScriptError, load_script

HEADER = "video_id,scene,duration,kind,headline,body,status,source_name,source_url\n"


def write_csv(text, bom=False):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8-sig" if bom else "utf-8")
    f.write(text)
    f.close()
    return f.name


class LoadScriptTest(unittest.TestCase):
    def load(self, body, **kw):
        path = write_csv(HEADER + body, **kw)
        self.addCleanup(os.unlink, path)
        return load_script(path)

    def test_load_groups_and_sorts_scenes(self):
        result = self.load(
            "w01,2,3,opinion,感想,ここが良い,,,\n"
            "w01,1,2,title,今週のまとめ,,,,\n"
            "w02,1,2,title,別の動画,,,,\n"
        )
        self.assertEqual(list(result), ["w01", "w02"])
        self.assertEqual([s.scene for s in result["w01"]], [1, 2])
        self.assertIsInstance(result["w01"][0], Scene)

    def test_news_without_source_url_raises_with_row_number(self):
        with self.assertRaisesRegex(ScriptError, "3行目"):
            self.load(
                "w01,1,2,title,まとめ,,,,\n"
                "w01,2,3,news,見出し,要点,confirmed,スポーツ紙,\n"
            )

    def test_news_with_http_url_raises(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,news,見出し,要点,confirmed,媒体,http://example.com/a\n")

    def test_news_without_source_name_raises(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,news,見出し,要点,confirmed,,https://example.com/a\n")

    def test_unconfirmed_status_kept(self):
        s = self.load("w01,1,3,news,見出し,要点,unconfirmed,媒体,https://example.com/a\n")["w01"][0]
        self.assertEqual(s.status, "unconfirmed")

    def test_empty_status_defaults_to_confirmed(self):
        s = self.load("w01,1,3,news,見出し,要点,,媒体,https://example.com/a\n")["w01"][0]
        self.assertEqual(s.status, "confirmed")

    def test_bad_status_raises(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,news,見出し,要点,maybe,媒体,https://example.com/a\n")

    def test_bad_duration_raises(self):
        for bad in ("", "0", "abc", "-1"):
            with self.subTest(duration=bad):
                with self.assertRaises(ScriptError):
                    self.load(f"w01,1,{bad},title,まとめ,,,,\n")

    def test_bad_kind_and_scene_raise(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,video,まとめ,,,,\n")
        with self.assertRaises(ScriptError):
            self.load("w01,x,3,title,まとめ,,,,\n")

    def test_empty_headline_raises(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,title,,,,,\n")

    def test_bom_blank_lines_and_backslash_n(self):
        result = self.load("\nw01,1,2,title,一行目\\n二行目,,,,\n\n", bom=True)
        self.assertEqual(result["w01"][0].headline, "一行目\n二行目")

    def test_opinion_requires_body(self):
        with self.assertRaises(ScriptError):
            self.load("w01,1,3,opinion,感想,,,,\n")


if __name__ == "__main__":
    unittest.main()
