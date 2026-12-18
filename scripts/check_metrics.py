#!/usr/bin/env python3
"""メトリクス台帳（_data/metrics.yml）と記事の指標表の整合性を検査する。

新規投稿・記事修正のたびに、どのエージェント・人でも実行する。
  python3 scripts/check_metrics.py                 # 全記事
  python3 scripts/check_metrics.py _posts/xxx.md   # 指定記事のみ（台帳自体の検査は常に行う）
  python3 scripts/check_metrics.py --report        # 層・状態・根拠記事数・判定の一覧を表示

検査内容（いずれか不合格なら終了コード1）:
  1. 台帳が読めて、id・正式名・別名が重複せず、layer・status・判定基準が定義済みの値であること
  2. evidence の記事、components の id が実在すること
  3. 記事の指標表（1列目の見出しが「指標」「指標候補」の表）の各行が、台帳の正式名か別名に一致すること
  4. alias_allowed_until より後の日付の記事は、別名ではなく正式名を使うこと
  5. 記事の指標表に載る指標の evidence に、その記事が登録されていること
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "_data" / "metrics.yml"
POSTS = ROOT / "_posts"
TABLE_HEADERS = {"指標", "指標候補"}
REQUIRED = ("id", "name", "layer", "status", "definition", "unit", "cadence", "grain", "sustainability", "evidence")
JUDGEMENTS = {True, False, "unknown"}


def load_registry(errors):
    try:
        data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001
        errors.append(f"{REGISTRY.relative_to(ROOT)}: YAMLとして読めません: {e}")
        return None
    for key in ("alias_allowed_until", "layers", "statuses", "sustainability_criteria", "metrics"):
        if not data.get(key):
            errors.append(f"metrics.yml: {key} がありません")
    return data


def validate_registry(data, errors):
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
        for c in m.get("components") or []:
            if c not in ids:
                errors.append(f"metrics.yml: {mid} の components「{c}」が台帳にありません")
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


def check_post(path, lookup, metrics_by_id, cutoff, errors):
    rel = path.relative_to(ROOT)
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    fm, body = (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, text)
    if "announcement" in (fm.get("categories") or []):
        return
    post_date = path.stem[:10]
    for label in metric_rows(body):
        hit = lookup.get(label)
        if not hit:
            errors.append(
                f"{rel}: 指標「{label}」が台帳にありません\n"
                "    → 既存指標と同じ概念なら正式名に直す。新しい指標なら _data/metrics.yml に status: 候補 で追加"
            )
            continue
        mid, canonical = hit
        metric = metrics_by_id[mid]
        if not canonical and post_date > cutoff:
            errors.append(f"{rel}: 指標「{label}」は別名です → 正式名「{metric['name']}」を使う")
        if path.stem not in (metric.get("evidence") or []):
            errors.append(f"{rel}: 指標「{label}」（{mid}）の evidence にこの記事がありません → _data/metrics.yml に追加")


def mark(v):
    return {True: "○", False: "×"}.get(v, "?")


def report(data):
    criteria = list(data.get("sustainability_criteria") or {})
    print("層 / 状態 / 根拠 / " + " ".join(criteria) + " / 正式名 (id)")
    order = {k: i for i, k in enumerate(data.get("layers") or {})}
    for m in sorted(data.get("metrics") or [], key=lambda m: (order.get(m.get("layer"), 99), -len(m.get("evidence") or []))):
        judged = m.get("sustainability") or {}
        marks = " ".join(mark(judged.get(c)) for c in criteria)
        n = len(m.get("evidence") or [])
        print(f"{m['layer']} / {m['status']} / {n}本{'' if n >= 2 else '（2本未満）'} / {marks} / {m['name']} ({m['id']})")


def main(argv):
    show_report = "--report" in argv
    argv = [a for a in argv if a != "--report"]
    errors = []
    data = load_registry(errors)
    if data is None:
        for e in errors:
            print(f"ERROR {e}")
        return 1
    lookup = validate_registry(data, errors)
    metrics_by_id = {m.get("id"): m for m in data.get("metrics") or []}
    cutoff = str(data.get("alias_allowed_until", ""))

    paths = [Path(a).resolve() for a in argv] or sorted(POSTS.glob("*.md"))
    for path in paths:
        check_post(path, lookup, metrics_by_id, cutoff, errors)

    if show_report:
        report(data)
        print()
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"\nメトリクス台帳チェック: 不合格（{len(errors)} 件）。docs/editorial-standard.md「メトリクス台帳」を参照。")
        return 1
    print(f"メトリクス台帳チェック: 合格（{len(paths)} 記事、台帳 {len(metrics_by_id)} 指標）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
