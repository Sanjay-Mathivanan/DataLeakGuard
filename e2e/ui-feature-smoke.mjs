import { chromium } from 'playwright';
import { join } from 'node:path';
const build = process.argv[2];
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  const hash = 'a'.repeat(64);
  const model = {id:'model-1',name:'Reference model',format:'ONNX',sha256:hash,original_filename:'fixture.onnx'};
  const dataset = {id:'mock',name:'Research dataset',format:'CSV',type:'tabular',sample_count:24,feature_count:3,status:'Ready'};
  const summary = {dataset_count:1,finding_count:3,open_finding_count:2,high_or_critical_finding_count:1,recent_datasets:[{id:'mock',name:dataset.name,status:'Ready',last_analysis:null}],models:{available:true,count:1},reports:{available:true,count:0}};
  const origin = 'http://ui-check.invalid';
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    const p = url.pathname;
    if (p.startsWith('/api/')) {
      const data = p.endsWith('/auth/me') ? {user:{id:'test',display_name:'UI fixture',email:'test@example.test'},csrf_token:'mock'} : p.endsWith('/model-artifacts') ? [model] : p.endsWith('/datasets') ? [dataset] : p.endsWith('/datasets/mock') ? dataset : p.endsWith('/dashboard/summary') ? summary : [];
      return route.fulfill({json:data});
    }
    return route.fulfill({ path: join(build, p.startsWith('/assets/') ? p.slice(1) : 'index.html') });
  });
  for (const [path, interact] of [
    ['/dashboard', async () => { await page.getByRole('navigation',{name:'Quick actions'}).waitFor(); }],
    ['/datasets', async () => { await page.getByRole('button',{name:'Upload Dataset',exact:true}).first().click(); await page.getByRole('textbox',{name:'Dataset name'}).fill('Example'); }],
    ['/leakage-analysis/mock', async () => { await page.getByText('What the five checks look for').click(); await page.getByText('Identical records can overrepresent an example.').waitFor(); }],
    ['/inference-provenance', async () => { await page.getByText('Show a generic tensor example').click(); await page.getByText('This example is not inferred from the selected model.').waitFor(); await page.getByRole('button',{name:'History',exact:true}).click(); await page.getByText('No provenance records.').waitFor(); await page.getByRole('button',{name:'New prediction'}).click(); }],
    ['/model-integrity', async () => { await page.getByRole('button',{name:'Verify file',exact:true}).waitFor(); await page.getByText('File fingerprint (SHA-256)',{exact:true}).click(); await page.getByText(hash,{exact:true}).waitFor(); await page.getByRole('button',{name:'Behavior & drift',exact:true}).focus(); await page.keyboard.press('Enter'); await page.getByRole('region',{name:'Model behavioral verification'}).waitFor(); await page.getByRole('button',{name:'File integrity',exact:true}).click(); }],
    ['/reports', async () => { await page.getByRole('textbox',{name:'Search saved reports'}).fill('example'); }],
    ['/model-evaluation', async () => { await page.getByRole('button',{name:'Compare',exact:true}).click(); await page.getByText('Before/After Comparison',{exact:true}).waitFor(); }],
    ['/account', async () => { await page.getByRole('link',{name:'Activity history',exact:true}).click(); if (!page.url().endsWith('#activity')) throw Error('History jump failed'); }],
  ]) {
    await page.setViewportSize({width:1440,height:900});
    await page.goto(origin + path);
    await page.locator('main h1').waitFor();
    await interact();
    for (const width of [1440,1024,768,390]) {
      await page.setViewportSize({width,height:900});
      if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) throw Error(`${path} overflows at ${width}`);
    }
    if (process.argv[3] && ['/dashboard','/model-integrity','/inference-provenance'].includes(path)) {
      if (path !== '/inference-provenance') await page.setViewportSize({width:1440,height:900});
      await page.screenshot({path:join(process.argv[3], `${path.slice(1)}.png`), fullPage:true});
    }
    console.log(`PASS ${path} at all four widths`);
  }
} finally { await browser.close(); }
