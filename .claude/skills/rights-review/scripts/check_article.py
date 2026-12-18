#!/usr/bin/env python3
"""公開前の権利審査（rights-review）の機械チェック。

記事（Jekyll の Markdown）と、任意で原文テキストを受け取り、
目視では見逃しやすい項目を検出する。判定は「疑義の検出」であり、
適法性・法的安全性を判断するものではない。

使い方:
  python3 check_article.py ARTICLE.md [--source SOURCE.txt] [--json]

終了コード: 0 = FAIL なし / 1 = FAIL あり / 2 = 入力エラー
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

# ---- しきい値（docs/editorial-standard.md の運用に合わせて調整する） ----
JA_NGRAM = 13            # 日本語原文との一致判定に使う文字 n-gram 長
JA_OVERLAP_WARN = 0.03   # 記事の n-gram のうち原文と一致する割合
JA_OVERLAP_FAIL = 0.08
JA_RUN_FAIL = 40         # 原文と連続一致する文字数がこれ以上なら FAIL
EN_WORDS_RUN = 8         # 原文と連続一致する英単語数がこれ以上なら検出
QUOTE_CHARS_WARN = 60    # 1つの引用・括弧書きの長さ
QUOTE_TOTAL_WARN = 200   # 引用の合計文字数
# 数値の出現順（言語に依存しない、原文の論述順序への依拠の兆候）
ORDER_WINDOW = 3000      # 原文側で隣り合う数値の最大距離（文字）
ORDER_SKIP = 1           # 記事側で連鎖の途中に挟まってよい無関係な数値の数
ORDER_MIN_CHAIN = 8      # この長さ以上で、かつ偶然では説明しにくいとき WARN
ORDER_P_WARN = 0.05      # 記事の数値順をランダムに並べ替えた場合に同じ長さ以上が出る割合
ORDER_SHUFFLES = 200
ORDER_MIN_NUMBERS = 6    # 原文と一致する数値がこれ未満なら判定しない

REQUIRED_REF_FIELDS = {
    "確認範囲": r"確認範囲",
    "ライセンス／利用条件": r"ライセンス|利用条件|CC BY|著作権表示|再利用",
    "版（バージョン・公開日）": r"v\d|版|公開日|\d{4}年\d{1,2}月",
    "原文への直接リンク": r"\]\(https://",
}
FORBIDDEN_CLAIMS = [
    (r"法的(に)?(問題|安全)(は)?(ない|ありません|です|を保証)", "法的安全性を保証・示唆する表現"),
    (r"適法(である|です|に利用)", "適法性を断定する表現"),
    (r"全訳|全文翻訳|翻訳版", "全訳・翻訳であることを示す表現"),
    (r"(出典|原著|論文)の?(図|表|Figure|Table)\s*\d+\s*(を)?(転載|引用|掲載)", "原図表の転載を示す表現"),
]


@dataclass
class Finding:
    level: str      # FAIL / WARN / INFO
    item: str       # ①〜⑦ のどれに関わるか
    message: str
    location: str = ""


def split_front_matter(text: str) -> tuple[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    return (m.group(1), m.group(2)) if m else ("", text)


def fm_value(fm: str, key: str) -> str:
    m = re.search(rf'^{key}:\s*"?(.*?)"?\s*$', fm, re.M)
    return m.group(1) if m else ""


def line_of(text: str, pos: int) -> str:
    return f"L{text.count(chr(10), 0, pos) + 1}"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", "", s)


def strip_markup(body: str) -> str:
    body = re.sub(r"<svg.*?</svg>", " ", body, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    body = re.sub(r"\]\([^)]*\)", "]", body)
    return body


def check_media(body: str, offset_text: str) -> list[Finding]:
    out = []
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)|<img[^>]+src=[\"']([^\"']+)", body):
        src = m.group(1) or m.group(2)
        out.append(Finding("WARN", "⑤", f"画像を埋め込んでいる: {src}（原図・スクリーンショット・第三者素材でないか確認）", line_of(offset_text, offset_text.find(m.group(0)))))
    for m in re.finditer(r"<(iframe|embed|object|video|audio)\b", body, re.I):
        out.append(Finding("FAIL", "⑤", f"外部素材の埋め込み <{m.group(1)}>（第三者素材を埋め込まない方針）", line_of(offset_text, offset_text.find(m.group(0)))))
    for m in re.finditer(r"\(([^)\s]+\.(?:pdf|png|jpe?g|gif|webp|csv|xlsx|zip))\)", body, re.I):
        target = m.group(1)
        if not target.startswith("http"):
            out.append(Finding("FAIL", "⑤", f"リポジトリ内のファイルへのリンク: {target}（原著PDF・原図・データの再配布になっていないか）", line_of(offset_text, offset_text.find(m.group(0)))))
    for m in re.finditer(r"<svg\b", body):
        out.append(Finding("INFO", "⑤", "インラインSVGあり。自作図であり、原図の表現・構成に依拠していないこと、出典が付いていることを確認する", line_of(offset_text, offset_text.find(m.group(0), m.start()))))
    return out


def check_quotes(body: str, full: str) -> list[Finding]:
    out, total = [], 0
    patterns = [r"「([^」]+)」", r"『([^』]+)』", r"“([^”]+)”", r'"([^"\n]{20,})"', r"^>\s?(.+)$"]
    for pat in patterns:
        for m in re.finditer(pat, body, re.M):
            q = m.group(1)
            total += len(q)
            if len(q) >= QUOTE_CHARS_WARN:
                out.append(Finding("WARN", "⑥", f"長い引用・括弧書き（{len(q)}字）: {q[:40]}…（必要性・最小性・出典を確認）", line_of(full, full.find(m.group(0)))))
    if total >= QUOTE_TOTAL_WARN:
        out.append(Finding("WARN", "⑥", f"引用・括弧書きの合計が {total} 字。引用は原則行わない方針と整合するか確認"))
    return out


def check_references(body: str) -> list[Finding]:
    m = re.search(r"^##\s*出典.*$", body, re.M)
    if not m:
        return [Finding("FAIL", "①", "「出典」セクションがない")]
    refs = body[m.end():]
    out = []
    for name, pat in REQUIRED_REF_FIELDS.items():
        if not re.search(pat, refs):
            out.append(Finding("FAIL", "①", f"出典欄に「{name}」の記載が見当たらない（不明なら「不明」と明記する）"))
    return out


def check_claims(text: str) -> list[Finding]:
    out = []
    for pat, label in FORBIDDEN_CLAIMS:
        for m in re.finditer(pat, text):
            tail = text[m.end():m.end() + 20]
            if re.search(r"(は|を|も)?(行って|して)?(い)?(ない|ません|しない|せず|禁止)", tail.split("。")[0]):
                continue  # 「全文翻訳は行っていない」等の否定文は対象外
            out.append(Finding("FAIL", "③④", f"{label}: 「{m.group(0)}」", line_of(text, m.start())))
    return out


def ngrams(s: str, n: int) -> set[str]:
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def longest_common_run(a: str, b: str, min_len: int) -> str:
    """a の中で b にも現れる最長の連続部分文字列（min_len 以上のみ）を返す。"""
    best = ""
    seeds = ngrams(b, min_len)
    i = 0
    while i <= len(a) - min_len:
        if a[i:i + min_len] in seeds:
            j = i + min_len
            while j < len(a) and a[i:j + 1] in b:
                j += 1
            if j - i > len(best):
                best = a[i:j]
            i = j
        else:
            i += 1
    return best


def check_similarity(label: str, item: str, article: str, source: str) -> list[Finding]:
    out = []
    a, s = norm(strip_markup(article)), norm(source)
    # 日本語（全角文字）の一致
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", s):
        ag = ngrams(a, JA_NGRAM)
        if ag:
            ratio = len(ag & ngrams(s, JA_NGRAM)) / len(ag)
            level = "FAIL" if ratio >= JA_OVERLAP_FAIL else "WARN" if ratio >= JA_OVERLAP_WARN else "INFO"
            out.append(Finding(level, item, f"{label}: 原文との {JA_NGRAM} 文字一致率 {ratio:.1%}"))
        run = longest_common_run(a, s, 20)
        if len(run) >= JA_RUN_FAIL:
            out.append(Finding("FAIL", item, f"{label}: 原文と {len(run)} 文字連続一致: {run[:50]}…"))
        elif run:
            out.append(Finding("WARN", item, f"{label}: 原文と {len(run)} 文字連続一致: {run[:50]}"))
    # 英語の連続一致（原文の英文をそのまま貼っていないか）
    tok = lambda t: re.findall(r"[a-z0-9]+(?:'[a-z]+)?", unicodedata.normalize("NFKC", t).lower())
    aw, sw = tok(strip_markup(article)), tok(source)
    sgrams = {tuple(sw[i:i + EN_WORDS_RUN]) for i in range(len(sw) - EN_WORDS_RUN + 1)}
    hits = [" ".join(aw[i:i + EN_WORDS_RUN]) for i in range(len(aw) - EN_WORDS_RUN + 1) if tuple(aw[i:i + EN_WORDS_RUN]) in sgrams]
    if hits:
        out.append(Finding("WARN", "⑥" if item == "③" else item, f"{label}: 原文と {EN_WORDS_RUN} 語以上一致する英文 {len(hits)} 箇所（例: “{hits[0]}”）。書誌情報・研究名以外なら引用扱いか書き直し"))
    return out


NUM_RE = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?")


def extract_numbers(text: str) -> list[tuple[str, int]]:
    """判別力のある数値だけを (正規化した表記, 位置) で返す。

    1桁の整数（節・図・表番号と区別できない）と西暦らしい整数は除く。
    "5,414" と "5414"、"0.50" と "0.5" は同じ値として扱う。
    """
    out = []
    for m in NUM_RE.finditer(text):
        v = m.group(0).replace(",", "")
        if "." in v:
            v = v.rstrip("0").rstrip(".")
        elif len(v) > 1 and v.startswith("0"):
            continue
        if "." not in v and (int(v) < 10 or 1900 <= int(v) <= 2100):
            continue
        out.append((v, m.start()))
    return out


def longest_order_chain(seq: list[str], positions: dict[str, list[int]]) -> list[int]:
    """記事の数値列のうち、原文でも同じ順に近接して現れる最長の連鎖を返す（記事側の添字）。

    原文側では位置が単調増加し、隣り合う数値の距離が ORDER_WINDOW 以内。
    記事側では ORDER_SKIP 個までの無関係な数値の割り込みを許す。
    """
    states: list[dict[int, tuple[int, tuple[int, int] | None]]] = []
    best: tuple[int, tuple[int, int] | None] = (0, None)
    for i, x in enumerate(seq):
        cur: dict[int, tuple[int, tuple[int, int] | None]] = {}
        for p in positions.get(x, []):
            length, back = 1, None
            for j in range(max(0, i - ORDER_SKIP - 1), i):
                for q, (v, _) in states[j].items():
                    if q < p <= q + ORDER_WINDOW and v + 1 > length:
                        length, back = v + 1, (j, q)
            cur[p] = (length, back)
            if length > best[0]:
                best = (length, (i, p))
        states.append(cur)
    chain, node = [], best[1]
    while node:
        i, p = node
        chain.append((i, p))
        node = states[i][p][1]
    return chain[::-1]


def check_number_order(body: str, full: str, source: str) -> list[Finding]:
    art = extract_numbers(strip_markup(re.split(r"^##\s*出典.*$", body, flags=re.M)[0]))
    src = extract_numbers(unicodedata.normalize("NFKC", source))
    positions: dict[str, list[int]] = {}
    for v, pos in src:
        positions.setdefault(v, []).append(pos)
    seq = [v for v, _ in art]
    matched = sum(v in positions for v in seq)
    if matched < ORDER_MIN_NUMBERS:
        return [Finding("INFO", "③④", f"原文と一致する数値が {matched} 個のため、数値の出現順による判定はしない")]
    chain = longest_order_chain(seq, positions)
    import random
    rng = random.Random(0)
    null = []
    for _ in range(ORDER_SHUFFLES):
        shuffled = seq[:]
        rng.shuffle(shuffled)
        null.append(len(longest_order_chain(shuffled, positions)))
    p_value = sum(n >= len(chain) for n in null) / ORDER_SHUFFLES
    src_line = lambda pos: source.count("\n", 0, pos) + 1
    i0, p0 = chain[0]
    i1, p1 = chain[-1]
    detail = (f"記事の数値 {matched} 個のうち {len(chain)} 個が原文と同じ順序で近接して現れる"
              f"（ランダムな並びで同じ長さ以上になる割合 {p_value:.1%}）。"
              f"記事の数値: {' → '.join(seq[i] for i, _ in chain)}／原文テキストの {src_line(p0)}〜{src_line(p1)} 行目")
    level = "WARN" if len(chain) >= ORDER_MIN_CHAIN and p_value <= ORDER_P_WARN else "INFO"
    if level == "WARN":
        detail += "。この範囲の原文の論述順序を記事がなぞっていないか、段落を並べて確認する"
    return [Finding(level, "③④", detail)]


def run(article_path: Path, source_path: Path | None) -> list[Finding]:
    text = article_path.read_text(encoding="utf-8")
    fm, body = split_front_matter(text)
    findings: list[Finding] = []
    findings += check_media(body, text)
    findings += check_quotes(body, text)
    findings += check_references(body)
    findings += check_claims(text)
    if source_path:
        src = source_path.read_text(encoding="utf-8", errors="replace")
        findings += check_similarity("本文", "③", body, src)
        findings += check_number_order(body, text, src)
        for key in ("title", "excerpt", "list_summary"):
            v = fm_value(fm, key)
            if v:
                findings += check_similarity(f"front matter `{key}`（RSS・一覧・通知に出る）", "⑦", v, src)
    else:
        findings.append(Finding("WARN", "③", "--source 未指定のため原文との表現一致を検査していない"))
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("article", type=Path)
    ap.add_argument("--source", type=Path, help="原文から抽出したテキスト（pdftotext 等）。リポジトリに置かないこと")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.article.is_file() or (args.source and not args.source.is_file()):
        print("入力ファイルが見つからない", file=sys.stderr)
        return 2
    findings = run(args.article, args.source)
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    findings.sort(key=lambda f: order[f.level])
    if args.json:
        print(json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=2))
    else:
        for f in findings:
            loc = f" ({f.location})" if f.location else ""
            print(f"[{f.level}] {f.item} {f.message}{loc}")
        counts = {k: sum(f.level == k for f in findings) for k in order}
        print(f"\n機械チェック: FAIL {counts['FAIL']} / WARN {counts['WARN']} / INFO {counts['INFO']}"
              "（機械チェックは疑義の検出のみ。①〜⑦の判断は SKILL.md の手順で行う）")
    return 1 if any(f.level == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
