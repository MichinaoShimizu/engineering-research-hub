---
layout: post
title: "AI開発投資の落とし穴 — 体感生産性と実際の経済効果"
date: 2026-12-16 22:06:00 +0900
categories: [engineering-economics]
excerpt: "熟練OSS開発者16人の246タスクを比較した実験では、AI利用時の作業時間は実測で19%増加した。体感と実測の乖離は、投資判断に客観的な測定が必要なことを示す。"
---
## 研究背景・目的

AIの利用者自身による生産性評価が、実際の所要時間と一致するかを検証する。

## 詳細タイムライン

| 時期 | 出来事 |
|---|---|
| 2025年2〜6月 | 当時のAIツールを対象にタスク単位の比較を実施 |
| 2025年7月12日 | arXiv初版公開 |
| 2025年7月25日 | 改訂版公開 |

## 研究方法・主要結果

16人が246件のタスクを実施。タスクごとにAI利用可否を無作為割付。**事前予測−24%、事後認識−20%、実測+19%**。

## 研究結果
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 160" width="100%" role="img" aria-label="事前予測マイナス24%、事後認識マイナス20%、実測プラス19%">
<g font-size="11" fill="currentColor"><text x="4" y="30">事前予測</text><text x="4" y="70">事後認識</text><text x="4" y="110">実測</text><text x="112" y="30">−24%</text><text x="128" y="70">−20%</text><text x="302" y="110">+19%</text><text x="218" y="145">0%</text></g>
<path d="M225 5V130" stroke="currentColor" stroke-dasharray="3 3"/><rect x="153" y="16" width="72" height="20" fill="#429b8b"/><rect x="165" y="56" width="60" height="20" fill="#429b8b"/><rect x="225" y="96" width="57" height="20" fill="#d66a60"/></svg>

出典: [Becker et al. (2025), Figure 1](https://arxiv.org/abs/2507.09089) の点推定値から独自作図。信頼区間は省略。

## 経営判断への応用（提案）
仮に月1000時間の作業で20%の時間削減が実測され、余力の50%を1時間8000円相当の価値に転換できるとすると、推定便益は80万円。追加費用50万円なら推定純便益30万円、増分ROIは60%。これは仮想データによる機会価値モデルであり、実際の利益ではない。追加運用・教育費用も考慮する必要がある。

| 指標候補 | 定義 |
|---|---|
| Verified Time Saving | 比較対象に対する実測時間削減率 |
| Perception Gap | 体感削減率と実測削減率の差 |
| Capacity Conversion Rate | 価値創出に再配分した余力 / 創出余力 |
| Incremental ROI | 増分純便益 / 増分費用 |

## 改善サイクル（提案）
20営業日単位で費用と成果を観測し、必要時に詳細調査する。比較群を用いて施策の効果と品質を検証し、拡大・継続・変更・撤退を判断する。事業成果は必要に応じ長期追跡する。

## 限界
2025年前半の特定ツールと熟練OSS開発者に関する研究である。2026年2月の追跡報告では高速化の可能性が示される一方、選択バイアスにより効果量の推定が困難とされる。

## 出典
- Becker, Rush, Barnes, Rein (2025). [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/abs/2507.09089). プレプリント、ランダム化比較試験。精読: Figure 1, Section 3.3, Appendix C/D.
- [METR研究報告（2025年7月10日）](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)
- [METR追跡報告（2026年2月24日）](https://metr.org/blog/2026-02-24-uplift-update/)
