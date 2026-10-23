/* Actual Edge UI checks against a test-owned loopback server; no Studio claim. */
const {chromium}=require('../.tools/editor-qa/node_modules/playwright');
const {spawn,execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const path=require('node:path');
const root=path.resolve(__dirname,'..');

async function startServer(){
 const child=spawn(path.join(root,'.venv/Scripts/python.exe'),['-u','-X','utf8','-c','from nirvana.editor_server import serve; serve(0)'],{cwd:root,windowsHide:true});
 let output='';
 const url=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{child.kill();reject(Error('Server timeout: '+output));},15000);
  child.on('error',reject);
  child.on('exit',code=>{clearTimeout(timer);reject(Error('Server exited: '+code+' '+output));});
  child.stderr.on('data',data=>output+=data);
  child.stdout.on('data',data=>{output+=data;const match=output.match(/http:\/\/127\.0\.0\.1:\d+/);if(match){clearTimeout(timer);resolve(match[0]);}});
 });
 return {child,url};
}

(async()=>{
 const server=await startServer();let browser;
 try{
  process.stdout.write(execFileSync(process.execPath,[path.join(root,'tools/verify_editor.cjs')],{cwd:root,env:{...process.env,NIRVANA_EDITOR_URL:server.url},windowsHide:true,encoding:'utf8',timeout:120000}));
  browser=await chromium.launch({channel:'msedge',headless:true});
  const context=await browser.newContext({permissions:['clipboard-read','clipboard-write'],viewport:{width:1100,height:850}});
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  let checks=0;const check=(condition,message)=>{assert.ok(condition,message);checks++;console.log('PASS '+message);};
  await page.goto(server.url);await page.waitForFunction(()=>document.querySelector('#source').value.includes('health'));
  const source=page.locator('#source'),kind=page.locator('#exampleKind'),copy=page.locator('#copyLuau');
  async function fill(text){await source.fill(text);await page.evaluate(()=>window.NirvanaEditor.update());}
  async function compile(){await page.locator('#compile').click();await page.waitForFunction(()=>!document.querySelector('#copyLuau').disabled);}
  await kind.selectOption('score');await page.locator('#example').click();
  await page.waitForFunction(()=>document.querySelector('#source').value.includes('leaderboard stat'));
  check((await source.inputValue()).includes('when player interacts with ScoreButton'),'English score example loads a complete event');
  await compile();const english=await source.inputValue();
  const expected=(await(await page.request.post(server.url+'/api/compile',{data:{source:english,language:'en'}})).json()).luau;
  check(await page.locator('#output').textContent()===expected&&expected.includes('_nv_stat_define'),'Score output matches complete generated server program');
  await copy.click();const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
  check(clipboard.replace(/\r\n/g,'\n')===expected,'Score clipboard includes every helper and final statement');
  await kind.selectOption('basics');check(await copy.isDisabled()&&await page.locator('#output').textContent()==='','Changing selected example invalidates prior output');
  await page.locator('#language').selectOption('ro');
  check(await kind.locator('option[value=score]').textContent()==='Buton interactiv de scor','Example selector localizes to Romanian');
  await kind.selectOption('score');await page.locator('#example').click();
  await page.waitForFunction(()=>document.querySelector('#source').value.includes('creează o statistică'));
  check((await source.inputValue()).includes('mărește scorul jucătorului Score cu 10'),'Romanian score example loads the supported syntax');
  await compile();check((await page.locator('#output').textContent()).includes('local _nv_ro = true'),'Romanian score example compiles with localized runtime');
  await page.locator('#language').selectOption('en');
  await fill('create instance folder named data\nchange data property ');
  check((await page.locator('#options').innerText())==='name','Folder completion offers only its supported scalar property');
  await fill('create instance int value named n\nchange n property value to ');
  const numeric=await page.locator('#options').innerText();check(numeric.includes('0')&&!numeric.includes('false'),'IntValue completion predicts numeric values');
  await fill('create a leaderboard stat named Score starting at 0\ncreate a part named pad\nwhen player touches pad\nincrease player stat S');
  check((await page.locator('#options').innerText()).includes('Score'),'Stat names complete in a player context');
  await fill('create instance folder named data\nchange data property transparency to 1');
  check(await page.locator('#highlights mark.error').innerText()==='transparency','Incompatible property highlights the property token');
  await fill('create instance foledr named data');
  check((await page.locator('#options').innerText()).includes('folder'),'Class spelling correction is available');
  await source.press('Enter');check(await source.inputValue()==='create instance folder named data','Class correction preserves the surrounding command');
  let release;const held=new Promise(resolve=>release=resolve);
  await page.route('**/api/example?**',async route=>{await held;await route.fulfill({json:{source:'create a part named obsolete'}});});
  await page.locator('#example').click();await source.fill('show "latest"');release();
  await page.unrouteAll({behavior:'wait'});
  check(await source.inputValue()==='show "latest"','A late example response cannot replace edited source');
  await kind.selectOption('score');await page.locator('#example').click();
  await page.waitForFunction(()=>document.querySelector('#source').value.includes('leaderboard stat'));
  await compile();await page.screenshot({path:path.join(root,'.tools/editor-qa/editor-m3-score.png'),fullPage:true});
  await page.setViewportSize({width:390,height:820});
  check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'New example selector fits a narrow browser viewport');
  check(errors.length===0,'M3 browser interaction raises no JavaScript errors');
  console.log(`M3 Edge browser: ${checks} checks passed. Server/UI checks are not Studio execution.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
