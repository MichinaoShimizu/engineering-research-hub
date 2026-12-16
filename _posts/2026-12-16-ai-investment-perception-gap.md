---
layout: post
title: "AI開発投資の落とし穴 — 体感生産性と実際の経済効果"
date: 2026-12-16 22:06:00 +0900
categories: [engineering-economics]
excerpt: "AI利用による体感時間削減と実測結果の差から、開発投資の効果測定を考える。"
---
## 30秒要約
METRの2025年前半の実験では、経験豊富なOSS開発者16人が246件のタスクに取り組んだ。AI利用時の作業時間は、事前予測では24%減、事後認識では20%減だったが、実測では19%増だった。現在のAI全般に一般化できる結果ではない。

## 研究結果
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 160" width="100%" role="img" aria-label="事前予測マイナス24%、事後認識マイナス20%、実測プラス19%">
<g font-size="11" fill="currentColor"><text x="4" y="30">事前予測</text><text x="4" y="70">事後認識</text><text x="4" y="110">実測</text><text x="112" y="30">−24%</text><text x="128" y="70">−20%</text><text x="302" y="110">+19%</text><text x="218" y="145">0%</text></g>
<path d="M225 5V130" stroke="currentColor" stroke-dasharray="3 3"/><rect x="153" y="16" width="72" height="20" fill="#429b8b"/><rect x="165" y="56" width="60" height="20" fill="#429b8b"/><rect x="225" y="96" width="57" height="20" fill="#d66a60"/></svg>

出典: [Becker et al. (2025), Figure 1](https://arxiv.org/abs/2507.09089) の点推定値から独自作図。信頼区間は省略。

## 概念図
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 180" width="100%" role="img" aria-label="AI導入による時間削減と追加検証作業が正味の効果を決める">
<g fill="none" stroke="#8795a5"><rect x="100" y="5" width="140" height="35" rx="5"/><rect x="5" y="75" width="155" height="35" rx="5"/><rect x="180" y="75" width="155" height="35" rx="5"/><rect x="100" y="140" width="140" height="35" rx="5"/><path d="M170 40V55H82V75M170 55H257V75M82 110V125H170V140M257 110V125H170"/></g><g fill="currentColor" font-size="12" text-anchor="middle"><text x="170" y="27">AI導入</text><text x="82" y="97">実装時間の削減</text><text x="257" y="97">指示・検証・修正</text><text x="170" y="162">正味の効果</text></g></svg>

独自の概念図であり、個々の因果効果を定量化したものではない。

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
