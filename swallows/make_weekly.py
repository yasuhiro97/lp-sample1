#!/usr/bin/env python3
"""台本CSVから、横型（1920x1080）の「今週のまとめ」動画を作る。

使い方:
    python3 make_weekly.py scripts/sample_week.csv            # CSV内の全動画
    python3 make_weekly.py scripts/sample_week.csv w01        # 指定したIDだけ
    python3 make_weekly.py scripts/sample_week.csv w01 --bgm bgm.mp3

必要なもの: Python 3.8以上、ffmpeg。BGMは自分で用意し、利用条件を必ず確認すること（同梱しない）。
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

from script_io import KINDS, ScriptError, load_script

BASE = os.path.dirname(os.path.abspath(__file__))

W, H = 1920, 1080
FPS = 30
FONT = os.path.join(BASE, "..", "sns-video", "fonts", "MPLUSRounded1c-Bold.ttf")
UNOFFICIAL_LABEL = "非公式ファン"
UNCONFIRMED_LABEL = "未確認"
MARGIN = 120
MAX_LINES = 4
MIN_SIZE = 24
BGM_VOLUME = 0.15

TEXT_COLOR = "0x1F2A44"
LABEL_BOX = "0x1F2A44@0.85"
UNCONFIRMED_BOX = "0xC0392B@0.9"
SUB_COLOR = "0x4A5568"
BG = {"title": "#EAF1FB", "news": "#F7F9FC", "opinion": "#EAF6EC", "outro": "#EAF1FB"}


def text_width(line, size):
    """文字幅の概算（全角1文字=1em、半角=0.6em）。"""
    return sum(size * (0.6 if ord(ch) < 0x2E80 else 1.0) for ch in line)


def _wrap(paragraph, size, max_w):
    lines, cur = [], ""
    for ch in paragraph:
        if cur and text_width(cur + ch, size) > max_w:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    lines.append(cur)
    return lines


def layout_text(text, base_size, max_w, max_lines=MAX_LINES):
    """max_w に収まるよう折り返す。行数が max_lines を超える間は文字を2ずつ小さくする。

    戻り値は (文字サイズ, 行のリスト)。最小サイズでも収まらなければ ValueError。
    """
    size = base_size
    while size >= MIN_SIZE:
        lines = [l for p in text.split("\n") for l in _wrap(p, size, max_w)]
        if len(lines) <= max_lines:
            return size, lines
        size -= 2
    raise ValueError(f"文字が多すぎて画面に収まりません: {text[:20]}…")


def ff_escape(path):
    return path.replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


def hex_color(value):
    return "0x" + value.lstrip("#")


def drawtext(textfile, size, x, y, color, box=None, alpha=None):
    opts = [
        f"fontfile='{ff_escape(FONT)}'",
        f"textfile='{ff_escape(textfile)}'",
        f"fontsize={size}",
        f"fontcolor={color}",
        "expansion=none",
        f"x='{x}'",
        f"y='{y}'",
    ]
    if box:
        opts += ["box=1", f"boxcolor={box}", f"boxborderw={max(12, size // 3)}"]
    if alpha:
        opts.append(f"alpha='{alpha}'")
    return "drawtext=" + ":".join(opts)


def _write(workdir, name, text):
    path = os.path.join(workdir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def scene_filters(scene, index, workdir):
    """1場面のdrawtextフィルタのリストを返す（テキストは workdir にファイルとして書く）。"""
    draws = []
    # 2場面目以降は0.3秒でふわっと出す。1場面目はフックなので最初から見せる
    alpha = "min(1,t/0.3)" if index > 1 else None
    max_w = W - 2 * MARGIN

    def block(name, text, size, top, color):
        size, lines = layout_text(text, size, max_w)
        y = top
        for i, line in enumerate(lines):
            tf = _write(workdir, f"s{index}_{name}{i}.txt", line)
            draws.append(drawtext(tf, size, "(w-text_w)/2", y, color, None, alpha))
            y += int(size * 1.5)
        return y

    if scene.kind in ("title", "outro"):
        # 見出しは画面中央付近、補足はその下
        end = block("h", scene.headline, 96, H // 2 - 160, TEXT_COLOR)
        if scene.body:
            block("b", scene.body, 44, end + 30, SUB_COLOR)
    else:
        end = block("h", scene.headline, 72, MARGIN + 110, TEXT_COLOR)
        if scene.body:
            block("b", scene.body, 48, end + 40, SUB_COLOR)

    # 非公式表記（全場面・左上）
    tf = _write(workdir, f"s{index}_unofficial.txt", UNOFFICIAL_LABEL)
    draws.append(drawtext(tf, 36, MARGIN, 60, "white", LABEL_BOX))
    # 未確認表示（右上）
    if scene.status == "unconfirmed":
        tf = _write(workdir, f"s{index}_unconfirmed.txt", UNCONFIRMED_LABEL)
        w = int(text_width(UNCONFIRMED_LABEL, 36))
        draws.append(drawtext(tf, 36, W - MARGIN - w, 60, "white", UNCONFIRMED_BOX))
    # 出典（ニュースの下部。リンクは概要欄に載せる）
    if scene.kind == "news":
        src = f"出典：{scene.source_name}"
        size, lines = layout_text(src, 36, max_w, 1)
        tf = _write(workdir, f"s{index}_source.txt", lines[0])
        draws.append(drawtext(tf, size, "(w-text_w)/2", H - MARGIN - 40, SUB_COLOR, None, alpha))
    return draws


def build_scene(scene, index, workdir):
    out = os.path.join(workdir, f"scene_{index:02d}.mp4")
    draws = ",".join(scene_filters(scene, index, workdir))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c={hex_color(BG[scene.kind])}:s={W}x{H}:r={FPS}:d={scene.duration}",
        "-f", "lavfi", "-t", str(scene.duration), "-i", "anullsrc=r=44100:cl=stereo",
        "-filter_complex", f"[0:v]{draws},format=yuv420p[v]",
        "-map", "[v]", "-map", "1:a", "-t", str(scene.duration), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", out,
    ]
    subprocess.run(cmd, check=True)
    return out


def build_video(video_id, scenes, outdir, bgm=None):
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f"{video_id}.mp4")
    with tempfile.TemporaryDirectory() as workdir:
        parts = [build_scene(s, i, workdir) for i, s in enumerate(scenes, 1)]
        listfile = _write(workdir, "list.txt", "".join(f"file '{p}'\n" for p in parts))
        joined = os.path.join(workdir, "joined.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", listfile, "-c", "copy", joined], check=True)
        if bgm:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-stream_loop", "-1", "-i", bgm,
                 "-filter_complex", f"[1:a]volume={BGM_VOLUME}[a]", "-map", "0:v", "-map", "[a]",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                 "-movflags", "+faststart", out], check=True)
        else:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-c", "copy",
                            "-movflags", "+faststart", out], check=True)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("video_ids", nargs="*")
    p.add_argument("--bgm", help="BGMの音声ファイル（利用条件は自分で確認）")
    a = p.parse_args(argv)
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg が見つかりません。先にインストールしてください（Mac: brew install ffmpeg）")
    if a.bgm and not os.path.exists(a.bgm):
        sys.exit(f"BGMファイルがありません: {a.bgm}")
    try:
        videos = load_script(a.csv)
    except ScriptError as e:
        sys.exit(f"台本に問題があります: {e}")
    if a.video_ids:
        missing = [v for v in a.video_ids if v not in videos]
        if missing:
            sys.exit(f"video_id が台本にありません: {', '.join(missing)}")
        videos = {v: videos[v] for v in a.video_ids}
    outdir = os.path.join(BASE, "output")
    for vid, scenes in videos.items():
        total = sum(s.duration for s in scenes)
        print(f"作成中: {vid}（{len(scenes)}場面・{total:g}秒）")
        try:
            print(f"  → {build_video(vid, scenes, outdir, a.bgm)}")
        except ValueError as e:
            sys.exit(f"{vid}: {e}")


if __name__ == "__main__":
    main()
