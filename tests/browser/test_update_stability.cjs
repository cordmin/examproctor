const assert=require('node:assert/strict');const path=require('node:path');const {pathToFileURL}=require('node:url');const {chromium}=require('playwright');
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true});try{
 for(const [width,height] of [[1024,640],[1280,800],[1600,1000]]){
  const page=await browser.newPage({viewport:{width,height}});await page.goto(pathToFileURL(path.join(__dirname, '..', '..', 'src','index.html')).href);
  await page.evaluate(()=>{window.pywebview={api:{get_version:async()=>'1.2.3',check_update:async()=>({available:false,status:'development'}),install_update:()=>new Promise(resolve=>window.resolveInstall=resolve)}};openAboutModal();});await page.waitForFunction(()=>!document.getElementById('about-check').disabled);
  const bounds=locator=>locator.evaluate(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]});
  const about=page.locator('.about-panel');const original=await bounds(about);
  for(const status of ['latest','error','development']){
   await page.evaluate(()=>window.pywebview.api.check_update=()=>new Promise(resolve=>window.resolveCheck=resolve));
   await page.locator('#about-check').click();assert.deepEqual(await bounds(about),original,'Pending update check changes modal geometry');
   await page.evaluate(status=>window.resolveCheck({available:false,status}),status);await page.waitForFunction(()=>!document.getElementById('about-check').disabled);
   assert.deepEqual(await bounds(about),original,`Status ${status} changes modal geometry`);
  }
  await page.locator('#about-modal .modal-close').click();
  await page.evaluate(()=>askUpdate({current:'v1.2.2',version:'v1.2.3',notes:['[변경] 첫째 줄','둘째 줄']}));await page.waitForTimeout(180);
  // 안내 글과 진행 막대는 버전·내역 아래에 차례로 놓인다. 상태가 바뀌어도 창 너비는 그대로, 겹치거나 넘치지 않는다.
  const update=page.locator('#update-modal > div');const panelWidth=(await bounds(update))[2];
  const even=async state=>{
   const s=await page.evaluate(()=>{const r=e=>e.getBoundingClientRect();const v=r(document.getElementById('update-from').parentElement),n=document.getElementById('update-notes-box'),m=r(document.getElementById('update-modal-message')),p=document.getElementById('update-download-progress'),f=r(document.getElementById('update-modal-ok').parentElement);
    const order=[v.bottom];if(!n.classList.contains('hidden'))order.push(r(n).top,r(n).bottom);order.push(m.top,m.bottom);if(!p.classList.contains('hidden'))order.push(r(p).top,r(p).bottom);order.push(f.top);return order;});
   assert.ok(s.every((y,i)=>!i||y>=s[i-1]),`${state} ${JSON.stringify(s)}`);assert.equal((await bounds(update))[2],panelWidth,`${state} changes modal width`);};
  assert.deepEqual(await page.locator('#update-notes li').allTextContents(),['첫째 줄','둘째 줄']);
  await even('ready');
  await page.locator('#update-modal-ok').click();await even('downloading');
  await page.evaluate(()=>window.resolveInstall({success:false,error:'테스트 다운로드 실패'}));await page.waitForFunction(()=>!document.getElementById('update-modal-ok').disabled);
  await even('failure');
  await page.locator('#update-modal-ok').click();await page.evaluate(()=>window.resolveInstall({success:true}));await page.waitForFunction(()=>document.getElementById('update-modal-message').textContent.includes('설치를 시작했습니다'));
  await even('success');await page.close();
 }
 console.log('PASS: about check idle/pending/latest/error and update ready/downloading/retry/success keep width and message order at 3 window sizes');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
