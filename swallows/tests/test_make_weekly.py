import json
import os
import shutil
import subprocess
import tempfile
import unittest

import make_weekly as mw
from script_io import Scene, load_script

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scene(n, kind="news", status="confirmed", headline="見出し", body="本文", dur=2.0):
    news = kind == "news"
    return Scene("t01", n, dur, kind, headline, body, status,
                 "媒体A" if news else "", "https://example.com/a" if news else "")


class LayoutTextTest(unittest.TestCase):
    def test_short_text_keeps_size(self):
        self.assertEqual(mw.layout_text("短い", 72, 1600), (72, ["短い"]))

    def test_long_headline_shrinks_and_fits(self):
        text = "あ" * 120
        size, lines = mw.layout_text(text, 72, 1600)
        self.assertLess(size, 72)
        self.assertLessEqual(len(lines), mw.MAX_LINES)
        for line in lines:
            self.assertLessEqual(mw.text_width(line, size), 1600)
        self.assertEqual("".join(lines), text)

    def test_ascii_text_is_wrapped(self):
        size, lines = mw.layout_text("a" * 200, 72, 1600)
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(mw.text_width(line, size), 1600)

    def test_impossible_text_raises(self):
        with self.assertRaises(ValueError):
            mw.layout_text("あ" * 2000, 72, 1600)

    def test_existing_newlines_kept(self):
        _, lines = mw.layout_text("一行目\n二行目", 72, 1600)
        self.assertEqual(lines, ["一行目", "二行目"])


class SceneFiltersTest(unittest.TestCase):
    def filters(self, s):
        with tempfile.TemporaryDirectory() as d:
            mw.scene_filters(s, 1, d)
            texts = []
            for name in os.listdir(d):
                with open(os.path.join(d, name), encoding="utf-8") as f:
                    texts.append(f.read())
            return texts

    def test_unofficial_label_on_every_kind(self):
        for kind in mw.KINDS:
            with self.subTest(kind=kind):
                self.assertIn(mw.UNOFFICIAL_LABEL, self.filters(scene(1, kind=kind)))

    def test_unconfirmed_label_only_when_unconfirmed(self):
        self.assertIn(mw.UNCONFIRMED_LABEL, self.filters(scene(1, status="unconfirmed")))
        self.assertNotIn(mw.UNCONFIRMED_LABEL, self.filters(scene(1)))

    def test_source_line_on_news_only(self):
        self.assertTrue(any("出典：媒体A" in t for t in self.filters(scene(1))))
        self.assertFalse(any("出典" in t for t in self.filters(scene(1, kind="opinion"))))


class CliAndEscapeTest(unittest.TestCase):
    def test_too_long_text_exits_with_message_not_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "long.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("video_id,scene,duration,kind,headline,body,status,source_name,source_url\n")
                f.write("x01,1,2,title," + "あ" * 2000 + ",,,,\n")
            with self.assertRaises(SystemExit) as cm:
                mw.main([path, "x01"])
        self.assertIn("収まりません", str(cm.exception))

    def test_drawtext_does_not_expand_percent_sequences(self):
        self.assertIn("expansion=none", mw.drawtext("/tmp/a.txt", 40, 0, 0, "white"))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg がありません")
class BuildVideoSmokeTest(unittest.TestCase):
    def test_build_video_is_1920x1080_and_right_length(self):
        scenes = [scene(1, kind="title", headline="まとめ"),
                  scene(2, status="unconfirmed"),
                  scene(3, kind="opinion")]
        with tempfile.TemporaryDirectory() as out:
            path = mw.build_video("t01", scenes, out)
            info = json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-show_entries", "format=duration",
                 "-of", "json", path], capture_output=True, text=True, check=True).stdout)
        self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (1920, 1080))
        self.assertAlmostEqual(float(info["format"]["duration"]), 6.0, delta=0.3)

    def test_bgm_replaces_silent_audio_and_keeps_length(self):
        with tempfile.TemporaryDirectory() as d:
            bgm = os.path.join(d, "tone.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=1", bgm], check=True)
            path = mw.build_video("t01", [scene(1, kind="title"), scene(2, kind="outro")], d, bgm=bgm)
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-show_entries", "stream=codec_type", "-of", "json", path],
                capture_output=True, text=True, check=True).stdout
        info = json.loads(out)
        self.assertAlmostEqual(float(info["format"]["duration"]), 4.0, delta=0.3)
        self.assertIn("audio", [s["codec_type"] for s in info["streams"]])

    def test_sample_script_builds(self):
        scenes = load_script(os.path.join(BASE, "scripts", "sample_week.csv"))["w01"]
        with tempfile.TemporaryDirectory() as out:
            self.assertTrue(os.path.exists(mw.build_video("w01", scenes, out)))


if __name__ == "__main__":
    unittest.main()
