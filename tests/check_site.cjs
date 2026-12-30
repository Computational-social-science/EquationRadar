/* Run with node tests/check_site.cjs. Supply PLAYWRIGHT_MODULE or install Playwright separately. */
"use strict";
const {strict: assert} = require("node:assert");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const home = pathToFileURL(path.join(__dirname, "..", "index.html")).href;

async function useAllMetrics(page) {
  return page.evaluate(() => {
    const dataset = JSON.parse(document.querySelector("#dataset").textContent);
    const select = document.querySelector("#panel");
    let visits = 0, totalRows = 0;
    const assert = (truth, reason) => { if (!truth) throw Error(reason); };
    for (const p of dataset.panels) {
      select.value = p.id;
      select.dispatchEvent(new Event("change", {bubbles:true}));
      assert(p.title === document.querySelector("#target").textContent, p.id);
      for (const [idx, m] of p.metrics.entries()) {
        const btns = document.querySelectorAll("#endpoints button");
        btns[idx].click();
        const cells = [...document.querySelectorAll("#rank-rows tr")];
        assert(cells.length === m.entries.length, "wrong rows " + p.id);
        assert(document.querySelector("#anchor").hash === "#board/" + p.id + "/" + m.id, p.id);
        assert(document.querySelector("#budget").textContent === p.budget, "budget");
        assert(document.querySelector("#caveat").textContent === p.caveat, "scope");
        for (const [i, row] of cells.entries()) {
          const r = m.entries[i];
          assert(row.cells[0].textContent === String(r.place), p.id + " rank");
          assert(row.cells[1].firstChild.textContent === r.name, p.id + " name");
          assert(row.cells[2].querySelector(".cell-value").textContent === r.text, p.id + " value");
          if (i) {
            const prev = m.entries[i-1];
            assert((m.direction === "higher" ? 1 : -1) * (prev.value - r.value) >= 0, p.id + " ordering");
            assert(r.place === (r.value === prev.value ? prev.place : i+1), "bad tie");
          }
        }
        visits++;
        totalRows += cells.length;
        assert(document.documentElement.scrollWidth <= innerWidth+1, "overflow " + p.id);
      }
    }
    return {visits, totalRows, agents:Object.keys(dataset.agents).length,
      panels:dataset.panels.length, papers:dataset.papers.length, tools:dataset.tools.length};
  });
}

async function exercise(browser, width) {
  const page = await browser.newPage({viewport:{width, height:900}, offline:true, reducedMotion:"reduce"});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", r => { if (/^https?:/.test(r.url())) errors.push(r.url()); });
  await page.goto(home);
  const q = s => page.locator(s);
  assert.equal(await q(".plots .point").count(), 16);
  await q("#noise button").last().click();
  assert.match(await q("#readout").innerText(), /0.83% vs 0.10%.*11.72% vs 74.38%/);
  await q("#play").click();
  assert.equal(await q("#play").getAttribute("aria-pressed"), "true");
  await q("#play").click();
  assert.equal(await q("#play").getAttribute("aria-pressed"), "false");
  const stats = await useAllMetrics(page);
  assert.equal(await q("#registry article").count(), stats.tools);
  await q("#query").fill("nonexistent-method-987");
  assert.equal(await q("#detail").isVisible(), false);
  await q("#clear").click();
  await q("#query").fill("L2G-SR");
  assert.equal(await q("#panel").inputValue(), "verifier");
  await q("#category").selectOption("Structure");
  assert.equal(await q("#rank-rows tr").count(), 2);
  await q("#clear").click();
  await q("#endpoints button").nth(1).focus();
  await page.keyboard.press("Enter");
  assert.equal(await q("#rank-rows th").first().evaluate(node => node.firstChild.textContent), "Operon");
  await q('#presets a[href*="/transform/"]').click();
  await page.waitForFunction(() => document.querySelector("#panel").value === "transform");
  assert.match(await q("#rank-rows tr").first().innerText(), /31.53%/);
  await q("#endpoints button").last().click();
  assert.match(await q("#rank-rows tr").first().innerText(), /PySR/);
  const resultLink = await q("#anchor").getAttribute("href");
  await page.goto(home + resultLink);
  await page.reload();
  assert.match(await q("#rank-rows tr").first().innerText(), /56.76%/);
  await q("#expand").click();
  assert.equal(await q(".paper").count(), stats.papers);
  await q("#agent-only").check();
  if (stats.agents > 6) await q("#expand").click();
  assert.equal(await q(".paper").count(), stats.agents);
  await q("#paper-query").fill("Xie");
  await q("#paper-xie summary").click();
  assert.match(await q("#paper-xie code").innerText(), /paper_agents\.py xie/);
  await q("#all-papers").click();
  await q("#level").selectOption("abstract");
  assert.equal(await q("#citations .meta a[href^='#board/']").count(), 0);
  await q("#all-papers").click();
  await q("#status").selectOption("Peer reviewed");
  await q("#expand").click();
  assert.equal(await q("#citations h3 a[href*='arxiv.org']").count(), 0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1), true);
  assert.deepEqual(errors, []);
  console.log("Checked width", width, stats);
  await page.close();
}

async function main() {
  const browser = await chromium.launch({headless:true,
    executablePath:process.env.EQUATIONRADAR_BROWSER || process.env.URD_BROWSER || undefined});
  try {
    for (const w of [1440, 900, 768, 390, 320]) await exercise(browser, w);
    const page = await browser.newPage({offline:true, javaScriptEnabled:false});
    await page.goto(home);
    assert.equal(await page.locator("noscript a").count(), 3);
    assert.equal(await page.locator(".plots svg").count(), 2);
    await page.close();
    console.log("Checked offline fallback.");
  } finally { await browser.close(); }
}
main().catch(e => { console.error(e); process.exitCode = 1; });
