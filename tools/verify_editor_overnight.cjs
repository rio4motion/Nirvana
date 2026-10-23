// Bounded real Edge checks. Source is compiled, never run in Roblox Studio.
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
  async function fill(value,start=value.length,end=start){await source.fill(value);await source.evaluate((e,s)=>e.setSelectionRange(...s),[start,end]);await page.evaluate(()=>window.NirvanaEditor.update());}
  async function compile(){await page.locator('#compile').click();await page.waitForFunction(()=>!document.querySelector('#copyLuau').disabled);}
  const header='create a function called doubleNumber that takes a number called value and gives back a number\nreturn value*2\nend\n';
  const answer=header+'run the function called doubleNumber with 5 and save the answer as doubledValue\nshow doubledValue';
  await fill(answer);await compile();
  check((await page.locator('#output').inputValue()).includes('local _nv_v2 = _nv_check(_nv_invoke'),'Answer capture compiles to Remember/Invoke');
  await copy.click();check((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n')===await page.locator('#output').inputValue(),'Captured-answer Luau copies in full');
  await fill(answer.replace('show doubledValue','show doubled'));
  check((await page.locator('#options').innerText()).includes('doubledValue'),'Saved result is suggested by its declared name');
  await source.press('Enter');check((await source.inputValue()).endsWith('show doubledValue'),'Enter accepts saved-result completion');
  await fill(header+'create a function called openDoor\nend\nrun the function called doubleNumber with ');
  check((await page.locator('#options').innerText()).includes('doubleNumber(')&&!(await page.locator('#options').innerText()).includes('openDoor('),'Function input suggestions preserve casing and exclude known wrong return types');
  await fill(header+'run the function called doubleNumber with "wrong" and save the answer as result');
  check((await page.locator('#status').innerText()).includes('needs number'),'Saved-result call explains incorrect input type');
  check(await page.locator('#highlights mark.error').innerText()==='"wrong"','Capture input diagnostic highlights the input only');
  check(await copy.isDisabled(),'Invalid source clears previously compiled Luau');
  await fill(header+'run the function called doubleNumber with 5 and save the answer as ');
  check((await page.locator('#problem').innerText()).includes('After and save'),'Incomplete answer name has a specific diagnostic');
  check(await page.locator('#options button').count()===0,'Answer-name position does not suggest unrelated inputs');
  await fill(answer);await compile();
  check(!(await page.locator('#highlights mark.error').count()),'Correcting capture clears the old error');
  await fill('create a function called openDoor\nend\nrun the function called openDoor and save the answer as result');
  check((await page.locator('#status').innerText()).includes('no answer'),'Nil-result capture explains that there is no answer');
  await fill('remember health as 100\nif health is gre');
  check((await page.locator('#options').innerText()).includes('greater than'),'Unrelated autocomplete is visible before indentation');
  await source.press('Tab');check((await source.inputValue()).endsWith('is gre    '),'Tab inserts four spaces without accepting autocomplete');
  await source.press('Control+z');check((await source.inputValue()).endsWith('is gre'),'Tab indentation is undoable');
  const nested='if true\n    if true\n        show 1\n    end\nend';
  const second=nested.indexOf('    if');
  await fill(nested,second, nested.indexOf('\nend'));
  await source.press('Tab');check((await source.inputValue()).includes('\n        if true\n            show 1\n        end'),'Tab indents every selected nested-block line');
  await source.press('Shift+Tab');check(await source.inputValue()===nested,'Shift+Tab restores selected block indentation');
  await fill('    show 1',9);await source.press('Shift+Tab');
  check(await source.inputValue()==='show 1','Shift+Tab removes leading indentation at a caret');
  check(await source.evaluate(e=>e.selectionStart)===5,'Dedenting keeps the caret beside the same text');
  await fill('  show 1');await source.press('Shift+Tab');check(await source.inputValue()==='show 1','Shift+Tab removes partial indentation');
  await fill('\tshow 1');await source.press('Shift+Tab');check(await source.inputValue()==='show 1','Shift+Tab removes an existing literal tab');
  await fill('show 1');await source.press('Shift+Tab');check(await source.inputValue()==='show 1','Shift+Tab leaves unindented source intact');
  await fill('show 1\nshow 2',0,7);await source.press('Tab');check(await source.inputValue()==='    show 1\nshow 2','A selection ending at the next line start indents only the selected line');
  await fill('remember health as 100\nshow he');await page.locator('#options button').filter({hasText:/^health$/}).click();
  check((await source.inputValue()).endsWith('show health'),'Mouse completion remains available');
  await source.evaluate(e=>e.style.tabSize='2');await fill('show 1');await source.press('Tab');
  check((await source.inputValue()).endsWith('show 1  '),'Tab follows the configured indentation width');
  await source.evaluate(e=>e.style.removeProperty('tab-size'));
  await fill('remember health as "okay"\nshow "healt" .. healt # healt');
  check(await page.locator('#highlights mark.error').innerText()==='healt','Quoted duplicate text does not capture the error highlight');
  await page.locator('#options button').filter({hasText:/^health$/}).click();
  check((await source.inputValue()).endsWith('show "healt" .. health # healt'),'Correction edits the identifier while preserving quoted text and comments');
  await page.locator('#language').selectOption('ro');
  const ro='creeaza o functie numita doubleNumber care primeste numar numit value si returneaza numar\nreturneaza value*2\nsfarsit\n';
  await fill(ro+'executa functia numita doubleNumber cu 5 si salveaza raspunsul ca doubledValue\nafiseaza doubledValue');await compile();
  check((await page.locator('#output').inputValue()).includes('local _nv_ro = true'),'Romanian capture without diacritics compiles');
  await fill(ro+'execută funcția numită doubleNumber cu 5 și salvează răspunsul ca doubledValue\nafișează doubledValue');await compile();
  check((await page.locator('#output').inputValue()).includes('_nv_invoke'),'Romanian capture with diacritics compiles');
  await fill(ro+'executa functia numita doubleNumber cu 5 si salveaza raspunsul ca doubledValue\nafiseaza doubled');
  await source.press('Tab');check((await source.inputValue()).endsWith('afiseaza doubled    '),'Romanian Tab also indents without accepting suggestions');
  check((await page.locator('#note').innerText()).includes('Shift+Tab'),'Keyboard guidance describes indentation in Romanian');
  await page.reload();await page.waitForFunction(()=>document.querySelector('#source').value.includes('health'));
  check((await page.locator('#note').innerText()).includes('Shift+Tab'),'Fresh editor load uses current keyboard guidance');
  check(errors.length===0,'No browser JavaScript errors');
  console.log(`Overnight Edge browser: ${checks} checks passed. No Studio execution.`);
 }finally{if(browser)await browser.close();server.child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
