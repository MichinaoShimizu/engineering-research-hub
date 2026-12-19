import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import assert from 'node:assert/strict';
const urls=process.argv.slice(2);
assert(urls.length,'supply local page URLs');
for(const url of urls) assert.equal(new URL(url).hostname,'127.0.0.1');
const browser=await chromium.launch();
try {
  const context=await browser.newContext();
  const page=await context.newPage();
  const checked=new Set();
  for(const url of urls) {
    for(const width of [320,390,768,1280]) {
      await page.setViewportSize({width,height:900});
      const response=await page.goto(url,{waitUntil:'load'});
      assert(response?.ok(),url);
      const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);
      assert(!overflow,'horizontal overflow '+url+' '+width);
      const result=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze();
      assert.equal(result.violations.length,0,JSON.stringify(result.violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}))));
      if(width===1280 && process.env.GRID_SELECTOR && url===urls[0]) {
        const grid=page.locator(process.env.GRID_SELECTOR);
        assert.equal(await grid.count(),1);
        const columns=await grid.evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length);
        assert.equal(columns,2,'desktop grid must have two columns');
      }
    }
    const links=await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.href));
    for(const href of links) {
      const target=new URL(href);
      if(target.origin!==new URL(url).origin) continue;
      target.hash='';
      if(checked.has(target.href)) continue;
      checked.add(target.href);
      const res=await page.request.get(target.href);
      assert(res.ok(),'broken internal link '+target.href);
    }
  }
  // Exercise the actual fixture reader journey, not just direct navigation.
  for(const width of [320,390,768,1280]) {
    await page.setViewportSize({width,height:900});
    await page.goto(urls[0]);
    const article=page.getByRole('link',{name:'Synthetic fixture',exact:true});
    assert.equal(await article.count(),1,'fixture article must be discoverable');
    // Verify keyboard reachability and activation without programmatic focus.
    let reached=false;
    for(let step=0;step<40;step++) {
      await page.keyboard.press('Tab');
      reached=await article.evaluate(el=>document.activeElement===el);
      if(reached) break;
    }
    assert(reached,'fixture article must be keyboard reachable at '+width);
    await page.keyboard.press('Enter');
    await page.waitForURL(urls[1]);
    assert.equal(page.url(),urls[1]);
    assert(await page.getByRole('heading',{name:'Synthetic fixture',exact:true}).isVisible());
    assert(await page.getByText('Synthetic test content only.',{exact:true}).isVisible());
    await page.goBack();
    assert(await article.isVisible(),'article must remain discoverable after back');
    console.log('Fixture discovery journey passed at '+width+'px');
  }
  console.log('Browser checks passed; desktop grid '+(process.env.GRID_SELECTOR?'checked':'not evaluated'));
} finally { await browser.close(); }
