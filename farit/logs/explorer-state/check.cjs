const path=require("path"),assert=require("node:assert/strict");
const {chromium}=require(path.join(process.env.HOME,".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright"));
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({executablePath:"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",args:["--disable-background-networking","--no-first-run"]});
 try {
 const p=await browser.newPage({offline:true});
const url=pathToFileURL('farit/results/research_explorer.html').href;
const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
p.setDefaultTimeout(4500);
async function view(v,n='project'){
 await p.goto(url+'#entity='+n+'&view='+v);
 await p.locator('main[data-view='+v+'] .research').waitFor();
}
await view('catchup');
await p.getByText('Отметить всё прочитанным',{exact:true}).click();
await p.reload();
await p.getByText('Новых версий материалов нет.').waitFor();
await p.evaluate(()=>{let k='sds.explorer.read.v2',x=JSON.parse(localStorage[k]);x.marks[Object.keys(x.marks).find(f=>f.includes('EXP-26'))]='old';localStorage[k]=JSON.stringify(x)});
await p.reload();await p.locator('.research article h3').filter({hasText:'EXP-26'}).first().waitFor();
for(const width of [1440,390]){
 await p.setViewportSize({width,height:860});
 for(const v of ['claims','git','catchup']){
  await view(v);
  console.log(v,width,await p.locator('.pulse').innerText());
  assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
 }
}
await view('claims','experiment.exp26');
assert.equal(await p.locator('.research input').inputValue(),'EXP-26');
await p.getByText('Git',{exact:true}).last().click();
await p.locator('main[data-view=git] .research').waitFor();
assert((await p.locator('.research').innerText()).includes('EXP-26'));
assert.deepEqual(errors,[]);
}finally {await browser.close()}
})();
