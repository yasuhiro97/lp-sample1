# スワローズ非公式ファンチャンネル 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** X（毎日）と YouTube（週1の横型まとめ動画）を、出典明記・非公式表記つきで無理なく回すための台本検証・動画作成・概要欄／X投稿の下書き生成と、運用ドキュメントを作る。

**Architecture:** 新しいディレクトリ `swallows/` に、Python標準ライブラリだけの小さなモジュールを置く（既存の `sns-video/make_video.py` は触らない。縦型・PR表記・配信画面イメージ前提で、別物のため）。台本CSVを `script_io.py` が検証し、`make_weekly.py`（ffmpeg）が横型動画に、`description.py` が概要欄に、`x_post.py` がX投稿文にする。フォントは `sns-video/fonts/` を再利用する。

**Tech Stack:** Python 3.8以上（標準ライブラリのみ、テストは `unittest`）、ffmpeg／ffprobe。

**Spec:** `docs/superpowers/specs/2026-12-07-swallows-fan-channel-design.md`

## Global Constraints

- 名前・プロフィール・動画に「非公式ファン」と分かる表記を入れる。球団ロゴ・公式写真・公式と紛らわしい名前（例：マスコットの名前）は使わない
- 試合の映像・音声、記事の文章・写真は使わない。ニュースの場面には**出典（媒体名とhttpsのリンク）が必須**
- 未確認の話は「未確認」と画面・投稿に出す。断定しない
- 宣伝やアフィリエイトを入れる場合は「PR」と明記する
- X・YouTubeへのログインによる自動操作とスクレイピングはしない。投稿は手動か公式の仕組みのみ。情報収集は Web 検索と公式サイトの閲覧
- 追加ライブラリなし（Python標準＋ffmpeg）。APIキー・パスワードをファイルに書かない
- 出力（`swallows/output/`）はGitに入れない
- 収益化の条件・規約・文字数の数え方などの外部の事実は、公式ページでの確認が必要と書く（確認済みと書かない）
- 実行：`cd swallows && python3 -m unittest discover -s tests -v`

## Review Focus

1. 出典なし（媒体名またはhttpsリンクが空）のニュース場面 → 台本の読み込みでエラーにする（行番号つき）
2. 未確認（`status=unconfirmed`）の場面 → 動画の画面・概要欄・X投稿の全てに「未確認」が出る
3. 長い見出し・長い媒体名・長いURL → 画面からはみ出さない（文字を縮める／行を折る。4行を超える場合はエラー）
4. X投稿の文字数：全角を2、半角を1、URLを23として数え、280を超えたらエラー。絵文字・全角半角混在でも落ちない
5. CSVの癖：BOM付き、空行、改行が `\n` の文字列、`duration` が空・0・数字以外 → 分かるエラーにする

---

### Task 1: 台本CSVの読み込みと検証

**Files:**
- Create: `swallows/script_io.py`
- Create: `swallows/scripts/sample_week.csv`（ダミー台本。実在のニュースは入れない。見出しは「（サンプル）…」、URLは `https://example.com/...`）
- Create: `swallows/tests/__init__.py`（空）
- Test: `swallows/tests/test_script_io.py`

CSV列：`video_id,scene,duration,kind,headline,body,status,source_name,source_url`
`kind` は `title|news|opinion|outro`。`status` は `confirmed|unconfirmed`（空なら `confirmed`）。

**Interfaces:**
- Produces:
  - `class ScriptError(ValueError)`：メッセージに行番号（ヘッダーを1行目として数える）を含める
  - `@dataclass(frozen=True) class Scene: video_id: str; scene: int; duration: float; kind: str; headline: str; body: str; status: str; source_name: str; source_url: str`
  - `def load_script(path: str) -> dict[str, list[Scene]]`：`video_id` ごと、`scene` 昇順。BOM付きUTF-8を読める。空行は無視。`headline`／`body` 内の文字列 `\n` は改行に変換

**検証ルール：** `kind` が4種以外、`duration` が数字でない・0以下、`scene` が整数でない、`headline` が空 → `ScriptError`。`kind=news` は `source_name` が空、または `source_url` が `https://` で始まらない場合も `ScriptError`。`kind=opinion` は `body` が空なら `ScriptError`。`status` が2種以外 → `ScriptError`。

- [ ] **Step 1: 失敗するテストを書く**（`test_script_io.py`。CSVは `tempfile` で作る）
  - `test_load_groups_and_sorts_scenes`：scene 2 → 1 の順で書いたCSVが、1 → 2 で返る
  - `test_news_without_source_url_raises_with_row_number`：`assertRaisesRegex(ScriptError, "3行目")`
  - `test_news_with_http_url_raises`（`http://` は不可）
  - `test_unconfirmed_status_kept`、`test_empty_status_defaults_to_confirmed`
  - `test_bad_duration_raises`（空・`0`・`abc` の3つを `subTest`）
  - `test_bom_blank_lines_and_backslash_n`：BOM付き・空行あり、`headline` の `\n` が改行になる
  - `test_opinion_requires_body`
- [ ] **Step 2: 実行して失敗を確認**：`cd swallows && python3 -m unittest tests.test_script_io -v` → `ModuleNotFoundError` などで FAIL
- [ ] **Step 3: `script_io.py` を実装**（`csv.DictReader` を `utf-8-sig` で開く）。あわせて `sample_week.csv` を作る（`w01`：title・news×2（うち1つは `unconfirmed`）・opinion・outro の6場面。合計は約5分にならなくてよい）
- [ ] **Step 4: 実行して全て通ることを確認**：同コマンド → PASS
- [ ] **Step 5: コミット**：`git add swallows && git commit -m "feat: 台本CSVの読み込みと検証を追加"`

---

### Task 2: X投稿文の生成と文字数チェック

**Files:**
- Create: `swallows/x_post.py`
- Test: `swallows/tests/test_x_post.py`

**Interfaces:**
- Produces:
  - `class PostTooLong(ValueError)`
  - `def weighted_length(text: str) -> int`：全角・かな・漢字・全角記号・絵文字は2、半角英数記号は1、`https?://` で始まる連続した文字列は1つにつき23。改行は1
  - `def build_post(headline: str, opinion: str, source_url: str, status: str = "confirmed", hashtags: tuple = ()) -> str`：形式は `[【未確認】]{headline}\n{opinion}\n出典：{source_url}` ＋ハッシュタグがあれば末尾に空白区切りで追加。`status` が `unconfirmed` のとき先頭に `【未確認】`。重み付き文字数が280を超えたら `PostTooLong`。`source_url` が `https://` で始まらなければ `ValueError`
- 簡単なCLI：`python3 x_post.py --headline … --opinion … --url … [--unconfirmed]` で投稿文と文字数を表示（貼り付けて手動投稿するための下書き）。**公式の文字数の数え方は変わることがあるので、README に「公式ヘルプで要確認」と書く**（Task 5）

- [ ] **Step 1: 失敗するテストを書く**
  - `test_weighted_length_japanese_is_two`：`"あ" * 140` → 280、`"abc"` → 3
  - `test_weighted_length_url_is_23`：`"https://example.com/" + "a" * 100` → 23
  - `test_mixed_and_emoji_do_not_crash`：`"燕Swallows⚾"` が整数を返す
  - `test_build_post_format`：期待する3行形式
  - `test_unconfirmed_prefix`、`test_over_limit_raises`（`opinion="あ" * 141` など）、`test_non_https_url_raises`
- [ ] **Step 2: 実行して失敗を確認**：`python3 -m unittest tests.test_x_post -v` → FAIL
- [ ] **Step 3: `x_post.py` を実装**（URLは正規表現 `https?://\S+` を23に置き換えてから数える。幅2の判定は `unicodedata.east_asian_width` が `W`／`F`、または絵文字範囲）
- [ ] **Step 4: 実行して通ることを確認** → PASS
- [ ] **Step 5: コミット**：`git add swallows && git commit -m "feat: X投稿文の生成と文字数チェックを追加"`

---

### Task 3: YouTube概要欄の生成

**Files:**
- Create: `swallows/description.py`
- Test: `swallows/tests/test_description.py`

**Interfaces:**
- Consumes: `script_io.Scene`、`script_io.load_script`
- Produces:
  - `DISCLAIMER = "このチャンネルは東京ヤクルトスワローズの非公式ファンチャンネルです。球団・NPBとは関係ありません。"`
  - `def build_description(scenes: list[Scene]) -> str`：1行目に `DISCLAIMER`。`kind=news` の場面から「出典」一覧を `・{source_name} {source_url}` 形式で、同じURLは1回だけ、台本の順に並べる。`unconfirmed` の場面が1つでもあれば「※未確認の情報を含みます。確定した情報ではありません。」の1行を足す。「※要点は自分の言葉でまとめています。記事の転載ではありません。」を最後に置く
- CLI：`python3 description.py scripts/sample_week.csv w01` で標準出力へ

- [ ] **Step 1: 失敗するテストを書く**
  - `test_starts_with_disclaimer`
  - `test_sources_listed_once_in_order`：同じURLの2場面が1行になる
  - `test_unconfirmed_notice_only_when_present`
  - `test_no_news_scenes_has_no_source_section`（`出典` の語が出ない）
- [ ] **Step 2: 実行して失敗を確認** → FAIL
- [ ] **Step 3: 実装**
- [ ] **Step 4: 通ることを確認** → PASS
- [ ] **Step 5: コミット**：`git commit -m "feat: YouTube概要欄の生成を追加"`

---

### Task 4: 横型まとめ動画の作成

**Files:**
- Create: `swallows/make_weekly.py`
- Create: `swallows/.gitignore`（`output/` の1行）
- Test: `swallows/tests/test_make_weekly.py`

**Interfaces:**
- Consumes: `script_io.Scene`、`script_io.load_script`
- Produces:
  - 定数：`W, H = 1920, 1080`、`FPS = 30`、`FONT`（`../sns-video/fonts/MPLUSRounded1c-Bold.ttf`）、`UNOFFICIAL_LABEL = "非公式ファン"`、`UNCONFIRMED_LABEL = "未確認"`、`MARGIN = 120`、`MAX_LINES = 4`
  - `def layout_text(text: str, base_size: int, max_w: int, max_lines: int = MAX_LINES) -> tuple[int, list[str]]`：全角を1em、半角を0.6emとして幅を概算し、`max_w` に収まるよう文字を折り返す。折り返した行数が `max_lines` を超える間は文字サイズを2ずつ小さくし、最小サイズ（24）でも超える場合は `ValueError`。元の改行は維持する
  - `def build_scene(scene: Scene, index: int, workdir: str) -> str`：1場面のmp4（無音のAAC付き）を作って返す。全場面の左上に `UNOFFICIAL_LABEL`。`kind=news` は下部に `出典：{source_name}`（URLは画面に出さない。概要欄へ）。`status=unconfirmed` は右上に `UNCONFIRMED_LABEL`。`title`／`outro` は中央に見出し、`news` は見出し＋本文、`opinion` は見出し＋本文を色違いの背景にする（色は定数で決める）。テキストは `textfile=` で渡す（既存 `sns-video/make_video.py` の `drawtext`／`ff_escape` と同じ方式）
  - `def build_video(video_id: str, scenes: list[Scene], outdir: str, bgm: str | None = None) -> str`：場面を連結して `{outdir}/{video_id}.mp4` を返す。`bgm` があれば音量0.15でループして混ぜる（**権利フリーかどうかは利用者が確認する**。同梱しない）
  - CLI：`python3 make_weekly.py scripts/sample_week.csv [video_id ...] [--bgm path]`。`ffmpeg` がなければ分かるメッセージで終了

- [ ] **Step 1: 失敗するテストを書く**
  - `test_layout_text_fits_and_keeps_size_when_short`：`layout_text("短い", 72, 1600)` → `(72, ["短い"])`
  - `test_layout_text_shrinks_for_long_headline`：長い見出しで、返るサイズが72未満かつ各行の概算幅が `max_w` 以下
  - `test_layout_text_wraps_ascii_url_like_text`：半角の長い文字列も折り返される
  - `test_layout_text_raises_when_impossible`：極端に長い文字列で `ValueError`
  - `test_build_video_smoke`（`shutil.which("ffmpeg")` がなければ `skipTest`）：サンプルの2場面（news の `unconfirmed` を含む）から動画を作り、`ffprobe -v error -show_entries stream=width,height,duration -of json` で 1920×1080、長さが場面の合計±0.3秒以内
  - `test_unconfirmed_label_in_drawtext`：`build_scene` が使うフィルタ文字列を返す内部関数 `scene_filters(scene, index, workdir) -> list[str]` をテストし、`unconfirmed` のときだけ `UNCONFIRMED_LABEL` のテキストファイルが作られる（`kind=news` で `confirmed` の場合は作られない）。→ この関数も Produces に含める
- [ ] **Step 2: 実行して失敗を確認**：`python3 -m unittest tests.test_make_weekly -v` → FAIL
- [ ] **Step 3: 実装**（`color` の lavfi 入力に `drawtext` を重ねる。2シーン目以降は0.3秒のフェードイン。最初の場面は最初のフレームから表示）
- [ ] **Step 4: 通ることを確認** → PASS。さらに `python3 make_weekly.py scripts/sample_week.csv w01` を実行し、`output/w01.mp4` の1枚目・出典つき場面・未確認つき場面を `ffmpeg -ss … -frames:v 1` で画像にして**目で確認**する（はみ出し・重なりがないこと）
- [ ] **Step 5: コミット**：`git add swallows && git commit -m "feat: 横型まとめ動画の作成を追加"`

---

### Task 5: 運用ドキュメントと既存ファイルへの案内

**Files:**
- Create: `swallows/README.md`
- Create: `swallows/PROFILE.md`
- Create: `swallows/MONETIZE.md`
- Create: `swallows/insights/weekly_template.csv`
- Modify: `CLAUDE.md`（「このリポジトリについて」の箇条書きに、`swallows/README.md` への1行を足す。既存の記述は変えない）
- Test: `swallows/tests/test_docs.py`

**内容：**
- `README.md`：①週のスケジュール表（月〜金：Xでニュース＋感想／試合後：感想／土：その週の反応を `insights` に記録し、台本を書く／日：動画を作って確認・投稿。※曜日はあなたの都合で変えてよい）②ニュース収集の手順（Web検索と公式サイトの閲覧のみ。複数の媒体で確認、確認できなければ `unconfirmed`、記事の文章は写さず自分の言葉で）③各コマンドの使い方（台本検証・動画・概要欄・X投稿文）④投稿前チェックリスト（非公式表記、出典、未確認の扱い、誹謗中傷なし、写真・映像なし、X文字数は公式ヘルプで要確認）
- `PROFILE.md`：チャンネル名の候補（`## 案1`〜`## 案3`、各案に名前・プロフィール文）。**全ての案に「非公式」を含める**。マスコットの名前や球団ロゴを連想させる要素は入れない。球団名を名前に入れてよいかは、**利用者が各プラットフォームの規約と商標の扱いを確認する**と書く。アカウント作成はユーザーが行う
- `MONETIZE.md`：収益化の確認表（項目：YouTubeパートナープログラムの条件／アフィリエイトの対象（書籍・グッズ）と規約／球団グッズ・チケットの可否／Xの収益分配。各項目に「確認する公式ページ」「確認した日」「結果」の空欄）。数字は書かない（最新の公式ページで確認）
- `insights/weekly_template.csv`：`week_start,x_posts,x_impressions,x_top_post_url,youtube_video_url,youtube_views,youtube_watch_hours,subscribers,notes`（手入力用。ログインによる自動取得はしない、とREADMEに書く）

- [ ] **Step 1: 失敗するテストを書く**（`test_docs.py`）
  - `test_every_profile_candidate_says_unofficial`：`PROFILE.md` を `## 案` の見出しで分割し、各セクションに「非公式」が含まれる。案が3つあること
  - `test_monetize_has_no_hardcoded_thresholds`：`MONETIZE.md` に `4000` と `1000` の数字（登録者・視聴時間の条件の書き写し）が含まれない
  - `test_readme_mentions_all_commands`：`README.md` に `make_weekly.py`、`description.py`、`x_post.py`、`unittest` が含まれる
  - `test_claude_md_points_to_swallows`：ルートの `CLAUDE.md` に `swallows/README.md` が含まれる
- [ ] **Step 2: 実行して失敗を確認**：`python3 -m unittest tests.test_docs -v` → FAIL
- [ ] **Step 3: 上の内容でドキュメントを書く**
- [ ] **Step 4: 全テストを実行**：`python3 -m unittest discover -s tests -v` → 全て PASS（ffmpegがなければスモークテストだけ skip）
- [ ] **Step 5: コミットしてプッシュ**：`git add -A && git commit -m "docs: 非公式ファンチャンネルの運用手順を追加" && git push`

---

## 自己点検

- **スペックとの対応**：X毎日運用・YouTube週1（Task 4・5）／出典必須・未確認表示・非公式表記（Task 1・3・4）／収益の道筋（Task 5 の `MONETIZE.md`）／ユーザーの作業（アカウント作成・名前決定・規約確認は Task 5 で明記）／横型動画への拡張（Task 4）／声なしで開始（Task 4：BGMは任意、読み上げなし）。
- **型の一貫性**：`Scene` のフィールド名は Task 1 で定義し、Task 3・4 はそれを使う。`weighted_length`／`build_post` は Task 2 のみで完結。
- **範囲**：計画の長さは仕様の約2倍で、コード本体は書かず、署名・テスト名・数値だけにした。
