const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox']});
 try{
 const page=await browser.newPage({viewport:{width:1280,height:940},acceptDownloads:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(process.env.OZ_URL||'http://localhost:8000/');
 await page.waitForFunction(()=>window.ozLab);
 const stage=page.locator('#stage svg');assert.equal(await stage.count(),1);
 assert.equal(await page.locator('[data-bone]').count(),22);
 const before=await page.evaluate(()=>window.ozLab.rig.elements.get('hand.R').getCTM().e);
 await page.locator('#bone').selectOption('upper_arm.R');
 await page.locator('#angle').evaluate(el=>{el.value=70;el.dispatchEvent(new Event('input'))});
 const after=await page.evaluate(()=>window.ozLab.rig.elements.get('hand.R').getCTM().e);
 assert.notEqual(before,after,'hand moves with shoulder');
 for(const name of ['Rest','Stand','Wave','Walk','Sit','Cheer','Sketch']){
   await page.locator('#poses').getByRole('button',{name,exact:true}).click();
   assert.equal(await page.locator('#poses button[aria-pressed=true]').textContent(),name);
 }
 for(const name of ['As drawn','Happy','Laughing','Surprised','Sad','Angry','Grumpy','Sleepy','Wink','Blink']){
   await page.locator('#expressions').getByRole('button',{name,exact:true}).click();
   assert.equal(await page.locator('#expressions button[aria-pressed=true]').textContent(),name);
 }
 await page.locator('#left-eye').selectOption('Wide');await page.locator('#right-eye').selectOption('Half');
 assert.equal(await page.locator('[data-eye=L]:not([display=none])').getAttribute('data-variant'),'Wide');
 assert.equal(await page.locator('[data-eye=R]:not([display=none])').getAttribute('data-variant'),'Half');
 await page.locator('#mouth').selectOption('Teeth');
 await page.locator('#poses').getByRole('button',{name:'Wave',exact:true}).click();
 const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#export').click()]);
 const exported=fs.readFileSync(await download.path(),'utf8');
 assert(exported.includes('data-bone="forearm.R"'));assert(!exported.includes('data-overlay'));assert(exported.includes('data-mouth="Teeth"'));
 const standalone=await page.evaluate(xml=>{const d=new DOMParser().parseFromString(xml,'image/svg+xml');return {valid:!d.querySelector('parsererror'),active:d.querySelector('[data-mouth]:not([display=none])').getAttribute('data-mouth'),angle:d.getElementById('upper_arm.R').getAttribute('transform')}},exported);
 assert(standalone.valid);assert.equal(standalone.active,'Teeth');assert(standalone.angle.includes('115'));
 await page.locator('#wave-loop').click();await page.waitForTimeout(180);await page.locator('#stop-loop').click();
 const stopped=await page.evaluate(()=>window.ozLab.rig.angles['forearm.R']);await page.waitForTimeout(150);
 assert.equal(await page.evaluate(()=>window.ozLab.rig.angles['forearm.R']),stopped);
 await page.locator('#walk-loop').click();await page.waitForTimeout(150);await page.locator('#reset').click();
 assert.equal(await page.evaluate(()=>window.ozLab.rig.angles['upper_arm.R']),0);
 await page.locator('#poses').getByRole('button',{name:'Wave',exact:true}).click();
 await page.locator('#expressions').getByRole('button',{name:'Happy',exact:true}).click();
 if(process.env.OZ_SCREENSHOT)await page.screenshot({path:process.env.OZ_SCREENSHOT,fullPage:true});
 await page.setViewportSize({width:390,height:844});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'mobile width');
 await page.locator('#show-joints').uncheck();assert.equal(await page.locator('[data-overlay] circle').count(),0);
 assert.deepEqual(errors,[]);
 console.log('PASS: hierarchy, FK, 7 poses, 10 expressions, independent face swaps, SVG export, motion stop/reset, mobile layout.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
