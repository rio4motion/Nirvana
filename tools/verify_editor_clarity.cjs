// Real Edge regression checks; this does not execute code in Roblox Studio.
const {chromium}=require('../.tools/editor-qa/node_modules/playwright');
const {spawn,execFileSync}=require('node:child_process');
const path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
async function startServer(){
 const child=spawn(path.join(root,'.venv/Scripts/python.exe'),['-u','-X','utf8','-c','from nirvana.editor_server import serve; serve(0)'],{cwd:root,windowsHide:true});
 let output='';
 const url=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{child.kill();reject(Error(output||'Server timeout'));},15000);
  child.on('error',reject);child.on('exit',code=>{clearTimeout(timer);reject(Error('Server exited '+code+' '+output));});
  child.stderr.on('data',data=>output+=data);
  child.stdout.on('data',data=>{output+=data;const match=output.match(/http:\/\/127\.0\.0\.1:\d+/);if(match){clearTimeout(timer);resolve(match[0]);}});
 });return {child,url};
}
(async()=>{
 const server=await startServer();let browser;
 try{
  // Give the original UI suite a test-owned server and run it sequentially.
  process.stdout.write(execFileSync(process.execPath,[path.join(root,'tools/verify_editor.cjs')],{cwd:root,env:{...process.env,NIRVANA_EDITOR_URL:server.url},windowsHide:true,timeout:120000,encoding:'utf8'}));
  browser=await chromium.launch({channel:'msedge',headless:true});
  const context=await browser.newContext({permissions:['clipboard-read','clipboard-write'],viewport:{width:1200,height:900}});
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(String(e)));
  let checks=0;const check=(ok,message)=>{assert.ok(ok,message);checks++;console.log('PASS '+message);};
  await page.goto(server.url);await page.waitForFunction(()=>document.querySelector('#source').value.includes('health'));
  const source=page.locator('#source'),copy=page.locator('#copyLuau');
  async function fill(text){await source.fill(text);await page.evaluate(()=>window.NirvanaEditor.update());}
  async function compile(){await page.locator('#compile').click();await page.waitForFunction(()=>!document.querySelector('#copyLuau').disabled);}
  const header='create a function called doubleNumber that takes a number called value and gives back a number';
  await fill(header+'\nreturn val');
  check((await page.locator('#options').innerText()).includes('value'),'Natural input completes inside the function');
  await source.press('Enter');check((await source.inputValue()).endsWith('return value'),'Enter accepts the natural input name');
  const english=header+'\nreturn value*2\nend\nshow doubleNumber(7)';await fill(english);await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_functions.f1 = function'),'Instruction style compiles in the UI');
  await copy.click();check((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n')===await page.locator('#output').inputValue(),'Complete natural function output copies');
  await fill('the function doubleNumber with a number called value returns a number\nreturn value*2\nend\nshow doubleNumber(7)');await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_invoke'),'Descriptive style compiles in the UI');
  await fill('create a function called greetPlayer that takes text called playerName\nshow playerName\nend\nshow greetPlayer("A")');await compile();
  check((await page.locator('#output').inputValue()).includes('local _nv_result = nil'),'No-result declaration emits the explicit nil return');
  const bad='function TotalRewards with list returns number\nreturn 1\nend';await fill(bad);await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('failed'));
  check(await copy.isDisabled()&&(await page.locator('#status').textContent()).includes('forgot'),'Missing input name has a specific error and invalidates output');
  check(await page.locator('#highlights mark.error').count()===1,'Missing name receives a source highlight');
  await fill('remember settings as {}\nset the "Player Bonus" entry in settings to 1');await compile();
  check((await page.locator('#output').inputValue()).includes('"Player Bonus"'),'Natural dictionary key retains its quoted text');
  await page.locator('#language').selectOption('ro');
  await fill('creeaza o functie numita doubleNumber care primeste un numar numit value si returneaza un numar\nreturneaza value*2\nsfarsit\nafiseaza doubleNumber(7)');await compile();
  check((await page.locator('#output').inputValue()).includes('local _nv_ro = true'),'Romanian natural function compiles without diacritics');
  await fill('creeaza o functie numita f care primeste text numit playerName\nafiseaza player');
  check((await page.locator('#options').innerText()).includes('playerName'),'Romanian typed input completes in scope');
  await fill('retine settings ca {}\nseteaza intrarea Bonus din settings la 1');await compile();
  check((await page.locator('#output').inputValue()).includes('"Bonus"'),'Romanian dictionary entry syntax compiles');
  check(errors.length===0,'No JavaScript errors during clarity checks');
  console.log(`Clarity Edge browser: ${checks} checks passed. No Studio execution.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
