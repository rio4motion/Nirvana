// Real Edge checks against a temporary server. No Roblox Studio execution.
const {chromium}=require('../.tools/editor-qa/node_modules/playwright');
const {spawn}=require('node:child_process');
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
  browser=await chromium.launch({channel:'msedge',headless:true});
  const context=await browser.newContext({permissions:['clipboard-read','clipboard-write'],viewport:{width:1200,height:900}});
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(String(e)));
  let checks=0;const check=(ok,message)=>{assert.ok(ok,message);checks++;console.log('PASS '+message);};
  await page.goto(server.url);await page.waitForFunction(()=>document.querySelector('#source').value.includes('health'));
  const source=page.locator('#source'),copy=page.locator('#copyLuau');
  async function fill(text){await source.fill(text);await page.evaluate(()=>window.NirvanaEditor.update());}
  async function compile(){await page.locator('#compile').click();await page.waitForFunction(()=>!document.querySelector('#copyLuau').disabled);}
  const greet='create a function called greetPlayer that takes text called playerName\nshow playerName\nend\n';
  await fill(greet+'run the function called gre');
  check((await page.locator('#options').innerText()).includes('greetPlayer'),'Natural call suggests the declared function with its original spelling');
  await source.press('Enter');check((await source.inputValue()).endsWith('called greetPlayer'),'Enter accepts the function name');
  await fill(greet+'run the function called greetPlayer with "Alex"');await compile();
  const luau=await page.locator('#output').inputValue();
  check(luau.includes('_nv_invoke(_nv_ctx, _nv_functions.f1'),'Natural typed call compiles through Invoke');
  await copy.click();check((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n')===luau,'Copy includes the complete natural-call program');
  await fill(greet+'greetPlayer("Alex")');await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_invoke(_nv_ctx, _nv_functions.f1'),'Standalone compact call compiles');
  await fill('create a function called openDoor\nshow "Opening door!"\nend\nrun the function called openDor');
  check((await page.locator('#status').textContent()).includes("couldn't find"),'Unknown function has the specific call diagnostic');
  const correction=page.locator('#options button').filter({hasText:/^openDoor$/});await correction.click();await compile();
  check((await source.inputValue()).endsWith('called openDoor'),'Validated declaration-name correction produces a working call');
  await fill(greet+'run the function called greetPlayer');await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('failed'));
  check(await copy.isDisabled()&&(await page.locator('#status').textContent()).includes('playerName'),'Missing input identifies the declared input and invalidates output');
  await fill(greet+'run the function called greetPlayer with 10');
  check((await page.locator('#status').textContent()).includes('needs text'),'Incorrect type receives the input-specific explanation');
  check(await page.locator('#highlights mark.error').innerText()==='10','Incorrect input highlights only its value');
  const reward='remember amount as 10\nremember playerName as "Alex"\ncreate a function called giveReward that takes text called who and number called count\nend\n';
  await fill(reward+'run the function called giveReward with ');
  check((await page.locator('#options').innerText()).includes('playerName')&&!(await page.locator('#options').innerText()).includes('amount'),'First input suggestions use its declared text type');
  await fill(reward+'run the function called giveReward with "Alex", ');
  check((await page.locator('#options').innerText()).includes('amount')&&!(await page.locator('#options').innerText()).includes('playerName'),'Suggestions after a comma use the next input type');
  await fill(reward+'run the function called giveReward with "Alex", amount');await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_invoke'),'Comma-separated multiple inputs compile in the UI');
  await fill(reward+'run the function called giveReward with "Alex",,10');
  check((await page.locator('#status').textContent()).includes('Separate inputs with commas'),'Invalid separators are rejected in live analysis');
  await page.locator('#language').selectOption('ro');
  const ro='creeaza o functie numita greetPlayer care primeste text numit playerName\nafiseaza playerName\nsfarsit\n';
  await fill(ro+'executa functia numita gr');
  check((await page.locator('#options').innerText()).includes('greetPlayer'),'Romanian completion preserves the English identifier');
  await fill(ro+'executa functia numita greetPlayer cu "Alex"');await compile();
  check((await page.locator('#output').inputValue()).includes('local _nv_ro = true'),'Romanian no-diacritic call compiles');
  await fill(ro+'execută funcția numită greetPlayer cu "Alex"');await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_invoke'),'Romanian diacritic call compiles');
  check(errors.length===0,'No browser JavaScript errors');
  console.log(`Function-call Edge browser: ${checks} checks passed. No Studio execution.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
