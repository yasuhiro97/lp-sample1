#!/usr/bin/env python3
"""X（旧Twitter）の投稿文を作り、文字数を確認する。投稿は手動で行う（ログイン操作はしない）。

使い方:
    python3 x_post.py --headline "見出し" --opinion "感想" --url https://... [--unconfirmed]

文字数の数え方（全角2・半角1・URL23・上限280）は、公式ヘルプで最新の内容を確認すること。
"""

import argparse
import re
import sys
import unicodedata

LIMIT = 280
URL_WEIGHT = 23
URL_RE = re.compile(r"https?://\S+")


class PostTooLong(ValueError):
    pass


def _char_weight(ch):
    if unicodedata.east_asian_width(ch) in ("W", "F") or 0x1F300 <= ord(ch) <= 0x1FAFF:
        return 2
    return 1


def weighted_length(text):
    """全角・かな・漢字・絵文字は2、半角は1、URLは1つにつき23として数える。"""
    urls = URL_RE.findall(text)
    rest = URL_RE.sub("", text)
    return URL_WEIGHT * len(urls) + sum(_char_weight(ch) for ch in rest)


def build_post(headline, opinion, source_url, status="confirmed", hashtags=()):
    if status not in ("confirmed", "unconfirmed"):
        raise ValueError("status は confirmed か unconfirmed にしてください")
    if not source_url.startswith("https://"):
        raise ValueError("出典リンクは https:// で始まる必要があります")
    prefix = "【未確認】" if status == "unconfirmed" else ""
    post = f"{prefix}{headline}\n{opinion}\n出典：{source_url}"
    if hashtags:
        post += "\n" + " ".join(hashtags)
    n = weighted_length(post)
    if n > LIMIT:
        raise PostTooLong(f"{n}文字（上限{LIMIT}）です。{n - LIMIT}文字ぶん減らしてください")
    return post


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--headline", required=True)
    p.add_argument("--opinion", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--unconfirmed", action="store_true")
    p.add_argument("--hashtag", action="append", default=[])
    a = p.parse_args(argv)
    try:
        post = build_post(a.headline, a.opinion, a.url,
                          "unconfirmed" if a.unconfirmed else "confirmed", tuple(a.hashtag))
    except ValueError as e:
        sys.exit(str(e))
    print(post)
    print(f"\n（{weighted_length(post)}/{LIMIT}）")


if __name__ == "__main__":
    main()
