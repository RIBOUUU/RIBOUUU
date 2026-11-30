const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1080 } });
  await p.goto('file://' + process.argv[2]); await p.waitForTimeout(2500); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: process.argv[3], clip: { x: 0, y: 0, width: 1080, height: 1080 } }); await b.close(); })();
