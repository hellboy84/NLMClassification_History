# NLM Classification History

Unofficial git history of the English text of the NLM Classification
schedules (QS–QZ, W–WZ), one commit per edition, so that any two editions can
be compared. It now holds the 2016 edition and the 2026 Winter Edition. The
text is NLM's; it is stored one element per row (caption, notes, Table G, …),
with a few notational differences normalized (listed in Japanese under
「元データとの違い」). Not affiliated with or endorsed by the U.S. National
Library of Medicine; the authoritative NLM Classification is at
<https://classification.nlm.nih.gov/>. Courtesy of the U.S. National Library
of Medicine.

医学分野の代表的な分類法である米国国立医学図書館分類法（National Library of Medicine Classification，NLMC）の本表（QS–QZ，W–WZ）の英語原文を，版ごとに1コミットとして記録したリポジトリ。任意の2つの版の違いを git で確かめられる。現在は2016年版と2026年冬版を収録している。非公式のもので，NLM とは関係がない。正式な NLMC は <https://classification.nlm.nih.gov/> を参照のこと。

| タグ | 版 | 公開 |
|---|---|---|
| `2016-base` | 2016年版 | 2016年5月 |
| `2026-winter` | 2026年冬版（2026 Winter Edition） | 2026年1月 |

## 経緯

NLMC の[日本語翻訳版](https://kw.maruzen.co.jp/nfc/featurePage.html?requestUrl=nlmc2016_jp/)は，英語版(原版)の2016年版をもとにしている。本家 NLMC はその後も改訂を続けているが，翻訳は2016年以降行われていないので，それらの変更は日本語版には反映されていない。2026年の段階では2026年冬版（2026年1月公開）が本家の最新版で，[2016年版と比べると本表だけでも2,000以上の変更が行われていることが報告されている](https://doi.org/10.6084/m9.figshare.32908997)。今後も広がり続けるこのギャップに対してなにかできないかと思っていた。

そんな折，2026年11月1日に，「[日本の全法令を git の履歴にしてみた](https://zenn.dev/koheiwada/articles/houritsu-japanese-laws-as-git)」という投稿が話題になっていた（[リポジトリはこちら](https://github.com/Kohei-Wada/houritsu)）。これを見て，これでいいじゃん，と思い，似たようなことを NLMC についてやってみたのがこのリポジトリである。

日本では現行の2016年版と，その後の版とを比較できるように，まずは2026年冬版の本表をコミットした。なお英語版を収録しており，日本語版は収録していない(日本語版の権利は日本医学図書館協会にある？と思われるので)。(2026年11月)

## 2016年版と2026年冬版の差を見る

- 全35表の差: <https://github.com/hellboy84/NLMClassification_History/commit/2026-winter>
  - 表ごとに見るには，左のファイル一覧（表示されていなければメニューから開く）で表をクリックする。大きな表は「Load diff」を押すと表示される。
- 各表のファイル（`schedules/` の下，例: [`schedules/WA.tsv`](schedules/WA.tsv)）を開くと，最新の版が表の形で表示される。「History」からその表の版ごとの変更をたどれる。

## データの構成

`schedules/<表の記号>.tsv` に1表1ファイル（`QS.tsv` … `WZ.tsv`）。UTF-8，タブ区切りで，1行目は列名（`number`，`element`，`en`）。

1つの分類記号の情報（キャプション，注記，Table G など）を要素ごとに別の行に分けた縦持ちの形にしている。注記の1段落が変われば，diff でもその1行だけが変わる。`number` と `element` の組でファイル内の行が1つに決まり，行は原版の表の順に並んでいる。

| number | element | en |
|---|---|---|
| WA | schedule | Public Health |
| WA 1-106 | range | Reference Works. General Works |
| WA 1 | caption | Organizations. Societies (General or not elsewhere classified) |
| WA 1 | cutter | (Cutter from name of organization or society) |
| WA 1 | table_g | Table G |
| WA 1 | usage | Monographs and Serials |
| WA 1 | note1 | Includes membership lists and administrative reports … |

| element | 内容 |
|---|---|
| `schedule`，`schedule.note1` … | 表の名前，表の冒頭の注記 |
| `range`，`range.note1` … | 範囲の見出し（`number` は範囲），その注記 |
| `subheading`，`subheading.note1` … | 記号のない見出し（`number` はその下の記号の範囲。2016年版のみ），その注記 |
| `caption` | 分類記号のキャプション |
| `cutter` | 「(Cutter from …)」の指示 |
| `table_g` | `Table G` または `Not Table G` |
| `usage` | `Monographs and Serials` または `Serials and serial analytics only` |
| `note1` … | 注記（1段落1行） |

フィールドの中にタブ，改行，二重引用符は含まないので，表計算ソフト，R，Python，DuckDB などでそのまま読める。

## 元データとの違い

文言は NLM の表示のまま（NLM 側の誤字なども直していない）。形式は次の点を変えている。

- キャプション末尾の「(Table G)」「(Cutter from …)」などは別の行に分けた。
- Table G と用途の表示は，版による書き方の違い（2016年版は "(Table G)" "(Used for both monographs and serials)"，現行サイトは "(Table-G)" "(Monographs and Serials)"）が差に出ないよう，決まった値（`Table G`，`Monographs and Serials` など）で記録した。
- 範囲の見出しの記号（`QS 1-132` など）は，2016年版は表のアウトラインのもの。現行サイトには範囲の記号が表示されないので，2026年冬版では，見出しの文言が2016年版と同じでその範囲に収まれば2016年版の記号を引き継ぎ，そうでなければ見出しの下の分類記号から範囲を作った（`sources/2026-winter/ranges.tsv`）。
- 使われていない記号は角括弧なしで書き，キャプションを `[This number not used]` とした。
- 現行サイトの "W 1" … "W 9" は，PDF版の表記に合わせて W1 … W9 と書いた。
- 段落の中の改行は空白に置き換え，行頭の黒丸や連続した空白は除いた。

## git で比べる

```bash
git clone https://github.com/hellboy84/NLMClassification_History.git
cd NLMClassification_History

git diff 2016-base 2026-winter --stat -- schedules/              # 変わった表と行数
git diff 2016-base 2026-winter -- schedules/WA.tsv               # 1つの表の差
git diff 2016-base 2026-winter --word-diff -- schedules/WA.tsv   # 変わった語だけを示す
git log -p -- schedules/WA.tsv                                   # 1つの表の版ごとの変更
git show 2016-base:schedules/WA.tsv                              # ある版の表の中身
git grep -n -i covid 2026-winter -- schedules/                   # ある版の中を検索
```

`-- schedules/` を付けると表のデータだけに絞れる。GitHub の比較ページ（`compare/2016-base...2026-winter`）でも任意の2つの版を比べられるが，スクリプトや文書の変更も一緒に表示される。

## DuckDB で使う

リポジトリのフォルダで [DuckDB](https://duckdb.org/) を起動する。

```sql
-- 全35表を1つの表として読み込む
CREATE TABLE nlmc AS
SELECT * FROM read_csv('schedules/*.tsv', delim = '\t');

-- キャプションを語で探す
SELECT number, en FROM nlmc
WHERE element = 'caption' AND en ILIKE '%covid%';

-- 横持ち（1分類記号1行）にする
SELECT number,
       any_value(en) FILTER (element = 'caption') AS caption,
       any_value(en) FILTER (element = 'table_g') AS table_g,
       any_value(en) FILTER (element = 'usage')   AS usage,
       string_agg(en, ' | ' ORDER BY rowid) FILTER (element LIKE 'note%') AS notes
FROM nlmc
WHERE element IN ('caption', 'table_g', 'usage') OR element LIKE 'note%'
GROUP BY number
ORDER BY min(rowid);
```

2つの版を比べるには，それぞれの版を別のフォルダに取り出してから読み込む。git を使わない場合は，GitHub の Tags から各版の ZIP をダウンロードして展開してもよい。

```bash
git worktree add ../nlmc-2016 2016-base
git worktree add ../nlmc-2026w 2026-winter
```

```sql
CREATE TABLE v2016 AS SELECT * FROM read_csv('../nlmc-2016/schedules/*.tsv', delim = '\t');
CREATE TABLE v2026 AS SELECT * FROM read_csv('../nlmc-2026w/schedules/*.tsv', delim = '\t');

-- 追加・削除・変更された行（en_2016 が NULL なら追加，en_2026 が NULL なら削除）
SELECT number, element, a.en AS en_2016, b.en AS en_2026
FROM v2016 a FULL JOIN v2026 b USING (number, element)
WHERE a.en IS DISTINCT FROM b.en
ORDER BY number, element;
```

## 元データと注意点

- 2016年版: NLM が公開した2016年版の PDF の本表。行や注記の段落の分け方は，日本語版の翻訳に使ったワークブックによる（このリポジトリに日本語訳は含まない）。全行を PDF と照合している。
- 2026年冬版: NLMC のウェブサイトの各表のページ（2026年11月30日に取得）。

注意点:

- 非公式のデータである。正式な内容は NLM のサイトで確認すること。
- 2017年〜2025年の版は入っていない。2016年版と2026年冬版の差は約10年分の改訂をまとめたもので，どの版で変わったかはここからは分からない（NLM の Technical Bulletin や，記号の追加・廃止の一覧を参照）。
- 差には，改訂ではなく表示の仕方の違いによるものも含まれる。たとえば2016年版の記号のない見出し（`QS 5-7` "Collected works (General)" の下の "By several authors" など）は現行サイトにはなく，キャプションに含まれている（"Collected works by several authors"）。範囲の見出しの記号の変化（`QS 1-132` → `QS 1-133` など）は，上記のとおりこのリポジトリで付けた記号によるもので，行の削除と追加として現れる。
- 索引，Table G の本体，19世紀の分類表は含まない。
