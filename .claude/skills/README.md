# Research Hub 共通スキル運用ガイド

全実行環境で [AGENTS.md](../../AGENTS.md) と [共通運用契約](../../docs/agent-runtime-contract.md) を参照する。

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

- [editorial-orchestration](editorial-orchestration/SKILL.md)
- [research-discovery](research-discovery/SKILL.md)
- [research-review](research-review/SKILL.md)
- [article-writing](article-writing/SKILL.md)
- [editorial-strategy](editorial-strategy/SKILL.md)

### プロダクト本部

- [product-strategy](product-strategy/SKILL.md)
- [information-architecture](information-architecture/SKILL.md)
- [ui-design](ui-design/SKILL.md)
- [ux-research](ux-research/SKILL.md)
- [web-engineering](web-engineering/SKILL.md)
- [product-improvement](product-improvement/SKILL.md)

### 品質・統治本部

- [rights-review](rights-review/SKILL.md)
- [article-publishing](article-publishing/SKILL.md)
- [editorial-quality-review](editorial-quality-review/SKILL.md)
- [fact-checking](fact-checking/SKILL.md)
- [editorial-observability](editorial-observability/SKILL.md)
- [editorial-improvement](editorial-improvement/SKILL.md)
- [publication-correction](publication-correction/SKILL.md)
- [web-quality-review](web-quality-review/SKILL.md)
- [organizational-change-review](organizational-change-review/SKILL.md)
- [article-preflight](article-preflight/SKILL.md)
- [article-change-review](article-change-review/SKILL.md)
- [trial-reading](trial-reading/SKILL.md)

### 組織開発本部

- [organization-design](organization-design/SKILL.md)
- [capability-discovery](capability-discovery/SKILL.md)
- [skill-development](skill-development/SKILL.md)
- [skill-lifecycle](skill-lifecycle/SKILL.md)
- [topic-discovery](topic-discovery/SKILL.md)
- [topic-development](topic-development/SKILL.md)

<!-- END GENERATED ORGANIZATION -->

## 編集業務

```mermaid
flowchart TD
 A[editorial-orchestration] --> B[research-discovery]
 B --> C[research-review]
 C --> D[article-writing]
 D --> E[fact-checking]
 E --> F[editorial-quality-review]
 F --> G[rights-review]
 G --> P[article-preflight]
 P --> H[article-publishing]
```

## プロダクト業務

```mermaid
flowchart TD
 A[product-strategy] --> B[information-architecture / ux-research]
 B --> C[ui-design]
 C --> D[web-engineering]
 D --> E[web-quality-review]
 E --> F[product-improvement]
 F --> A
```

## 組織開発

```mermaid
flowchart TD
 A[capability-discovery / topic-discovery] --> B[organization-design / skill-development / topic-development]
 B --> C[organizational-change-review]
 C --> D{発行責任者承認}
 D -->|承認| E[実装・検証]
 D -->|未承認| F[停止・再提案]
 E --> G[skill-lifecycle / editorial-improvement]
```

## 停止・復旧

必須ゲート未達は公開しない。中断・競合時は最新SHAと証拠を再確認する。原文・未審査原稿・機密は公開台帳に保存しない。各図は論理的な工程であり、並列実行や独立AIを保証しない。

[組織規程](../../docs/publishing-organization.md) · [組織開発規程](../../docs/organization-development.md)
