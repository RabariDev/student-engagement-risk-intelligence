// Optional UI smoke test using an installed Edge browser; no browser download.
// Install test tooling locally: node .tools/package/bin/npm-cli.js install --prefix .tools/browser playwright@1.56.1
const { chromium } = require('../.tools/browser/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');

async function main() {
  const output = path.resolve(__dirname, '../docs/screenshots');
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle', timeout: 120000 });
    await page.getByRole('heading', { name: 'Student Engagement Risk Intelligence', exact: true }).waitFor({ timeout: 120000 });
    await page.screenshot({ path: path.join(output, 'dashboard-desktop.png') });
    await page.getByText('Score a record with the versioned API', { exact: true }).click();
    await page.getByRole('button', { name: 'Estimate risk and explain', exact: true }).click();
    await page.getByRole('heading', { name: /Estimated dropout probability:/ }).waitFor({ timeout: 120000 });
    await page.setViewportSize({ width: 1440, height: 1600 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.locator('.admission-panel').screenshot({ path: path.join(output, 'admission-prediction.png') });
    await page.locator('#admission-input').fill('{"target":"Dropout"}');
    await page.getByRole('button', { name: 'Estimate risk and explain', exact: true }).click();
    await page.getByRole('alert').waitFor();
    const validationVisible = (await page.getByRole('alert').innerText()).includes('detail');
    if (!validationVisible) throw new Error('Validation feedback did not render');
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload({ waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Student Engagement Risk Intelligence', exact: true }).waitFor();
    await page.screenshot({ path: path.join(output, 'dashboard-mobile.png') });
    const widths = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
    if (errors.length) throw new Error(JSON.stringify(errors));
    if (widths.document > widths.viewport + 1) throw new Error(`Mobile page overflows: ${JSON.stringify(widths)}`);
    fs.writeFileSync(path.resolve(__dirname, '../reports/browser_check.json'), JSON.stringify({
      checked_at: new Date().toISOString(), browser: 'installed Microsoft Edge, headless',
      desktop: '1440x1100', mobile: '390x844', prediction_rendered: true,
      validation_error_rendered: true, page_errors: errors, mobile_width: widths,
      screenshots: ['dashboard-desktop.png', 'admission-prediction.png', 'dashboard-mobile.png'],
    }, null, 2));
    console.log('PASS: dashboard render, explained prediction, validation feedback and mobile layout');
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
