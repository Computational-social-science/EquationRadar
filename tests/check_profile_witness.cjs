const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const projectRoot = path.resolve(__dirname, '..');
const partialPath = path.join(projectRoot, 'site', 'profile-witness.html');
const partial = fs.readFileSync(partialPath, 'utf8');
const articleHref = 'outputs/equation-evaluation-scales.md#one-profile-1024-possible-patterns';
const counts = [14, 8, 8, 8, 8, 2, 8, 8, 14, 8];

function documentFor(markup) {
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head><body><section id="positions">${markup}</section></body></html>`;
}

async function main() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.URD_BROWSER || undefined,
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
    await page.setContent(documentFor(partial));

    const witness = page.locator('section#positions details#profile-witness');
    assert.equal(await witness.count(), 1, 'profile witness details must be scoped under #positions');
    const buttons = witness.locator('button[data-bin]');
    assert.equal(await buttons.count(), 10, 'expected ten profile bins');
    assert.equal(await witness.locator('a[href]').evaluateAll((links, href) => links.some(link => link.getAttribute('href') === href), articleHref), true, 'expected article link');

    const initial = await page.evaluate(() => {
      const details = document.querySelector('section#positions details#profile-witness');
      return [...details.querySelectorAll('button[data-bin]')].map((button, index) => ({
        bin: button.dataset.bin,
        pressed: button.getAttribute('aria-pressed'),
        count: button.querySelector('.pw-count')?.textContent.trim(),
        sign: button.querySelector('.pw-sign')?.textContent,
        readout: document.querySelector('section#positions #pw-readout') !== null,
        index: index + 1,
      }));
    });
    assert.equal(initial.every((item, i) => item.bin === String(i + 1)), true, 'bins must be numbered 1 through 10');
    assert.equal(initial.every(item => item.pressed === 'false'), true, 'all bins must start unpressed');
    assert.equal(initial.every((item, i) => new RegExp(`^${counts[i]}(?:/26)?$`).test(item.count)), true, 'counts must match and remain visible');
    assert.equal(initial.every(item => item.sign === '−⅓'), true, 'all initial signs must be −⅓');
    assert.equal(initial.every(item => item.readout), true, 'readout must exist');

    const distinct = await page.evaluate(() => {
      const expected = [14, 8, 8, 8, 8, 2, 8, 8, 14, 8];
      const seen = new Set();
      for (let n = 0; n < 1024; n += 1) {
        const gray = n ^ (n >> 1);
        const flip = n === 0 ? -1 : Math.log2(n & -n);
        if (flip >= 0) document.querySelector(`section#positions button[data-bin="${flip + 1}"]`).click();
        const signs = [...document.querySelectorAll('section#positions button[data-bin]')].map((button, i) => {
          const on = Boolean(gray & (1 << i));
          const sign = on ? '+⅓' : '−⅓';
          if (button.getAttribute('aria-pressed') !== String(on)) throw new Error(`pressed state mismatch at ${i + 1}, state ${n}`);
          if (button.querySelector('.pw-sign')?.textContent !== sign) throw new Error(`sign mismatch at ${i + 1}, state ${n}`);
          if (Number.parseInt(button.querySelector('.pw-count')?.textContent.trim(), 10) !== expected[i]) throw new Error(`count changed at ${i + 1}, state ${n}`);
          return sign;
        }).join('|');
        if (seen.has(signs)) throw new Error(`duplicate orientation at state ${n}`);
        seen.add(signs);
      }
      return seen.size;
    });
    assert.equal(distinct, 1024, 'all 1024 orientations must be distinct');

    await witness.evaluate(details => { details.open = true; });
    await page.locator('section#positions button[data-bin="4"]').focus();
    await page.keyboard.press('Space');
    assert.equal(await page.locator('section#positions button[data-bin="4"]').getAttribute('aria-pressed'), 'true', 'keyboard activation should toggle the focused bin');
    assert.equal(await page.locator('section#positions button[data-bin="4"] .pw-sign').textContent(), '+⅓');

    for (const width of [320, 1100]) {
      await page.setViewportSize({ width, height: 900 });
      const bounds = await page.locator('section#positions').evaluate(section => ({
        left: section.getBoundingClientRect().left,
        right: section.getBoundingClientRect().right,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
      }));
      assert.ok(bounds.left >= -1 && bounds.right <= width + 1, `#positions bounds at ${width}px: ${JSON.stringify(bounds)}`);
      assert.ok(bounds.scrollWidth <= bounds.clientWidth + 1, `document overflow at ${width}px: ${JSON.stringify(bounds)}`);
    }

    const noJs = await browser.newPage({ javaScriptEnabled: false, viewport: { width: 1100, height: 900 } });
    await noJs.setContent(documentFor(partial));
    const noJsState = await noJs.locator('section#positions details#profile-witness').evaluate(details => ({
      fallback: details.textContent.trim(),
      usableButtons: [...details.querySelectorAll('button')].filter(button => !button.disabled && !button.hasAttribute('inert')).length,
      buttons: details.querySelectorAll('button').length,
    }));
    assert.ok(noJsState.fallback.length > 100, 'no-JS explanatory fallback must remain available');
    assert.equal(noJsState.usableButtons, 0, 'no-JS state must not expose usable inert buttons');
    await noJs.close();
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
