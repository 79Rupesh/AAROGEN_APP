// TEST ONLY. Synthetic patient on the runner's fresh Vite server.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
const fixture = JSON.parse(readFileSync(0,'utf8'));
assert.match(fixture.origin,/^http:\/\/127\.0\.0\.1:\d+$/);
const browser = await chromium.launch({headless:true});
try {
  const page = await browser.newPage({baseURL:fixture.origin});
  page.setDefaultTimeout(60000);
  let orders=0;
  const durations=[];
  page.on("requestfinished",req=>{
    if(!req.url().startsWith(fixture.origin+'/api/v1/'))return;
    if(req.method()==='POST' && req.url().endsWith('/payment-orders'))orders++;
    const ms=req.timing().responseEnd;
    if(ms>=0)durations.push(ms);
  });
  await page.goto('/login');
  await page.fill('#login-email',fixture.email);
  await page.fill('#login-password',fixture.password);
  await page.getByRole('button',{name:'Sign In',exact:true}).click();
  await page.waitForURL(u=>u.pathname==='/patient');
  const began=Date.now();
  await page.goto('/patient/billing');
  const pay=page.getByRole('button',{name:/TEST ONLY Pay/});
  await pay.waitFor();
  console.log('TEST ONLY patient invoice interactive ms',Date.now()-began);
  await page.locator('#sim-outcome').selectOption('FAILED');
  await pay.click();
  await page.getByText(/synthetic payment FAILED/).waitFor();
  await page.locator('#sim-outcome').selectOption('PENDING');
  await pay.click();
  const confirm=page.getByRole('button',{name:'Confirm Payment'});
  await confirm.waitFor();
  await page.reload();
  await confirm.click();
  await page.getByRole('button',{name:'View Receipt'}).click();
  await page.getByText('PAID',{exact:true}).waitFor();
  assert.equal(orders,2);
  durations.sort((a,b)=>a-b);
  console.log("TEST ONLY Chromium failed payment then pending reload and capture. API count",durations.length,
    "median ms",Math.round(durations[Math.floor(durations.length/2)]));
} finally { await browser.close(); }
