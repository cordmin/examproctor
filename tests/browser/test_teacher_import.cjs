// 명단 불러오기: 빈 명단은 바로 채우고, 명단이 있으면 묻고 나서 바꾼다(덧붙이지 않는다).
const assert=require('node:assert/strict');const path=require('node:path');const {pathToFileURL}=require('node:url');const {chromium}=require('playwright');
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true});try{
 const page=await browser.newPage({viewport:{width:1280,height:800}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(__dirname,'..','..','src','index.html')).href);
 await page.evaluate(()=>{sanitizeAppData(appData);appData.teachers=[];window.uploaded=[];window.pywebview={api:{upload_excel:async()=>({success:true,teachers:structuredClone(uploaded)}),set_setting:async()=>({success:true})}};});
 const names=()=>page.evaluate(()=>appData.teachers.map(t=>t.name));
 const upload=async list=>{await page.evaluate(list=>{uploaded=list.map(name=>({name,subject:'',homeroom:'',notes:''}));document.getElementById('btn-upload-csv').click();},list);await page.waitForTimeout(150);};
 await upload(['가','나']);
 assert.deepEqual(await names(),['가','나']);assert.equal(await page.locator('#confirm-modal').isVisible(),false);
 await page.evaluate(()=>appData.teachers[0].absences={p1:{type:'ALL',target:''}});
 await upload(['다','라','마']);
 assert.equal(await page.locator('#confirm-modal').isVisible(),true);
 assert.match(await page.locator('#confirm-modal-msg').innerText(),/지금 명단 2명을 지우고 새 명단 3명으로/);
 await page.locator('#confirm-modal-cancel').click();assert.deepEqual(await names(),['가','나']);
 await upload(['다','라','마']);await page.locator('#confirm-modal-btn').click();await page.waitForTimeout(100);
 assert.deepEqual(await names(),['다','라','마']);
 assert.ok(await page.evaluate(()=>appData.teachers.every(t=>t.id && !Object.keys(t.absences).length)));
 await upload([]);
 assert.equal(await page.locator('#confirm-modal').isVisible(),false);assert.deepEqual(await names(),['다','라','마']);
 assert.deepEqual(errors,[]);console.log('PASS: empty list fills, existing list asks first, cancel keeps, replace drops old absences, empty file refused');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
