// Real Edge UI checks. This does not execute code in Roblox Studio.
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
  async function options(){return page.locator('#options').innerText();}
  await page.locator('#exampleKind').selectOption('systems');await page.locator('#example').click();
  await page.waitForFunction(()=>document.querySelector('#source').value.includes('function totalReward'));
  check((await source.inputValue()).includes('after 0.2 seconds'),'Systems example includes functions, collections and scheduling');
  await compile();const english=await source.inputValue();
  const expected=(await(await page.request.post(server.url+'/api/compile',{data:{source:english,language:'en'}})).json()).luau;
  check((await page.locator('#output').textContent())===expected&&expected.includes('PromptButtonHoldBegan'),'Complete compiled example includes hold handling and helpers');
  await copy.click();check((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n')===expected,'Clipboard includes the full systems program');
  check(await page.locator('#output').evaluate(el=>!el.readOnly),'Generated Luau can be edited as plain text');
  const draft=expected+'\n-- manual draft\n';await page.locator('#output').fill(draft);
  check((await page.locator('#outputStatus').textContent()).includes('not checked'),'Manual Luau edits are explicitly identified as unchecked');
  await copy.click();check((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n')===draft&&(await page.locator('#outputStatus').textContent()).includes('unchecked'),'Copy uses the complete edited Luau draft and keeps its unchecked status');
  await fill('remember scores as [10,20]\nshow scores[0]');await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('failed'));
  check(await copy.isDisabled()&&(await page.locator('#output').textContent())==='','Invalid indexing clears output and copying');
  check(await page.locator('#output').evaluate(el=>el.readOnly&&el.value===''),'Stale/manual output is cleared and editing disabled');
  check((await page.locator('#highlights mark.error').innerText()).includes('scores[0]'),'Collection error highlights its source instruction');
  await fill('remember scores as [10,20]\nshow sco');check((await options()).includes('scores'),'List variables complete in expressions');
  await fill('remember scores as [10,20]\nset sco');check((await options()).includes('scores['),'Indexed assignment completes collection targets');
  await fill('function double with number value returns number\nreturn value*2\nend\nshow dou');check((await options()).includes('double('),'Function calls complete after a declaration');
  await fill('function double with number value returns number\nreturn val');check((await options()).includes('value'),'Parameters complete inside their local scope');
  await fill('show math_a');check((await options()).includes('math_abs('),'Allowed native calls have completion');
  let assistRequests=0;
  await page.route('**/api/assist',async route=>{assistRequests++;await new Promise(resolve=>setTimeout(resolve,200));await route.continue();});
  await fill('remember health as 100\nincrease healt by 10');
  check(assistRequests===1&&(await page.locator('#detail').innerText()).includes('Did you mean'),'Slow identical assistance requests are shared and render the latest correction');
  await page.unrouteAll({behavior:'wait'});
  await fill('create a part named "Score Button"\nanchor the ');check((await options()).includes('"Score Button"'),'Quoted object names complete after an optional article');
  await fill('create a part named pad\nattach a prompt to pad\nset interaction cool');check((await options()).includes('cooldown'),'Cooldown command has completion');
  await fill('create a part named pad\nremember originalColor as color of pad\ncolor pad ori');check((await options()).includes('originalColor'),'Stored property values complete for restoration');
  await page.locator('#language').selectOption('ro');check(await copy.isDisabled(),'Language changes invalidate generated output');
  await page.locator('#example').click();await page.waitForFunction(()=>document.querySelector('#source').value.includes('functie totalReward'));
  check((await source.inputValue()).includes('dupa 0.2 secunde'),'Romanian example uses no-diacritic commands');
  await compile();check((await page.locator('#output').textContent()).includes('local _nv_ro = true'),'Romanian systems example compiles');
  await fill('creeaza o piesa numita "Usa Mare"\ncoloreaza "Usa Mare" rosu');await compile();
  check((await page.locator('#output').textContent()).includes('"Usa Mare"'),'Romanian natural commands preserve a quoted name');
  await fill('creeaza o lista numita Enemies\nadauga el');check((await options()).includes('elementul'),'Romanian collection command completes without diacritics');
  await page.locator('#example').click();await page.waitForFunction(()=>document.querySelector('#source').value.includes('functie totalReward'));await compile();
  await page.screenshot({path:path.join(root,'.tools/editor-qa/editor-sprint.png'),fullPage:true});
  await page.setViewportSize({width:390,height:820});check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Expanded example selector fits a narrow viewport');
  check(errors.length===0,'Sprint UI reports no JavaScript errors');
  console.log(`Sprint Edge browser: ${checks} checks passed. No Studio execution.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
