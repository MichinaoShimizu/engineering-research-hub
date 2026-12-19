#!/usr/bin/env python3
"""記事の分量と研究の帰属を検査する（docs/editorial-standard.md「記事の分量の目安」「研究の帰属」）。

新規投稿・記事修正のたびに、どのエージェント・人でも実行する。
  python3 scripts/check_writing.py                 # 全記事
  python3 scripts/check_writing.py _posts/xxx.md   # 指定記事のみ

検査内容（いずれか不合格なら終了コード1）:
  1. 研究の帰属（全記事）：サイト・編集部が自ら調べたと読める表現を本文・title・excerpt に使わない。
     - 書き手自身の調査と読める無主語の表現（「調べたところ」「分析すると」「判明した」「ことが分かった」等）
     - 編集部・本記事・本メディアを主語にした研究行為（「編集部が検証した」「本記事で実証した」等）
     - title・excerpt で研究を主語にしない「〜の分析では」「〜のデータから」等
     - 記事の書き手と紛れる単独の「著者ら」「著者は」「著者自身」等（「Wuらは」のように姓で書く。
       属性は「論文の著者」。共著者・第一著者・著者版などの複合語は可）
     出典・確認範囲、訂正記録のセクションは対象外（原文照合の記録のため）。
  2. 分量（WRITING_EFFECTIVE より後に公開する研究記事のみ）：本文 6,000〜9,000字、
     「研究解説・分析」2,000〜3,500字。既存記事には遡及適用しない。Security の監視レポートと
     研究解説を持たない記事（お知らせ等）は対象外。

機械検査は表現の一部しか検出できない。主語の欠落などは docs/editorial-standard.md に従い、
執筆者と独立編集審査が本文を読んで確認する。
"""
from datetime import datetime
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

# この日時より後の date を持つ記事に分量の基準を適用する（改定時点の最新公開記事の日時）。
WRITING_EFFECTIVE = datetime.fromisoformat("2026-12-19T15:39:47+09:00")
BODY_RANGE = (6000, 9000)
RESEARCH_RANGE = (2000, 3500)
RESEARCH_HEADING = "研究解説・分析"
EXEMPT_CATEGORIES = {"engineering-security"}

# 書き手自身が調査・分析したと読める表現（主語の有無を問わず使わない）
SELF_RESEARCH = [
    r"調べたところ", r"調査したところ", r"分析したところ", r"集計したところ",
    r"判明した", r"明らかになった", r"ことが(分か|わか)った",
]
# 同じ文に研究者・原文が主語として示されていれば、研究側の行為として扱う
ATTRIBUTED = r"(著者|研究では|研究は|研究で|らは|らの|論文|原文|報告)"
# 編集部側の主語＋研究行為（編集部の行為は照合・概算・解釈・提案に限る）
EDITOR_SUBJECT = r"(編集部|本記事|本メディア|当サイト|本サイト|私たち|我々)"
RESEARCH_ACT = r"(検証|実証|測定|計測|実験|調査|データを収集|データを分析)(した|している|を行|を実施)"
# 記事の書き手と紛れる単独の「著者」（論文の著者・共著者・第一著者・著者版などの複合語は除く）
BARE_AUTHOR = r"(?<![共責任単筆頭原一二三第])(?<!論文の)著者(?!版|公開|PDF|欄|サイト|プロフィール|の公開|の論文一覧|[0-9０-９]|名|人)"
# title・excerpt で行為主体を示さない分析表現
SUMMARY_UNATTRIBUTED = r"(の分析|の再分析|の解析|のデータ)(では|から)"


def split_front_matter(text):
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    return yaml.safe_load(fm) or {}, body


def visible_chars(markdown):
    t = re.sub(r"<svg.*?</svg>", "", markdown, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\]\([^)]*\)", "]", t)          # リンク先URLは数えない
    t = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", "", t)  # Liquid
    t = re.sub(r"^#+\s.*$", "", t, flags=re.M)   # 見出し
    t = re.sub(r"[*_`|>#\-\[\]]", "", t)
    return len(re.sub(r"\s", "", t))


def sections(body):
    """{見出し: 本文} を返す（## 単位）。"""
    out, name, buf = {}, "", []
    for line in body.splitlines():
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            out[name] = "\n".join(buf)
            name, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    out[name] = "\n".join(buf)
    return out


def sentences_with(pattern, text):
    for s in re.split(r"(?<=[。．！？\n])", text):
        if re.search(pattern, s):
            yield s.strip()


def check_attribution(fm, body):
    errors = []
    scanned = "\n".join(v for k, v in sections(body).items()
                        if not k.startswith("出典") and not k.startswith("訂正記録"))
    for pat in SELF_RESEARCH:
        for s in sentences_with(pat, scanned):
            if re.search(ATTRIBUTED, s):
                continue
            errors.append(f"書き手自身の調査と読める表現「{re.search(pat, s).group(0)}」: {s[:60]}")
    for s in sentences_with(EDITOR_SUBJECT, scanned):
        m = re.search(EDITOR_SUBJECT + r"(が|は|で|では|として|側で)[^。]{0,30}?" + RESEARCH_ACT, s)
        if m:
            errors.append(f"編集部を主語にした研究行為「{m.group(0)}」（照合・概算・解釈・提案と書く）: {s[:60]}")
    for s in sentences_with(BARE_AUTHOR, scanned):
        errors.append(f"記事の書き手と紛れる「著者」（「Wuらは」のように研究者の姓で書く。属性は「論文の著者」）: {s[:60]}")
    for key in ("title", "excerpt"):
        if re.search(BARE_AUTHOR, str(fm.get(key) or "")):
            errors.append(f"{key} に記事の書き手と紛れる「著者」がある（研究者の姓で書く）")
        value = str(fm.get(key) or "")
        for s in sentences_with(SUMMARY_UNATTRIBUTED, value):
            if "研究" not in s and "著者" not in s and "らは" not in s:
                m = re.search(SUMMARY_UNATTRIBUTED, s)
                errors.append(f"{key} で誰の分析か不明「{m.group(0)}」（「〜を分析した研究では」等にする）: {s[:60]}")
    return errors


def post_date(fm, path):
    d = fm.get("date")
    if isinstance(d, datetime):
        return d if d.tzinfo else d.replace(tzinfo=WRITING_EFFECTIVE.tzinfo)
    if d:
        return datetime.strptime(str(d), "%Y-%m-%d %H:%M:%S %z")
    return datetime.fromisoformat(path.name[:10] + "T00:00:00+09:00")


def check_length(fm, body, path):
    cats = set(fm.get("categories") or [])
    secs = sections(body)
    if post_date(fm, path) <= WRITING_EFFECTIVE or cats & EXEMPT_CATEGORIES or RESEARCH_HEADING not in secs:
        return []
    errors = []
    total = visible_chars(body)
    research = visible_chars(secs[RESEARCH_HEADING])
    for label, n, (lo, hi) in (("本文", total, BODY_RANGE), (RESEARCH_HEADING, research, RESEARCH_RANGE)):
        if not lo <= n <= hi:
            errors.append(f"{label}が{n:,}字（目安 {lo:,}〜{hi:,}字）")
    return errors


def check(path):
    fm, body = split_front_matter(path.read_text(encoding="utf-8"))
    return check_attribution(fm, body) + check_length(fm, body, path)


def main(args):
    paths = [Path(a) for a in args] or sorted((ROOT / "_posts").glob("*.md"))
    failed = 0
    for p in paths:
        errs = check(p)
        for e in errs:
            print(f"ERROR {p}: {e}")
        failed += bool(errs)
    if failed:
        print(f"\n分量・帰属チェック: 不合格（{failed} 記事）。docs/editorial-standard.md「記事の分量の目安」「研究の帰属」を参照。")
        return 1
    print(f"分量・帰属チェック: 合格（{len(paths)} 記事）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
