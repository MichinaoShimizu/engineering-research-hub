# Engineering Research Hub

研究知見を、開発組織の意思決定へ。

[公開サイト](https://michinaoshimizu.github.io/engineering-research-hub/) · [RSS](https://michinaoshimizu.github.io/engineering-research-hub/feed.xml)

## 研究領域

- [Engineering Economics](_topics/engineering-economics.md)
- [Engineering Organization](_topics/engineering-organization.md)
- [Engineering Security](_topics/engineering-security.md)

## 出版組織

<!-- BEGIN GENERATED ORGANIZATION -->
**4本部・29スキル**

```mermaid
flowchart TD
    owner[発行責任者]
    owner --> d0["編集本部（5）"]
    owner --> d1["プロダクト本部（6）"]
    owner --> d2["品質・統治本部（12）"]
    owner --> d3["組織開発本部（6）"]
```

### 編集本部

- [editorial-orchestration](.claude/skills/editorial-orchestration/SKILL.md)
- [research-discovery](.claude/skills/research-discovery/SKILL.md)
- [research-review](.claude/skills/research-review/SKILL.md)
- [article-writing](.claude/skills/article-writing/SKILL.md)
- [editorial-strategy](.claude/skills/editorial-strategy/SKILL.md)

### プロダクト本部

- [product-strategy](.claude/skills/product-strategy/SKILL.md)
- [information-architecture](.claude/skills/information-architecture/SKILL.md)
- [ui-design](.claude/skills/ui-design/SKILL.md)
- [ux-research](.claude/skills/ux-research/SKILL.md)
- [web-engineering](.claude/skills/web-engineering/SKILL.md)
- [product-improvement](.claude/skills/product-improvement/SKILL.md)

### 品質・統治本部

- [rights-review](.claude/skills/rights-review/SKILL.md)
- [article-publishing](.claude/skills/article-publishing/SKILL.md)
- [editorial-quality-review](.claude/skills/editorial-quality-review/SKILL.md)
- [fact-checking](.claude/skills/fact-checking/SKILL.md)
- [editorial-observability](.claude/skills/editorial-observability/SKILL.md)
- [editorial-improvement](.claude/skills/editorial-improvement/SKILL.md)
- [publication-correction](.claude/skills/publication-correction/SKILL.md)
- [web-quality-review](.claude/skills/web-quality-review/SKILL.md)
- [organizational-change-review](.claude/skills/organizational-change-review/SKILL.md)
- [article-preflight](.claude/skills/article-preflight/SKILL.md)
- [article-change-review](.claude/skills/article-change-review/SKILL.md)
- [trial-reading](.claude/skills/trial-reading/SKILL.md)

### 組織開発本部

- [organization-design](.claude/skills/organization-design/SKILL.md)
- [capability-discovery](.claude/skills/capability-discovery/SKILL.md)
- [skill-development](.claude/skills/skill-development/SKILL.md)
- [skill-lifecycle](.claude/skills/skill-lifecycle/SKILL.md)
- [topic-discovery](.claude/skills/topic-discovery/SKILL.md)
- [topic-development](.claude/skills/topic-development/SKILL.md)

<!-- END GENERATED ORGANIZATION -->

## 運営モデル

```mermaid
flowchart LR
    A[研究・読者課題] --> B[編集・プロダクト]
    B --> C[品質審査]
    C --> D[承認範囲内の成果物]
    D --> E[評価・組織開発]
    E --> A
```

Codex、Claude Code、Kiro、ChatGPTは共通の [AGENTS.md](AGENTS.md) と [運用契約](docs/agent-runtime-contract.md) を参照する。部門は論理的な責任分界であり、独立したAIの存在を意味しない。

## 運営資料

- [出版組織規程](docs/publishing-organization.md)
- [編集基準](docs/editorial-standard.md)
- [スキル運用ガイド](.claude/skills/README.md)
- [組織開発規程](docs/organization-development.md)
- [プロダクト品質規程](docs/product-quality-standard.md)
- [組織業績評価](docs/organization-performance.md)

組織台帳を変更した場合は `python3 scripts/render_organization.py` で生成部分を更新し、`python3 scripts/render_organization.py --check` で整合性を確認する。
