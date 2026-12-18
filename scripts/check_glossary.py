#!/usr/bin/env python3
"""用語ツールチップ辞書（_data/glossary.yml）の更新漏れを検出する。

新規投稿・記事修正のたびに、どのエージェント・人でも実行する。
  python3 scripts/check_glossary.py                 # 全記事
  python3 scripts/check_glossary.py _posts/xxx.md   # 指定記事のみ

検査内容（いずれか不合格なら終了コード1）:
  1. glossary.yml が読めて、各グループが「用語: 説明文」の形であること
  2. 記事の research_type が glossary.research_type に登録済みであること
  3. 記事の research_design に、glossary.research_design の用語が1つ以上含まれること
  4. 本文・excerpt・list_summary に出るカタカナ語・英字略語の候補が、
     辞書（全グループ）か scripts/glossary_ignore.txt のどちらかで処理済みであること

4 は機械的な候補抽出のため、漢字の専門用語（例：交絡、外挿）は検出できない。
漢字の専門用語は docs/editorial-standard.md の「用語ツールチップ辞書の更新」に従い、
投稿者が本文を読んで判断して追加する。
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
GLOSSARY = ROOT / "_data" / "glossary.yml"
CARDS = ROOT / "_data" / "article_cards.json"
IGNORE = ROOT / "scripts" / "glossary_ignore.txt"
GROUPS = ("research_type", "research_design", "label", "body")

KATAKANA = re.compile(r"[ァ-ヴー]{3,}")
ACRONYM = re.compile(r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]+(?:-[A-Za-z0-9]+)*(?![A-Za-z0-9])|(?<![A-Za-z0-9])[A-Z]+-[a-z]+(?![A-Za-z0-9])")
ROMAN = re.compile(r"^[IVX]+(?:-[A-Z0-9]+)?$")


def load_glossary(errors):
    try:
        data = yaml.safe_load(GLOSSARY.read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001
        errors.append(f"{GLOSSARY.relative_to(ROOT)}: YAMLとして読めません: {e}")
        return {}
    for g in GROUPS:
        group = data.get(g)
        if not isinstance(group, dict) or not group:
            errors.append(f"glossary.yml: グループ {g} がありません")
            continue
        for k, v in group.items():
            if not isinstance(k, str) or not isinstance(v, str) or not v.strip():
                errors.append(f"glossary.yml: {g}.{k} の説明文が空か文字列ではありません")
    return data


def load_ignore():
    if not IGNORE.exists():
        return set()
    words = set()
    for line in IGNORE.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            words.add(line)
    return words


def split_post(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def card_meta(path, cards):
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    date = "/".join(path.stem.split("-")[:3])
    for url, meta in cards.items():
        if url.endswith(f"/{date}/{slug}.html"):
            return meta
    return {}


def visible_text(fm, body):
    parts = [str(fm.get("excerpt", "")), str(fm.get("list_summary", "")), body]
    text = "\n".join(parts)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"\{[{%].*?[}%]\}", " ", text)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return text


def covered(word, terms):
    return any(word == t or word in t or t in word for t in terms)


def main(argv):
    errors, warnings = [], []
    glossary = load_glossary(errors)
    ignore = load_ignore()
    cards = json.loads(CARDS.read_text(encoding="utf-8")) if CARDS.exists() else {}
    terms = [k for g in GROUPS for k in (glossary.get(g) or {})]
    types = glossary.get("research_type") or {}
    designs = glossary.get("research_design") or {}

    paths = [Path(a).resolve() for a in argv] or sorted((ROOT / "_posts").glob("*.md"))
    for path in paths:
        rel = path.relative_to(ROOT)
        fm, body = split_post(path)
        if "announcement" in (fm.get("categories") or []):
            continue
        meta = card_meta(path, cards)
        rtype = fm.get("research_type") or meta.get("research_type")
        rdesign = fm.get("research_design") or meta.get("research_design")
        if not rtype:
            errors.append(f"{rel}: research_type がありません（front matter に記載）")
        elif rtype not in types:
            errors.append(f"{rel}: research_type「{rtype}」が glossary.yml の research_type にありません → 説明を追加")
        if rdesign and not any(k in rdesign for k in designs):
            errors.append(f"{rel}: research_design「{rdesign}」に glossary.yml の research_design の用語が含まれません → 手法名を追加")

        text = visible_text(fm, body)
        found = set()
        for w in KATAKANA.findall(text):
            found.add(w)
        for w in ACRONYM.findall(text):
            if not ROMAN.match(w):
                found.add(w)
        missing = sorted(w for w in found if w not in ignore and not covered(w, terms))
        if missing:
            errors.append(
                f"{rel}: 辞書未処理の用語候補 {len(missing)} 件: {'、'.join(missing)}\n"
                "    → 専門用語なら _data/glossary.yml の body に説明を追加、"
                "一般語・固有名詞なら scripts/glossary_ignore.txt に追加"
            )

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"\n用語辞書チェック: 不合格（{len(errors)} 件）。docs/editorial-standard.md「用語ツールチップ辞書の更新」を参照。")
        return 1
    print(f"用語辞書チェック: 合格（{len(paths)} 記事、辞書 {len(terms)} 語）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
