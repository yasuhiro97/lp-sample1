#!/usr/bin/env python3
"""YouTubeの概要欄を台本CSVから作る。

使い方:
    python3 description.py scripts/sample_week.csv w01
"""

import sys

from script_io import load_script

DISCLAIMER = "このチャンネルは東京ヤクルトスワローズの非公式ファンチャンネルです。球団・NPBとは関係ありません。"
UNCONFIRMED_NOTICE = "※未確認の情報を含みます。確定した情報ではありません。"
NOT_A_REPOST = "※要点は自分の言葉でまとめています。記事の転載ではありません。"


def build_description(scenes):
    lines = [DISCLAIMER, ""]
    sources, seen = [], set()
    for s in scenes:
        if s.kind == "news" and s.source_url not in seen:
            seen.add(s.source_url)
            sources.append(f"・{s.source_name} {s.source_url}")
    if sources:
        lines += ["【出典】", *sources, ""]
    if any(s.status == "unconfirmed" for s in scenes):
        lines.append(UNCONFIRMED_NOTICE)
    lines.append(NOT_A_REPOST)
    return "\n".join(lines) + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    videos = load_script(sys.argv[1])
    if sys.argv[2] not in videos:
        sys.exit(f"video_id {sys.argv[2]} が台本にありません（{', '.join(videos)}）")
    print(build_description(videos[sys.argv[2]]), end="")


if __name__ == "__main__":
    main()
