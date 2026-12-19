// Renders og-image.png (common) + topic images, then preview.png. DPR 1.
const {chromium}=require('playwright');const fs=require('fs');const D=__dirname+'/';
const topics=[['engineering-economics','Engineering Economics','AIエージェント時代の開発投資と価値創出','#27446b'],
['engineering-organization','Engineering Organization','AI時代の開発組織と人材','#7a3b12'],
['engineering-security','Engineering Security','脆弱性・サイバー攻撃の重要変化と開発組織の防御','#135b49']];
(async()=>{const b=await chromium.launch();
const shot=async(url,out)=>{const p=await b.newPage({deviceScaleFactor:1,viewport:{width:1200,height:630}});
await p.goto(url);await p.evaluate(()=>document.fonts.ready);
const st=await p.evaluate(()=>[...document.fonts].map(f=>f.status));if(st.some(s=>s!=='loaded'))throw new Error('font '+st);
await p.screenshot({path:D+out,clip:{x:0,y:0,width:1200,height:630}});await p.close();};
await shot('file://'+D+'og.html','og-image.png');
for(const [s,t,d,fg] of topics) await shot('file://'+D+'og-topic.html?'+new URLSearchParams({t,d,fg}),'og-'+s+'.png');
const files=['og-image.png',...topics.map(x=>'og-'+x[0]+'.png')];
const u=f=>'data:image/png;base64,'+fs.readFileSync(D+f).toString('base64');
const p=await b.newPage({deviceScaleFactor:1,viewport:{width:1600,height:1000}});
await p.setContent(`<body style="margin:0;padding:20px;background:#eee;font:14px Arial">${files.map(f=>`
<p style="margin:16px 0 6px;font-weight:bold">${f}</p><div style="display:flex;gap:24px;align-items:flex-start">
<div><div>1200×630（50%表示ではなく実寸）</div><img src="${u(f)}" width=1200 height=630 style="display:block;outline:1px solid #999"></div></div>
<div style="display:flex;gap:24px;align-items:flex-start;margin-top:8px">
<div><div>600×315</div><img src="${u(f)}" width=600 height=315 style="display:block"></div>
<div><div>中央正方形 315×315</div><div style="width:315px;height:315px;overflow:hidden;position:relative"><img src="${u(f)}" style="position:absolute;height:315px;width:600px;left:-142.5px;top:0"></div></div>
<div><div>120×63</div><img src="${u(f)}" width=120 height=63 style="display:block"><div style="margin-top:8px">暗背景</div><div style="background:#202124;padding:8px"><img src="${u(f)}" width=120 height=63 style="display:block"></div></div></div>`).join('')}
<p style="margin:24px 0 6px;font-weight:bold">120×63 並列比較（共通／Economics／Organization／Security）</p>
<div style="display:flex;gap:12px">${files.map(f=>`<img src="${u(f)}" width=120 height=63>`).join('')}</div></body>`);
const h=await p.evaluate(()=>document.body.scrollHeight);await p.setViewportSize({width:1600,height:h+20});
await p.screenshot({path:D+'preview.png',fullPage:true});await b.close();})();
