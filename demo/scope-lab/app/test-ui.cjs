const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox','--disable-dev-shm-usage']});
 try {
  let count=0;
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));let network=[];page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
  await page.goto(pathToFileURL(path.join(__dirname,'index.html')).href);await page.locator('h1').first().waitFor();
  assert.equal(await page.locator('.hero-row').count(),4);count++;
  assert.equal(await page.locator('.hero-row.target .row-tag').textContent(),'EDIT TARGET');count++;
  await page.screenshot({path:'qa-01-story.png',animations:'disabled'});
  await page.getByRole('button',{name:'Trace the recorded source'}).click();
  for(let n=0;n<4;n++){await page.locator('[data-doc="'+n+'"]').click();assert(await page.locator('#sourceDetail').textContent().then(s=>s.includes(['Act 764','Act 785','Nov 2023','Jan 2026'][n])));count++}
  await page.locator('[data-doc="1"]').click();await page.screenshot({path:'qa-02-source.png',animations:'disabled'});
  await page.getByRole('button',{name:'Run a scope experiment'}).click();
  const expectations={scoped:['MATCH',0],global:['MISMATCH',2],wrong:['MISMATCH',2],omission:['MISMATCH',1],repeat:['REFUSED',0]};
  for(const [mode,[status,bad]] of Object.entries(expectations)){
   await page.locator('[data-mode="'+mode+'"]').click();assert.equal(await page.locator('#resultTitle').textContent(),status);assert.equal(await page.locator('#compareRows .mismatch').count(),bad);count+=2;
   if(mode==='global')await page.screenshot({path:'qa-03-mutant.png',animations:'disabled'});
  }
  await page.getByRole('button',{name:'Inspect proof'}).click();assert((await page.locator('#proofCode').textContent()).includes('theorem replay_rejected'));count++;
  for(const [key,name] of Object.entries({scope:'observed_2023',global:'global_mutant_detected',wrong:'wrong_scope_detected',omit:'omission_detected',repeat:'replay_rejected',anchor:'repeated_anchor'})){
    await page.locator('[data-proof="'+key+'"]').click();assert((await page.locator('#proofCode').textContent()).includes('theorem '+name));count++;
  }
  await page.locator('[data-proof="global"]').click();
  for(const [k,expected] of Object.entries({unique:'Applied',ambiguous:'Refused',missing:'Refused',split:'Refused',scope:'Refused'})){
    await page.locator('#tokenCase').selectOption(k);assert((await page.locator('#tokenResult').textContent()).startsWith(expected));count++;
  }
  await page.locator('#tokenCase').selectOption('ambiguous');await page.screenshot({path:'qa-04-proof.png',animations:'disabled'});
  await page.getByRole('button',{name:'Check release gate'}).click();assert.equal(await page.locator('.final h2').textContent(),'WITHHELD');count++;
  await page.screenshot({path:'qa-05-review.png',animations:'disabled'});
  assert.equal(errors.length,0);assert.equal(network.length,0);count+=2;
  const mobile=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  await mobile.goto(pathToFileURL(path.join(__dirname,'index.html')).href);
  for(let n=0;n<5;n++){
   await mobile.locator('[data-step="'+n+'"]').click();
   const overflow=await mobile.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);
   assert.equal(overflow,false,'mobile viewport overflow on step '+n);count++;
  }
  await mobile.locator('[data-step="2"]').click();await mobile.locator('[data-mode="global"]').click();
  assert.equal(await mobile.locator('#resultTitle').textContent(),'MISMATCH');count++;
  await mobile.screenshot({path:'qa-06-mobile.png',animations:'disabled',fullPage:true});
  console.log(JSON.stringify({status:'passed',assertions:count,networkRequests:network.length,pageErrors:errors.length,mobileViewport:'390 × 844',desktopViewport:'1440 × 1000'},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
