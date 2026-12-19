// 本文の強調と用語「?」の表示規則（assets/research-ui.js）の回帰テスト。合成データのみを使う。
import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';

const glossary = {
  research_type: {},
  research_design: {},
  body: {
    'トークン': '合成説明A', '便益': '合成説明B', '交絡': '合成説明C', '外挿': '合成説明D',
    '識別': '合成説明E', '差の差': '合成説明F', 'API': '合成説明G', '頑健性': '合成説明H'
  }
};
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.setContent(`<script type="application/json" data-glossary>${JSON.stringify(glossary)}</script>
  <article data-research-article>
   <section class="research-summary"><p>交絡と外挿と識別を一文に並べた要約。</p></section>
   <div class="research-body">
    <h2>見出しの交絡</h2>
    <p id="p1">GitHubトークンとAPIKeyと経済便益は複合語。<strong>強調の頑健性</strong>と<strong>二つ目の強調</strong>。</p>
    <p id="p2">続く段落の<strong>前段落に続く強調</strong>。差の差（介入群と対照群の前後差を比べる方法）は説明済み。</p>
    <p id="p3"><strong>導入句。</strong>本文の<strong>中の強調</strong>。トークンの費用を確かめたうえで、事業として見込める金額の便益を比べる。</p>
    <table><tr><td id="cell">頑健性</td></tr></table>
    <p id="p4">頑健性を確かめる。</p>
   </div>
  </article>
  <p class="catalog-card-summary" id="card">交絡と外挿と識別のカード。</p>`);
  await page.addScriptTag({ path: resolve('../../assets/research-ui.js') });

  const marks = (sel) => page.locator(`${sel} .term-inline-word`).allInnerTexts();
  const bolds = (sel) => page.locator(`${sel} > strong`).allInnerTexts();

  // 要約：1段落2つまで、前の印から24字以上離す（外挿は近すぎて見送り、識別も上限で見送り）
  assert.deepEqual(await marks('.research-summary p'), ['交絡']);
  // 見出しには付けない
  assert.equal(await page.locator('h2 .term-inline').count(), 0);
  // 複合語の一部には付けない、太字の中にも付けない
  assert.deepEqual(await marks('#p1'), []);
  // 強調：1段落1つ
  assert.deepEqual(await bolds('#p1'), ['強調の頑健性']);
  // 強調：直前の段落で強調を残した段落の強調は戻す。括弧で説明済みの語には付けない
  assert.deepEqual(await bolds('#p2'), []);
  assert.deepEqual(await marks('#p2'), []);
  // 段落先頭の導入句は残し、同じ段落の他の強調は戻す。見送った語は次の出現で付く
  assert.deepEqual(await bolds('#p3'), ['導入句。']);
  assert.deepEqual(await marks('#p3'), ['トークン', '便益']);
  // 表の中には付けず、本文の次の出現で付ける
  assert.equal(await page.locator('#cell .term-inline').count(), 0);
  assert.deepEqual(await marks('#p4'), ['頑健性']);
  // カード概要は1つまで
  assert.deepEqual(await marks('#card'), ['交絡']);
  console.log('Reading rules passed');
} finally { await browser.close(); }
