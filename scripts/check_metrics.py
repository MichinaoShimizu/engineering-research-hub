#!/usr/bin/env python3
"""トピック別のメトリクス台帳（_data/metrics/<トピックslug>.yml）と記事の指標表の整合性を検査する。

台帳はトピックごとに置く。台帳のあるトピックの記事（categories にそのslugを含む記事）だけを
そのトピックの台帳で検査し、台帳のないトピックの記事は検査しない。

新規投稿・記事修正のたびに、どのエージェント・人でも実行する。
  python3 scripts/check_metrics.py                 # 全記事
  python3 scripts/check_metrics.py _posts/xxx.md   # 指定記事のみ（台帳自体の検査は常に行う）
  python3 scripts/check_metrics.py --report        # 台帳ごとに層・状態・根拠記事数・判定の一覧を表示

検査内容（いずれか不合格なら終了コード1）:
  1. 台帳が読めて、id・正式名・別名が重複せず、layer・status・判定基準が定義済みの値であること
  2. evidence の記事、components の id が実在すること
  3. 記事の指標表（1列目の見出しが「指標」「指標候補」の表）の各行が、台帳の正式名か別名に一致すること
  4. alias_allowed_until より後の日付の記事は、別名ではなく正式名を使うこと
  5. 記事の指標表に載る指標の evidence に、その記事が登録されていること
  6. value_link（指標→事業価値）・ai_link（AI投資→指標）の class・grade が定義済みの値であること
  7. grade が根拠記事の研究設計（research_design）から決まる上限を超えないこと
     （「定義」は value_link の直接・構成のみ。「なし」「定義」以外は根拠記事が必要）
  8. 台帳の根拠記事（evidence）は、その台帳のトピックの記事であること
  9. status が廃止の指標には retired_reason があり、廃止でない指標の components に廃止の指標を含まないこと

警告（終了コードに影響しない）:
  - alias_allowed_until より後の日付の記事が、廃止した指標を指標表に載せている
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_DIR = ROOT / "_data" / "metrics"
POSTS = ROOT / "_posts"
CARDS = ROOT / "_data" / "article_cards.json"
LINKS = {"value_link": "value_link_classes", "ai_link": "ai_link_classes"}
NO_EVIDENCE = {"なし", "定義"}
TABLE_HEADERS = {"指標", "指標候補"}
REQUIRED = ("id", "name", "layer", "status", "definition", "unit", "cadence", "grain", "sustainability", "evidence")
JUDGEMENTS = {True, False, "unknown"}
RETIRED = "廃止"


def load_registry(path, errors):
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001
        errors.append(f"{path.relative_to(ROOT)}: YAMLとして読めません: {e}")
        return None
    for key in ("alias_allowed_until", "layers", "statuses", "sustainability_criteria",
                "value_link_classes", "ai_link_classes", "evidence_grades", "design_grade_rules", "metrics"):
        if not data.get(key):
            errors.append(f"metrics.yml: {key} がありません")
    return data


def split_front_matter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, text)


def research_design(stem, cards):
    fm, _ = split_front_matter(POSTS / f"{stem}.md")
    if fm.get("research_design"):
        return str(fm["research_design"])
    slug, date = stem[11:], "/".join(stem[:10].split("-"))
    for url, meta in cards.items():
        if url.endswith(f"/{date}/{slug}.html"):
            return str(meta.get("research_design") or "")
    return ""


def design_cap(stem, data, cards):
    """記事の研究設計が支えられる grade の上限（強い順の位置。小さいほど強い）。"""
    order = list(data.get("evidence_grades") or {})
    design = research_design(stem, cards)
    hits = [order.index(g) for kw, g in (data.get("design_grade_rules") or {}).items() if kw in design and g in order]
    return (min(hits) if hits else order.index("なし")), design


def validate_links(m, data, cards, errors):
    mid = m.get("id", "?")
    order = list(data.get("evidence_grades") or {})
    for link, classes_key in LINKS.items():
        v = m.get(link)
        if not isinstance(v, dict):
            errors.append(f"metrics.yml: {mid} に {link} がありません")
            continue
        cls, grade, ev = v.get("class"), v.get("grade"), v.get("evidence") or []
        if cls not in (data.get(classes_key) or {}):
            errors.append(f"metrics.yml: {mid} の {link}.class「{cls}」が {classes_key} にありません")
        if grade not in order:
            errors.append(f"metrics.yml: {mid} の {link}.grade「{grade}」が evidence_grades にありません")
            continue
        if grade == "定義" and not (link == "value_link" and cls in ("直接", "構成")):
            errors.append(f"metrics.yml: {mid} の {link}.grade「定義」は value_link の直接・構成のときだけ使えます")
        if grade in NO_EVIDENCE:
            if ev:
                errors.append(f"metrics.yml: {mid} の {link}.grade が「{grade}」なのに evidence があります → grade を根拠に合わせる")
            continue
        if not ev:
            errors.append(f"metrics.yml: {mid} の {link}.grade「{grade}」に evidence（根拠記事）がありません")
            continue
        caps = []
        for stem in ev:
            if not (POSTS / f"{stem}.md").exists():
                errors.append(f"metrics.yml: {mid} の {link}.evidence「{stem}」に対応する記事がありません")
                continue
            caps.append((*design_cap(stem, data, cards), stem))
        if caps:
            best, design, stem = min(caps)
            if order.index(grade) < best:
                errors.append(
                    f"metrics.yml: {mid} の {link}.grade「{grade}」は根拠記事の研究設計の上限「{order[best]}」を超えています"
                    f"（最も強い根拠: {stem}「{design}」）"
                )


def validate_registry(data, errors, cards):
    layers = data.get("layers") or {}
    statuses = data.get("statuses") or {}
    criteria = data.get("sustainability_criteria") or {}
    metrics = data.get("metrics") or []
    ids = Counter(m.get("id") for m in metrics)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"metrics.yml: id「{i}」が重複しています")
    lookup = {}
    for m in metrics:
        mid = m.get("id", "?")
        for key in REQUIRED:
            if key not in m or m[key] in (None, "", []):
                errors.append(f"metrics.yml: {mid} に {key} がありません")
        if m.get("layer") not in layers:
            errors.append(f"metrics.yml: {mid} の layer「{m.get('layer')}」が layers にありません")
        if m.get("status") not in statuses:
            errors.append(f"metrics.yml: {mid} の status「{m.get('status')}」が statuses にありません")
        judged = m.get("sustainability") or {}
        for c in criteria:
            if judged.get(c) not in JUDGEMENTS:
                errors.append(f"metrics.yml: {mid} の sustainability.{c} は true / false / unknown のいずれか")
        for c in judged:
            if c not in criteria:
                errors.append(f"metrics.yml: {mid} の sustainability.{c} は sustainability_criteria にありません")
        validate_links(m, data, cards, errors)
        retired = m.get("status") == RETIRED
        if retired and not m.get("retired_reason"):
            errors.append(f"metrics.yml: {mid} は廃止ですが retired_reason がありません")
        if not retired and m.get("retired_reason"):
            errors.append(f"metrics.yml: {mid} は廃止ではないのに retired_reason があります")
        status_of = {x.get("id"): x.get("status") for x in metrics}
        for c in m.get("components") or []:
            if c not in ids:
                errors.append(f"metrics.yml: {mid} の components「{c}」が台帳にありません")
            elif not retired and status_of.get(c) == RETIRED:
                errors.append(f"metrics.yml: {mid} の components「{c}」は廃止済みです")
        for stem in m.get("evidence") or []:
            if not (POSTS / f"{stem}.md").exists():
                errors.append(f"metrics.yml: {mid} の evidence「{stem}」に対応する _posts/{stem}.md がありません")
        names = [(m.get("name"), True)] + [(a, False) for a in (m.get("aliases") or [])]
        for label, canonical in names:
            if not label:
                continue
            if label in lookup:
                errors.append(f"metrics.yml: 名前「{label}」が {lookup[label][0]} と {mid} で重複しています")
            else:
                lookup[label] = (mid, canonical)
    return lookup


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def metric_rows(body):
    """1列目の見出しが「指標」「指標候補」の表から、各行の1列目を返す。"""
    rows, in_table = [], False
    for line in body.splitlines():
        if not line.lstrip().startswith("|"):
            in_table = False
            continue
        first = re.sub(r"\*\*|__", "", cells(line)[0])
        if not in_table:
            in_table = first in TABLE_HEADERS
            continue
        if re.fullmatch(r":?-{3,}:?", first.replace(" ", "")):
            continue
        rows.append(first)
    return rows


def check_post(path, lookup, metrics_by_id, cutoff, errors, warnings):
    rel = path.relative_to(ROOT)
    fm, body = split_front_matter(path)
    if "announcement" in (fm.get("categories") or []):
        return
    post_date = path.stem[:10]
    for label in metric_rows(body):
        hit = lookup.get(label)
        if not hit:
            errors.append(
                f"{rel}: 指標「{label}」が台帳にありません\n"
                "    → 既存指標と同じ概念なら正式名に直す。新しい指標なら台帳（metrics.yml）に status: 候補 で追加"
            )
            continue
        mid, canonical = hit
        metric = metrics_by_id[mid]
        if not canonical and post_date > cutoff:
            errors.append(f"{rel}: 指標「{label}」は別名です → 正式名「{metric['name']}」を使う")
        if metric.get("status") == RETIRED and post_date > cutoff:
            warnings.append(
                f"{rel}: 指標「{label}」（{mid}）は廃止済みです（理由: {metric.get('retired_reason')}）\n"
                "    → 再提案する場合は、廃止理由を覆す根拠を記事に書き、状態の変更をオーナーに提案する"
            )
        if path.stem not in (metric.get("evidence") or []):
            errors.append(f"{rel}: 指標「{label}」（{mid}）の evidence にこの記事がありません → _data/metrics.yml に追加")


def mark(v):
    return {True: "○", False: "×"}.get(v, "?")


def report(data):
    criteria = list(data.get("sustainability_criteria") or {})
    print("層 / 状態 / 根拠 / " + " ".join(criteria) + " / 事業価値 / AI投資 / 正式名 (id)")
    order = {k: i for i, k in enumerate(data.get("layers") or {})}
    metrics = data.get("metrics") or []
    key = lambda m: (m.get("status") == RETIRED, order.get(m.get("layer"), 99), -len(m.get("evidence") or []))
    for m in sorted(metrics, key=key):
        judged = m.get("sustainability") or {}
        marks = " ".join(mark(judged.get(c)) for c in criteria)
        n = len(m.get("evidence") or [])
        vl, al = m.get("value_link") or {}, m.get("ai_link") or {}
        print(f"{m['layer']} / {m['status']} / {n}本{'' if n >= 2 else '（2本未満）'} / {marks} / "
              f"{vl.get('class')}・{vl.get('grade')} / {al.get('class')}・{al.get('grade')} / {m['name']} ({m['id']})")
    active = [m for m in metrics if m.get("status") != RETIRED]
    counts = Counter(m.get("layer") for m in active)
    print(f"\n運用対象 {len(active)} 指標（" + "、".join(f"{k} {counts[k]}" for k in order if counts[k]) +
          f"）／廃止 {len(metrics) - len(active)} 指標")


def categories(path):
    fm, _ = split_front_matter(path)
    cats = fm.get("categories") or []
    return [cats] if isinstance(cats, str) else list(cats)


def evidence_stems(data):
    for m in data.get("metrics") or []:
        yield m.get("id", "?"), list(m.get("evidence") or [])
        for link in LINKS:
            yield m.get("id", "?"), list((m.get(link) or {}).get("evidence") or [])


def main(argv):
    show_report = "--report" in argv
    argv = [a for a in argv if a != "--report"]
    errors, warnings = [], []
    cards = json.loads(CARDS.read_text(encoding="utf-8")) if CARDS.exists() else {}
    registries = sorted(REGISTRY_DIR.glob("*.yml"))
    if not registries:
        errors.append(f"{REGISTRY_DIR.relative_to(ROOT)}/ に台帳がありません")
    topics = {p.stem for p in (ROOT / "_topics").glob("*.md")}
    paths = [Path(a).resolve() for a in argv] or sorted(POSTS.glob("*.md"))
    checked, total_metrics = set(), 0

    for reg in registries:
        slug, label = reg.stem, str(reg.relative_to(ROOT))
        if slug not in topics:
            errors.append(f"{label}: トピック「{slug}」が _topics/ にありません（台帳のファイル名はトピックのslugにする）")
        reg_errors = []
        data = load_registry(reg, reg_errors)
        if data is not None:
            lookup = validate_registry(data, reg_errors, cards)
            metrics_by_id = {m.get("id"): m for m in data.get("metrics") or []}
            total_metrics += len(metrics_by_id)
            cutoff = str(data.get("alias_allowed_until", ""))
            for mid, stems in evidence_stems(data):
                for stem in stems:
                    post = POSTS / f"{stem}.md"
                    if post.exists() and slug not in categories(post):
                        reg_errors.append(f"metrics.yml: {mid} の根拠記事「{stem}」は {slug} トピックの記事ではありません")
            for path in paths:
                if slug in categories(path):
                    checked.add(path)
                    check_post(path, lookup, metrics_by_id, cutoff, reg_errors, warnings)
            if show_report:
                print(f"== {label}")
                report(data)
                print()
        errors.extend(e.replace("metrics.yml:", f"{label}:", 1) for e in reg_errors)

    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"\nメトリクス台帳チェック: 不合格（{len(errors)} 件）。docs/editorial-standard.md「メトリクス台帳」を参照。")
        return 1
    print(f"メトリクス台帳チェック: 合格（台帳 {len(registries)} トピック・{total_metrics} 指標、"
          f"検査対象 {len(checked)} 記事／{len(paths)} 記事）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
