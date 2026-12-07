# スワローズ非公式ファンチャンネル（X＋YouTube）

設計：`../docs/superpowers/specs/2026-12-07-swallows-fan-channel-design.md`
計画：`../docs/superpowers/plans/2026-12-07-swallows-fan-channel.md`

- X：毎日、ニュースの要点（出典つき）＋一言感想
- YouTube：週1本の「今週のまとめ」（字幕スライド、声なしで開始）
- アカウントの作成、名前の決定、収益化の条件の確認は**あなた**が行う（`PROFILE.md`、`MONETIZE.md`）

## 守ること

- 「非公式ファン」と分かるようにする。球団のロゴ・公式写真・マスコットの名前は使わない
- 試合の映像・音声、記事の文章・写真は使わない。要点は自分の言葉で書き、**出典（媒体名とhttpsのリンク）を必ず付ける**
- 確認できていない話は `unconfirmed`（画面・概要欄・投稿に「未確認」と出る）。断定しない
- 選手への誹謗中傷・私生活の詮索はしない。感想は意見と分かる書き方にする
- 宣伝やアフィリエイトを入れるときは「PR」と明記する
- X・YouTubeへのログインによる自動操作や、スクレイピングはしない。投稿は手動。情報集めはWeb検索と公式サイトの閲覧だけ
- 実績の数字は手入力で `insights/weekly_template.csv` をコピーして使う（自動取得はしない）

## 週のスケジュール（曜日は都合に合わせて変えてよい）

| 曜日 | やること |
|---|---|
| 月〜金 | ニュースを探す → `x_post.py` で投稿文を作る → 手動で投稿（1〜3投稿） |
| 試合のあと | 感想を1〜2投稿（映像・音声は使わない） |
| 土 | その週で反応の良かった話題を `insights/` に記録し、台本CSVを書く |
| 日 | 動画を作って目で確認 → 概要欄を作って投稿 |

## ニュースの集め方

1. Web検索や球団・NPB・新聞社の公式サイトで、その日の話題を探す
2. できれば複数の媒体で確認する。1つの媒体だけ、または噂は `unconfirmed`
3. 記事の文章は写さず、要点を自分の言葉で書く。出典の媒体名とリンクを控える

## 使い方

```bash
cd swallows
python3 -m unittest discover -s tests -v                       # テスト
python3 make_weekly.py scripts/sample_week.csv w01             # 動画 → output/w01.mp4
python3 make_weekly.py scripts/sample_week.csv w01 --bgm 曲.mp3  # BGMつき（利用条件は自分で確認）
python3 description.py scripts/sample_week.csv w01             # YouTube概要欄
python3 x_post.py --headline "見出し" --opinion "感想" --url https://… [--unconfirmed]
```

台本CSVの列：`video_id,scene,duration,kind,headline,body,status,source_name,source_url`
（`kind` は `title|news|opinion|outro`、`status` は `confirmed|unconfirmed`。`scripts/sample_week.csv` はダミーです。実在のニュースではありません）

ffmpeg が必要です（Mac：`brew install ffmpeg`）。

## 投稿前チェックリスト

- [ ] 「非公式」と分かる（動画には自動で入る）
- [ ] 出典の媒体名とリンクがある
- [ ] 未確認の話は「未確認」になっている
- [ ] 記事の文章・写真、試合の映像・音声を使っていない
- [ ] 誹謗中傷や私生活の詮索がない。感想は意見と分かる
- [ ] Xの文字数は `x_post.py` の数え方で収まっている（数え方は**Xの公式ヘルプで最新を確認**）
- [ ] 宣伝・アフィリエイトには「PR」を付けた
