import {chromium} from 'playwright';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const b=await chromium.launch({channel:'chrome',headless:true});
try{
 const page=await b.newPage({offline:true});
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(process.argv[2]).href);
 const first=page.locator('table').first();
 assert.equal(await first.locator('tbody tr').count(),69);
 await page.fill('#q','Misty Lake');
 assert.equal(await first.locator('tbody tr:visible').count(),1);
 await page.fill('#q','');
 await first.getByText('Views',{exact:true}).click();
 assert.equal(await first.locator('tbody tr').first().locator('td').nth(2).textContent(),'57');
 await page.selectOption('#casepick','Upside');
 assert.equal(await page.locator('table').last().locator('tbody tr:visible').count(),5);
 for(const width of [390,1400]){
   await page.setViewportSize({width,height:880});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 assert.deepEqual(errors,[]);
 console.log('Dashboard controls and desktop/mobile widths verified');
}finally{await b.close()}
