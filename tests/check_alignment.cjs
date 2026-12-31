/* Offline acceptance of the AMI comparison, including the released files. */
"use strict";
const {strict: assert} = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root = path.join(__dirname, "..");
const home = pathToFileURL(path.join(root, "index.html")).href;
const file = name => fs.readFileSync(path.join(root, name), "utf8");
const report = JSON.parse(file("data/phase1/alignment.json"));
const format = x => (x > 0 ? "+" : "") + x.toFixed(2).replace("-", "−");
const csv = file("data/phase1/alignment-offsets.csv").trim().split("\n").slice(1);
assert.equal(csv.length, 7);
assert(file("index.html").includes(file("assets/ami-alignment.svg").trim()));
for (const [i, row] of csv.entries()) {
  assert.deepEqual(row.split(",").map(Number),
    [i-3, report.natural.word.offsets[i], report.scenario.word.offsets[i]]);
}

async function transferCheck(page, js) {
  const data = JSON.parse(file("data/phase1/transfer.json"));
  const charts = page.locator("#transfer .ct-plot:visible svg");
  const views = [["A","all"],["W","all"],["A","clean"],["W","clean"]];
  const buttons = page.locator("#ct-tabs button");
  for (const [index,[name,subset]] of views.entries()) {
    if (js) await buttons.nth(index).click();
    else if (index) break;
    assert.equal(await charts.count(),1);
    assert(await charts.evaluate(el=>{
      const view=el.getBoundingClientRect();
      return [...el.querySelectorAll("text")].every(t=>{
        const r=t.getBoundingClientRect();
        return r.left>=view.left-1 && r.right<=view.right+1;
      });
    }));
    const rows=charts.locator("g > g");
    assert.equal(await rows.count(),7);
    for(let i=0;i<7;i++){
      const row=rows.nth(i);
      const text=await row.locator("text").allTextContents();
      for (const [col,mode] of ["raw","isolated"].entries()){
        const value=data.panels[mode][subset][name].groups[i].mean;
        assert(Math.abs(Number(text[col+1].replace("−","-"))-value)<.0500001);
      }
    }
  }
  if(js) await buttons.first().click();
  for(const id of ["transfer-tests","transfer-meetings"]){
    if(js) await page.locator('#transfer a[href="#'+id+'"]').click();
    else await page.locator('#'+id+' summary').click();
    assert(await page.locator("#"+id+" table").isVisible());
  }
  const body=page.locator("#transfer-tests tbody tr");
  assert.equal(await body.count(),8);
  for(const [index,[name,subset]] of views.entries()){
    for (const [col,mode] of ["raw","isolated"].entries()){
      const r=data.panels[mode][subset][name];
      const cells=await body.nth(index*2+col).locator("td").allTextContents();
      assert.equal(cells[1],String(r.n_supported));
      assert.equal(cells[2],r.positive+"/7");
      assert(Math.abs(Number(cells[3])-r.median)<.005001);
      assert.equal(cells[4],name==="A"?(r.complete?r.p.toFixed(5):"Incomplete"):"Descriptive");
    }
  }
  const meetings=page.locator("#transfer-meetings tbody tr");
  const ids=data.scope.held.flat();
  assert.equal(await meetings.count(),ids.length);
  for(const [i,k] of ids.entries()){
    const row=meetings.nth(i);
    assert((await row.locator("th").innerText()).includes(k));
    const cells=await row.locator("td").allTextContents();
    for (const [j,mode] of ["raw","isolated"].entries()){
      const c=data.meetings[k][mode].assignments[0].flagged;
      assert.equal(cells[j+1],c.matches+" / "+c.n.toLocaleString("en-US"));
      if (data.meetings[k][mode].A===null) assert.equal(cells[j+3],"Undefined");
    }
  }
  assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth + 1));
}

async function jointCheck(page, js) {
  const joint = JSON.parse(file("data/phase1/joint.json")).panels;
  const channels = JSON.parse(file("data/phase1/headset.json")).markers;
  const views = [joint.observed.all, joint.observed.clean, joint.delayed.all, joint.delayed.clean];
  const options = page.locator("#joint-tabs button");
  for (const [i, view] of views.entries()) {
    if (js) await options.nth(i).click();
    else if (i) break;
    const svg = page.locator(".joint-plot:visible svg");
    assert.equal(await svg.count(), 1);
    const marks = svg.locator("g");
    for (const [j, item] of Object.values(view.counts).entries()) {
      const mark = marks.nth(j);
      const rate = 100 * item.matches/item.n;
      assert(Math.abs(Number(await mark.locator("rect").getAttribute("width"))/98 - rate) < 1e-5);
      const x = Number((await mark.locator("path").last().getAttribute("d")).split(" ")[0].slice(1));
      assert(Math.abs((x-12)/98 - 100*item.expected/item.n) < 1e-5);
      assert((await mark.textContent()).includes(rate.toFixed(2)+"%"));
    }
    assert(await svg.evaluate(el => {
      const v = el.getBoundingClientRect();
      return [...el.querySelectorAll("text")].every(t => {
        const b = t.getBoundingClientRect();
        return b.left >= v.left-1 && b.right <= v.right+1;
      });
    }));
  }
  if (js) await options.first().click();
  for (const id of ["joint-tests","headsets"]) {
    if (js) await page.locator('#joint a[href="#'+id+'"]').click();
    else await page.locator("#"+id+" summary").click();
    assert(await page.locator("#"+id+" table").isVisible());
  }
  for (const [i,v] of views.entries()) {
    const expected = ["audio_only","transcript_only","paired"].flatMap(key=>{
      const c = v.contrasts[key];
      return [(c.observed>0?"+":"")+c.observed.toFixed(2), c.tail.p.toFixed(4)];
    });
    assert.deepEqual(await page.locator("#joint-tests tbody tr").nth(i).locator("td").allTextContents(), expected);
  }
  const rows = [channels.own,...channels.rotations,channels.mix];
  for (const [i,r] of rows.entries()) {
    assert.deepEqual(await page.locator("#headsets tbody tr").nth(i).locator("td").allTextContents(),
      [r.flagged.matches+" / "+r.flagged.n, "+"+r.adjusted_difference_per_10000.toFixed(2)]);
  }
}

async function check(browser, width, js) {
  const page = await browser.newPage({viewport: {width, height: 900}, offline: true,
    javaScriptEnabled: js, reducedMotion: "reduce"});
  const problems = [];
  page.on("pageerror", e => problems.push(e.message));
  page.on("request", r => { if (!r.url().startsWith("file:")) problems.push(r.url()); });
  await page.goto(home + "#transfer");
  await transferCheck(page,js);
  await page.goto(home + "#joint");
  await jointCheck(page, js);
  await page.goto(home + "#alignment");
  const section = page.locator("#alignment");
  assert.equal(await section.count(), 1);
  const scope = await section.innerText();
  for (const claim of ["7/8", "6/8", "23/28", "+176.23", "+63.82"]) assert(scope.includes(claim));
  if (js) {
    for (let i = 0; i < 7; i++) {
      await page.locator("#al-offsets button").nth(i).click();
      const output = await page.locator("#al-read").innerText();
      for (const k of ["natural", "scenario"]) assert(output.includes(format(report[k].word.offsets[i])));
      assert.equal(await page.locator('#al-offsets [aria-pressed="true"]').count(), 1);
    }
    await page.locator("#al-views button").nth(1).click();
    const mc = JSON.parse(file("data/phase1/conditional.json"));
    for (let i = 0; i < 7; i++) {
      await page.locator("#al-offsets button").nth(i).click();
      const output = await page.locator("#al-read").innerText();
      for (const m of ["audio", "delayed"]) assert(output.includes(format(mc.natural[m].all.observed[i])));
    }
    assert.equal(await page.locator("#al-export").getAttribute("href"), "assets/ami-sound.svg");
    await page.locator('a[href="#calibration"]').click();
    const dataRows = page.locator("#calibration tbody tr");
    assert.equal(await dataRows.count(), 6);
    const panels = [mc.natural.transcript, mc.scenario.transcript, mc.natural.audio,
                    mc.natural.short, mc.natural.long, mc.natural.delayed];
    for (const [i, panel] of panels.entries()) {
      const values = await dataRows.nth(i).locator("td").allTextContents();
      const expected = [panel.all, panel.clean].flatMap(a => [format(a.observed[3]),
        a.max7.exceedances.toLocaleString("en-US"), a.max7.p.toFixed(4)]);
      assert.deepEqual(values, expected);
    }
    await page.locator('a[href="#peak-study"]').click();
    assert.equal(await page.locator("#peak-study tbody tr").count(), 9);
    assert.match(await page.locator("#peak-study").innerText(), /0\.012170/);
    await page.locator("#al-views button").first().click();
    await page.locator("#al-play").click();
    await page.waitForFunction(() => document.querySelectorAll("#al-offsets button")[1].getAttribute("aria-pressed") === "true");
    await page.locator("#al-play").click();
    assert.equal(await page.locator("#al-play").innerText(), "Play");
    await page.locator('a[href="#al-checks"]').click();
  } else {
    assert.equal(await page.locator(".al-explore").isVisible(), false);
    await page.locator("#al-checks summary").click();
  }
  assert(await page.locator("#al-checks table").isVisible());
  const rows = page.locator("#al-checks tbody tr");
  assert.equal(await rows.count(), 6);
  for (const [i,key] of ["word","omit_issues","reverse_tie","casefold","segment","isolated"].entries()) {
    for (const [j,kind] of ["natural","scenario"].entries()) {
      const panel = report[kind];
      const m = key === "isolated" ? panel.word.isolated : panel[key].primary;
      const cell = await rows.nth(i).locator("td").nth(j).innerText();
      assert(cell.includes(format(m.median)) && cell.includes(m.positive + "/" + m.n));
    }
  }
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1));
  for (const view of js ? [0, 1] : [0]) {
    if (js) await page.locator("#al-views button").nth(view).click();
    assert(await page.locator(".al-plot:visible svg").evaluate(svg => {
      const b = svg.getBoundingClientRect();
      return [...svg.querySelectorAll("text")].every(t => {
        const r = t.getBoundingClientRect();
        return r.left >= b.left - 1 && r.right <= b.right + 1;
      });
    }));
  }
  assert.deepEqual(problems, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({headless:true, executablePath: process.env.URD_BROWSER});
  try {
    for (const width of [320,390,768,1024,1440]) await check(browser, width, true);
    await check(browser, 390, false);
    console.log("AMI transfer, joint views, channel controls, 7 shifts, 6 checks, offline controls and fallback passed.");
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
