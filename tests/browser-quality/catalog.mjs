import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
const browser=await chromium.launch();
try {
 const page=await browser.newPage();
 await page.setContent(`<div data-research-catalog>
 <div data-catalog-toolbar hidden><input data-catalog-search><select data-topic-filter><option value="">All</option></select><select data-kind-filter><option value="">All</option></select><select data-sort-order><option value="date">Date</option><option value="score">Score</option></select><label><input type="checkbox" data-unread-only>Unread</label><div data-theme-filters><button data-theme-filter="">All</button></div><span data-result-count></span></div>
 <div data-day-groups><section data-day="2020-01-01"><span data-day-count></span><span data-day-today></span><div>
 <article data-article-day="2020-01-01" data-article-date="2020-01-01" data-topics="engineering-security" data-kind="report" data-article-url="/security"><h4>Security fixture</h4><span data-card-today></span></article>
 <article data-article-day="2020-01-01" data-article-date="2020-01-01" data-topics="engineering-organization" data-kind="study" data-article-url="/organization"><h4>Organization fixture</h4><span data-card-today></span></article>
 </div></section></div><div data-ranked hidden><div data-ranked-grid></div></div><p data-empty hidden>No results</p><div data-catalog-more><button data-show-all>More</button></div></div>`);
 await page.addScriptTag({path:resolve('../../assets/research-catalog.js')});
 const cards=page.locator('[data-article-day]:visible');
 const search=page.locator('[data-catalog-search]');
 const topic=page.locator('[data-topic-filter]');
 assert.equal(await cards.count(),2);
 await topic.selectOption('engineering-security');
 assert.equal(await cards.count(),1);
 assert.match(await cards.innerText(),/Security fixture/);
 await search.fill('nonexistent');
 assert.equal(await cards.count(),0);
 assert(await page.locator('[data-empty]').isVisible());
 await search.fill('');
 assert.equal(await cards.count(),1);
 await topic.selectOption('');
 assert.equal(await cards.count(),2);
 assert(!(await page.locator('[data-empty]').isVisible()));
 console.log('Production catalog script: topic filter, empty state and reset passed');
} finally {await browser.close();}
