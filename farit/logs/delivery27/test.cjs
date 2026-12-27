const path=require("path"),assert=require("node:assert/strict");
const {chromium}=require(path.join(process.env.HOME,".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright"));
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({executablePath:"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",args:["--disable-background-networking","--no-first-run"]});
 try {
 const p=await browser.newPage({offline:true});
 const dir='farit/results/SDS-follow-up/';
 const errors=[];p.on("pageerror",e=>{errors.push(e.message);console.error(e.message)});p.setDefaultTimeout(3500);
 await p.goto(pathToFileURL(dir+'SDS_Research_Update_EXP16-27.html').href);
 console.log(await p.locator('output').allTextContents());
 await p.locator('.drawer').evaluateAll(ds=>ds.forEach(d=>d.open=true));
 const open=async id=>p.locator('#'+id+' > summary').click();
 await open('play');await p.locator('#play button').first().click();assert((await p.locator('#play').innerText()).includes('73918-26-4'));
 for(const id of ['cases16','cases17','diff17','diff18','edits20','edits22','order','heat']){
 await open(id);
 console.log(id,await p.locator('#'+id).evaluate(e=>{
 const sel=[...e.querySelectorAll('select')];let count=0;
 function check(i){if(i===sel.length){sel[0].dispatchEvent(new Event('change'));count++;return}
 for(let k=0;k<sel[i].length;k++){sel[i].selectedIndex=k;check(i+1)}}
 check(0);return count}));
 }
 await p.waitForTimeout(100);
 assert.equal(await p.locator('.matrix button').count(),400);
 await p.locator('.matrix button').nth(67).click();
 await open('quiz');for(let i=0;i<2;i++){await p.locator('#quiz button').nth(i).click();await p.locator('#quiz button').nth(4).click();console.log((await p.locator('#quiz').innerText()).slice(0,250))}
 await open('methods');
 const event=p.waitForEvent('download');await p.locator('#methods button').first().click();const dl=await event;console.log(dl.suggestedFilename());await dl.delete();
 await p.setViewportSize({width:390,height:810});
 for(const s of await p.locator('section').all()){
 await s.locator('.records > summary').click();await s.locator('.records button').last().click();await s.locator('input').fill('');
 }
 console.log(await p.evaluate(()=>[document.body.scrollWidth,Array.from(document.querySelectorAll('section'),x=>x.scrollWidth)]));
 assert.deepEqual(errors,[]);
 }finally {await browser.close()}
})();
