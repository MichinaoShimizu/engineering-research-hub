---
layout: post
title: "AI開発投資の落とし穴 — 体感生産性と実際の経済効果"
date: 2026-12-16 22:06:00 +0900
categories: [engineering-economics]
excerpt: "熟練OSS開発者16人の246タスクを比較した実験では、AI利用時の作業時間は実測で19%増加した。体感と実測の乖離は、投資判断に客観的な測定が必要なことを示す。"
---
## 1. どんなもの？

AIの利用者自身による生産性評価が、実際の所要時間と一致するかを検証する。

## 2. 先行研究と比べてどこがすごい？

自己申告や実装量ではなく、熟練開発者が実際のリポジトリでタスクを完了するまでの時間を無作為化比較で測った点。企業内の完了件数を測る研究とは評価対象が異なる。

これは本メディアによる比較上の整理であり、先行研究の網羅的レビューではない。

## 3. 技術や手法のキモはどこ？

同一開発者のタスクごとにAI利用可否を割り付け、個人差を抑える。主観的予測と実測を比較することで、自己申告を投資効果の代理指標とする危険を検討できる。

## 4. どうやって有効だと検証した？

16人が246件のタスクを実施。タスクごとにAI利用可否を無作為割付。**事前予測−24%、事後認識−20%、実測+19%**。

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 160" width="100%" role="img" aria-label="事前予測マイナス24%、事後認識マイナス20%、実測プラス19%">
<g font-size="11" fill="currentColor"><text x="4" y="30">事前予測</text><text x="4" y="70">事後認識</text><text x="4" y="110">実測</text><text x="112" y="30">−24%</text><text x="128" y="70">−20%</text><text x="302" y="110">+19%</text><text x="218" y="145">0%</text></g>
<path d="M225 5V130" stroke="currentColor" stroke-dasharray="3 3"/><rect x="153" y="16" width="72" height="20" fill="#429b8b"/><rect x="165" y="56" width="60" height="20" fill="#429b8b"/><rect x="225" y="96" width="57" height="20" fill="#d66a60"/></svg>

出典: [Becker et al. (2025), Figure 1](https://arxiv.org/abs/2507.09089) の点推定値から独自作図。信頼区間は省略。

**主観的な時間削減と実測時間を区別する。** タスク単位の無作為化は個人差の影響を抑えるが、対象の熟練度やリポジトリの特性に依存する。計測では指示、生成待ち、検証、修正も含めた総所要時間を比較する。

## 5. 議論はある？

2025年前半の特定ツールと熟練OSS開発者に関する研究である。2026年2月の追跡報告では高速化の可能性が示される一方、選択バイアスにより効果量の推定が困難とされる。

## 6. 次に読むべき論文は？

- [Cui et al. (2026), The Effects of Generative AI on High-Skilled Work](https://pubsonline.informs.org/doi/10.1287/mnsc.2025.00535) — 企業内の完了タスク数を測る無作為化実験との比較。
- [METR (2026), Uplift update](https://metr.org/blog/2026-02-24-uplift-update/) — 後続調査の推定上の課題を理解する。

補足：企業内の完了タスク数を測る実験との比較：[関連研究の解説]({{ '/engineering-economics/2026/12/16/ai-completed-tasks.html' | relative_url }})。


## Engineering Economicsへの応用

以下は研究結果そのものではなく、組織での測定・投資判断への応用提案である。

仮に月1000時間の作業で20%の時間削減が実測され、余力の50%を1時間8000円相当の価値に転換できるとすると、推定便益は80万円。追加費用50万円なら推定純便益30万円、増分ROIは60%。これは仮想データによる機会価値モデルであり、実際の利益ではない。追加運用・教育費用も考慮する必要がある。

| 指標候補 | 定義 |
|---|---|
| Verified Time Saving | 比較対象に対する実測時間削減率 |
| Perception Gap | 体感削減率と実測削減率の差 |
| Capacity Conversion Rate | 価値創出に再配分した余力 / 創出余力 |
| Incremental ROI | 増分純便益 / 増分費用 |

20営業日単位で費用と成果を観測し、必要時に詳細調査する。比較群を用いて施策の効果と品質を検証し、拡大・継続・変更・撤退を判断する。事業成果は必要に応じ長期追跡する。

## 出典・確認範囲

- Becker, Rush, Barnes, Rein (2025). [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/abs/2507.09089). プレプリント、ランダム化比較試験。精読: Figure 1, Section 3.3, Appendix C/D.
- [METR研究報告（2025年7月10日）](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)
- [METR追跡報告（2026年2月24日）](https://metr.org/blog/2026-02-24-uplift-update/)
