"""台本CSVを読み込み、検証する。

列: video_id,scene,duration,kind,headline,body,status,source_name,source_url
"""

import csv
from dataclasses import dataclass

KINDS = ("title", "news", "opinion", "outro")
STATUSES = ("confirmed", "unconfirmed")


class ScriptError(ValueError):
    """台本の内容に問題があるとき。メッセージに行番号（ヘッダーを1行目）を含める。"""


@dataclass(frozen=True)
class Scene:
    video_id: str
    scene: int
    duration: float
    kind: str
    headline: str
    body: str
    status: str
    source_name: str
    source_url: str


def _text(row, key):
    return (row.get(key) or "").strip().replace("\\n", "\n")


def _parse_row(row, line_no):
    def fail(msg):
        raise ScriptError(f"{line_no}行目: {msg}")

    video_id = _text(row, "video_id")
    if not video_id:
        fail("video_id が空です")
    try:
        scene = int(_text(row, "scene"))
    except ValueError:
        fail("scene は整数で書いてください")
    try:
        duration = float(_text(row, "duration"))
    except ValueError:
        fail("duration は数字（秒）で書いてください")
    if duration <= 0:
        fail("duration は0より大きくしてください")
    kind = _text(row, "kind")
    if kind not in KINDS:
        fail(f"kind は {'/'.join(KINDS)} のどれかにしてください")
    headline = _text(row, "headline")
    if not headline:
        fail("headline が空です")
    body = _text(row, "body")
    status = _text(row, "status") or "confirmed"
    if status not in STATUSES:
        fail(f"status は {'/'.join(STATUSES)} のどれかにしてください")
    source_name = _text(row, "source_name")
    source_url = _text(row, "source_url")
    if kind == "news":
        if not source_name:
            fail("ニュースの場面には出典の媒体名（source_name）が必要です")
        if not source_url.startswith("https://"):
            fail("ニュースの場面には https:// で始まる出典リンク（source_url）が必要です")
    if kind == "opinion" and not body:
        fail("感想の場面には body が必要です")
    return Scene(video_id, scene, duration, kind, headline, body, status, source_name, source_url)


def load_script(path):
    """video_id ごとに、scene 昇順の Scene のリストを返す。"""
    videos = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            line_no = reader.line_num
            if not any((v or "").strip() for v in row.values() if isinstance(v, str)):
                continue
            s = _parse_row(row, line_no)
            videos.setdefault(s.video_id, []).append(s)
    return {vid: sorted(scenes, key=lambda s: s.scene) for vid, scenes in videos.items()}
