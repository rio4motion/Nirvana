/* Real Edge browser checks. Uses a test-owned loopback server and local clipboard. */
const {chromium}=require('../.tools/editor-qa/node_modules/playwright');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const path=require('node:path');
const fs=require('node:fs');
const root=path.resolve(__dirname,'..');

async function startServer(){
 const child=spawn(path.join(root,'.venv/Scripts/python.exe'),['-u','-X','utf8','-c','from nirvana.editor_server import serve; serve(0)'],{cwd:root,windowsHide:true});
 let output='';
 const url=await new Promise((resolve,reject)=>{
  const timeout=setTimeout(()=>{child.kill();reject(Error('Test server startup timed out: '+output));},15000);
  child.on('error',error=>{clearTimeout(timeout);reject(error);});
  child.on('exit',code=>{clearTimeout(timeout);reject(Error('Test server exited: '+code+' '+output));});
  child.stderr.on('data',data=>{output+=data;});
  child.stdout.on('data',data=>{output+=data;const match=output.match(/http:\/\/127\.0\.0\.1:\d+/);if(match){clearTimeout(timeout);resolve(match[0]);}});
 });
 return {child,url};
}

(async()=>{
 const server=await startServer();let browser;
 try{
  browser=await chromium.launch({channel:'msedge',headless:true});
  const context=await browser.newContext({viewport:{width:1100,height:850},permissions:['clipboard-read','clipboard-write']});
  const page=await context.newPage(),errors=[];
  page.on('pageerror',error=>errors.push(String(error)));
  let checks=0;
  const check=(condition,message)=>{assert.ok(condition,message);checks++;console.log('PASS '+message);};
  await page.goto(server.url);
  const source=page.locator('#source'),copy=page.locator('#copyLuau'),output=page.locator('#output'),notice=page.locator('#outputStatus');
  await page.waitForFunction(()=>document.querySelector('#source').value.includes('health'));
  check(await copy.isDisabled(),'Copy is visible and disabled before compilation');
  async function fill(text){await source.fill(text);await page.evaluate(()=>window.NirvanaEditor.update());}
  async function compile(text){await fill(text);await page.locator('#compile').click();await copy.waitFor({state:'visible'});await page.waitForFunction(()=>!document.querySelector('#copyLuau').disabled);}
  const program='remember height as 10\ncreate a part named pad\nmove pad to 0, height plus 5, 0\nanchor pad\nwhen player touches pad\ndamage player by 5\nend';
  await compile(program);
  const response=await page.request.post(server.url+'/api/compile',{data:{source:program,language:'en'}}),expected=(await response.json()).luau;
  check(await output.textContent()===expected,'Preview contains exact complete API result');
  check(await output.evaluate(e=>e.scrollHeight>e.clientHeight),'Generated preview actually scrolls');
  await output.evaluate(e=>{e.scrollTop=e.scrollHeight;e.setSelectionRange(0,30);});
  await copy.click();await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('Copied'));
  const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
  check(clipboard.replace(/\r\n/g,'\n')===expected,'Actual clipboard has all helpers and final lines despite scroll and partial selection (Windows line endings normalized)');
  check((await notice.innerText()).includes('entire'),'Copy confirmation is explicit');
  await source.fill(program+'\nshow 1');
  check(await copy.isDisabled()&&(await output.textContent())==='','Editing clears previous code and disables copy immediately');
  check((await notice.innerText()).includes('Source changed'),'Stale output explanation remains separate from assistance status');
  await compile(program);
  await fill('create a brick');await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('Compilation failed'));
  check(await copy.isDisabled()&&await output.isHidden()&&(await output.textContent())==='','Failed compilation leaves no stale program to copy');

  // A late successful response must not overwrite a newer failed compile.
  let held,release,completed;
  const captured=new Promise(resolve=>held=resolve),gate=new Promise(resolve=>release=resolve),done=new Promise(resolve=>completed=resolve);
  let first=true;
  const reorder=async route=>{
   if(!first)return route.continue();first=false;
   const response=await route.fetch();held();await gate;await route.fulfill({response});completed();
  };
  await page.route('**/api/compile',reorder);
  await fill(program);await page.locator('#compile').click();await captured;
  await fill('create a brick');await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('Compilation failed'));
  release();await done;await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  check(await copy.isDisabled()&&(await output.textContent())==='','Older successful response cannot replace newer failed compilation');
  await page.unroute('**/api/compile',reorder);

  // Source/language can also change while a compilation is pending.
  let holdLanguage,releaseLanguage,finishLanguage;
  const capturedLanguage=new Promise(resolve=>holdLanguage=resolve),languageGate=new Promise(resolve=>releaseLanguage=resolve),languageDone=new Promise(resolve=>finishLanguage=resolve);
  const late=async route=>{const response=await route.fetch();holdLanguage();await languageGate;await route.fulfill({response});finishLanguage();};
  await page.route('**/api/compile',late);
  await fill(program);await page.locator('#compile').click();await capturedLanguage;
  await page.locator('#language').selectOption('ro');releaseLanguage();await languageDone;
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  check(await copy.isDisabled()&&(await output.textContent())==='','Language change rejects an in-flight old-language result');
  check(await copy.innerText()==='Copiază tot codul Luau','Copy action is localized in Romanian');
  await page.unroute('**/api/compile',late);
  await compile('reține height ca 10\ncreează o piesă\nmută piesa numărul 1 la 0, height plus 5, 0\nancorează piesa numărul 1');
  await copy.click();await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('copiat'));
  check((await notice.innerText()).includes('Întregul'),'Romanian copy confirmation');
  await page.locator('#example').click();
  check(await copy.isDisabled()&&(await output.textContent())==='','Loading an example invalidates previous output');
  await page.locator('#language').selectOption('en');

  // Network failures and malformed success bodies must fail closed.
  await compile(program);
  const network=route=>route.abort();await page.route('**/api/compile',network);await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('unavailable'));
  check(await copy.isDisabled()&&(await output.textContent())==='','Network failure clears output and cannot masquerade as success');
  await page.unroute('**/api/compile',network);
  const malformed=route=>route.fulfill({status:200,contentType:'application/json',body:'{"luau":null}'});
  await page.route('**/api/compile',malformed);await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#outputStatus').textContent.includes('Compilation failed'));
  check(await copy.isDisabled(),'Malformed success payload does not enable copying');
  await page.unroute('**/api/compile',malformed);
  const errorMarkup=route=>route.fulfill({status:422,contentType:'application/json',body:JSON.stringify({error:'<img src=x onerror=alert(1)> failed'})});
  await page.route('**/api/compile',errorMarkup);await page.locator('#compile').click();
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('<img'));
  check(await page.locator('#status img').count()===0&&await copy.isDisabled(),'Server error markup remains text and leaves copying disabled');
  await page.unroute('**/api/compile',errorMarkup);

  // Fallback copies one complete hidden textarea, never a viewport selection.
  await compile(program);
  await page.evaluate(()=>{window.originalClipboard=Object.getOwnPropertyDescriptor(navigator,'clipboard');Object.defineProperty(navigator,'clipboard',{configurable:true,value:undefined});window.originalExec=document.execCommand.bind(document);document.execCommand=(command,...args)=>{if(command==='copy'){window.fallbackText=document.activeElement.value;window.fallbackSelection=[document.activeElement.selectionStart,document.activeElement.selectionEnd];return true;}return window.originalExec(command,...args);};});
  await copy.click();
  check(await page.evaluate(expected=>window.fallbackText===expected&&window.fallbackSelection[0]===0&&window.fallbackSelection[1]===expected.length,expected),'Fallback selects and copies the complete program');
  check(await page.locator('textarea:not(#source):not(#output)').count()===0,'Fallback temporary buffer is removed');
  await page.evaluate(()=>{document.execCommand=()=>false;});await copy.click();
  check((await notice.innerText()).includes('Copy failed'),'Clipboard rejection reports failure, never a false confirmation');
  await page.evaluate(()=>{document.execCommand=window.originalExec;if(window.originalClipboard)Object.defineProperty(navigator,'clipboard',window.originalClipboard);else delete navigator.clipboard;});

  // Generated text and diagnostics containing HTML are inert text.
  await compile('show "</pre><img src=x onerror=alert(1)><script>window.injected=true</script>"');
  check((await output.textContent()).includes('<img')&&await output.locator('img,script').count()===0&&!await page.evaluate(()=>window.injected),'Generated HTML-like strings cannot become DOM markup');
  await fill('create a part named "</pre><img src=x>"\nmove "</pre><img src=x>" to 0 height plus 5 0');
  check((await page.locator('#problem').innerText()).includes('commas')&&await page.locator('#problem img,#options img').count()===0,'Correction labels and diagnostics keep HTML-like object names inert');
  const bad='remember height as 10\ncreate a part\nmove part number 1 to 0 height plus 5 0';await fill(bad);
  check((await page.locator('#problem').innerText()).includes('commas'),'Coordinate error reaches the browser popup');
  await page.locator('#options button').filter({hasText:'0, height plus 5, 0'}).click();
  check((await source.inputValue()).endsWith('0, height plus 5, 0'),'Comma correction preserves the expression');
  await source.press('Control+z');check(await source.inputValue()===bad,'Coordinate correction is undoable');
  fs.mkdirSync(path.join(root,'.tools/editor-qa'),{recursive:true});
  await compile(program);await page.screenshot({path:path.join(root,'.tools/editor-qa/editor-v040-copy.png'),fullPage:true});
  check(errors.length===0,'No browser JavaScript errors: '+errors.join('\n'));
  console.log(`Stabilization browser checks: ${checks} passed, 0 failed. Real clipboard path plus simulated fallback/error paths.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
