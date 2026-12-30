/* Render the existing offline research figure as a silent animation, PNG and one-page PDF.
   Run from the repository root after the offline evidence checks. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const sharp = require(process.env.URD_SHARP || "sharp");
const root = process.cwd();
const url = pathToFileURL(path.resolve(root, "index.html")).href;
const profile = path.resolve(root, "assets/speech-position.svg");
const out = path.resolve(root, "local/exports");
const shots = [];
const delays = [];
const W = 1112, H = 662;
const box = {x:0, y:0, width:W, height:H};
const methods = ["observed", "m2", "linear", "pysr", "aifeynman", "operon"];
const armLabel = {
  position:"Position and the speaker reference (M2)",
  crossings:"Adding the fraction of pairs that cross a main tier",
};
const css = [
  "*{box-sizing:border-box} html,body{margin:0!important;padding:0!important;overflow:hidden!important}",
  "#slide{position:fixed;inset:0;width:1112px;height:662px;z-index:10000;overflow:hidden;background:white;",
  "padding:28px 38px;color:#122f41;font:17px/1.38 Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}",
  "#slide .strap,#slide .credit {display:flex;align-items:baseline;justify-content:space-between}",
  "#slide .strap {color:#006b64;font-size:15px;font-weight:bold;letter-spacing:.55px}",
  "#slide h1{font:700 35px/1.14 Arial,Helvetica,sans-serif;letter-spacing:-.6px;margin:12px 0 4px;color:#122f41;max-width:none}",
  "#slide .question{font-size:20px;font-weight:500;color:#3d5967;padding:0 0 15px}",
  "#slide .credit {border-top:1px solid #9eafb6;padding-top:11px;font-size:15px;position:absolute;bottom:20px;left:38px;right:38px;color:#3c5865}",
  "#slide #position-viz{margin:0!important;font-size:17px;border:0;position:relative}",
  "#slide .pv-key-actions,#slide .pv-range-control,#slide .pv-toolbar,#slide .pv-inspect,#slide .pv-method input,",
  "#slide .pv-method[data-method=m1],#slide .pv-method[data-method=mean],#slide .pv-method[data-method=linear_no_position]{display:none}",
  "#slide .pv-method label>span:first-child{display:none}",
  "#slide .pv-body{padding:14px 0 0!important;display:grid;grid-template-columns:712px 1fr;gap:30px;align-items:start}",
  "#slide .pv-key{margin-top:4px} #slide .pv-method label{min-height:47px;grid-template-columns:34px 1fr;font-size:17px;gap:7px}",
  "#slide .pv-value{font-size:17px} #slide .pv-method[data-available=false] .pv-value{font-size:14px}",
  "#slide .pv-key-head{font-size:17px;padding:10px 0} #slide .pv-plot text{font-size:14px}",
  "#slide .pv-plot .pv-axis-title{font-size:15px} #slide .pv-plot .pv-tick{font-size:13px}",
  "#slide .pv-note{font-size:16px;position:absolute;top:398px;left:0;width:100%;color:#405865;line-height:1.4}",
  "#slide .compare{width:100%;height:410px;display:block;border-top:1px solid #cad7db;padding:12px 0}",
].join("\n");
async function frame(page, delay) {
  const info = await page.evaluate(() => {
    const root=document.getElementById("slide"), bottom=root.querySelector(".credit").getBoundingClientRect().top;
    const probe=[...root.querySelectorAll("h1,.strap,.question,.pv-key,.pv-note,.pv-value,.pv-method label,.compare")];
    return probe.filter(el => {
      const r=el.getBoundingClientRect();
      return r.width && (r.right>innerWidth-30 || r.left<29 || r.bottom>bottom-5 || el.scrollWidth>el.clientWidth+2);
    }).map(el => [el.className,el.textContent.slice(0,70),el.scrollWidth,el.clientWidth]);
  });
  assert.deepEqual(info,[],"slide overflow "+JSON.stringify(info));
  const png = await page.screenshot({clip:box, animations:"disabled"});
  shots.push(await sharp(png).removeAlpha().raw().toBuffer());
  delays.push(delay);
}
async function printStudy(browser) {
  const page=await browser.newPage({viewport:{width:692,height:1030},offline:true,reducedMotion:"reduce"});
  const issues=[];
  page.on("pageerror",error=>issues.push(error.message));
  page.on("request",r=>{if (r.url().startsWith("http")) issues.push(r.url())});
  await page.goto(url+"#positions");
  await page.emulateMedia({media:"print"});
  await page.locator("#positions .ep-print svg").waitFor({timeout:5000});
  const svg=fs.readFileSync(profile,"utf8");
  await page.evaluate(source=>{
    const section=document.getElementById("positions");
    const actual=section.querySelector(".ep-print svg");
    const expected=new DOMParser().parseFromString(source,"text/html").querySelector("svg");
    if (!actual.isEqualNode(expected)) throw new Error("The printed figure differs from the released SVG.");
    const printable=section.cloneNode(true);
    for (const el of printable.querySelectorAll("#position-viz,#ep-scores,script,noscript,.downloads,.study-path,#profile-witness")) el.remove();
    for (const a of printable.querySelectorAll("a[href]")) {
      // Avoid exposing local paths via a PDF annotation.
      const path=a.getAttribute("href");
      if (!/^(data|outputs|docs)\//.test(path)) throw new Error("Unexpected evidence link");
      a.href="https://github.com/Computational-social-science/EquationRadar/blob/main/"+path;
    }
    document.body.replaceChildren(printable);
    document.title="EquationRadar | Adjacent word repeats in 60 human speech recordings";
  },svg);
  await page.addStyleTag({content:[
    "@page{size:A4;margin:13.5mm}",
    "html,body{padding:0!important;margin:0!important;color:#122f41}",
    "#positions{display:block;width:183mm!important;max-width:none!important;margin:0!important;padding:4.2mm 0 0!important;break-before:auto!important}",
    "#positions .heading{margin-bottom:2.5mm}",
    "#positions h2{font-size:20pt;line-height:1.15;letter-spacing:-.45pt}",
    "#positions .ep-intro{display:block;margin:.3em 0}",
    "#positions .ep-intro p{font-size:10pt;line-height:1.4;margin:.48em 0}",
    "#positions .ep-insight{font-size:9.5pt;line-height:1.32;padding:2.1mm 2.7mm}",
    "#positions .ep-print{margin:3mm 0}",
    "#positions .ep-print p{font-size:9.2pt;line-height:1.35;margin:1.8mm 0}",
    "#positions .ep-print .ep-credit{font-size:8.5pt;color:#465866;border-top:1px solid #94aab6;padding-top:1.8mm}",
    "#positions a{color:#006b64;text-decoration:underline}",
  ].join("\n")});
  await page.evaluate(()=>document.fonts.ready);
  const height=await page.locator("#positions").evaluate(s=>s.getBoundingClientRect().height);
  assert(height>500 && height<=270*96/25.4, "Print content height in pixels "+height);
  const file=path.join(out,"speech-position.pdf");
  const pdf=await page.pdf({path:file,format:"A4",printBackground:true,preferCSSPageSize:true,tagged:true});
  assert.equal((pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)||[]).length,1,"Expected one A4 page");
  assert(!pdf.includes("file:///"), "No workstation path in the PDF");
  assert.deepEqual(issues,[]);
  console.log("One-page PDF",pdf.length,"bytes");
  await page.close();
}
async function make(browser) {
  const page=await browser.newPage({viewport:{width:W,height:H},offline:true,reducedMotion:"reduce"});
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if (r.url().startsWith("http")) errors.push(r.url());});
  await page.goto(url+"#positions/reserved/position/301211/rate/"+methods.join(","));
  await page.locator(".pv-hit").waitFor({timeout:5000});
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  await page.addStyleTag({content:css});
  await page.evaluate(() => {
    const stage=document.createElement("div");
    stage.id="slide";
    stage.innerHTML='<div class="strap"><span>EQUATIONRADAR &nbsp; / &nbsp; HUMAN SPEECH</span><span id="cut"></span></div>'+
      '<h1>Where do adjacent words repeat?</h1><div class="question"></div>'+
      '<div class="credit"><span>Santa Barbara Corpus of Spoken American English · 46 recordings for fitting, 14 for comparison</span>'+
      '<span id="which">First scheduled seed · 301211</span></div>';
    stage.append(document.getElementById("position-viz"));
    document.body.replaceChildren(stage);
    document.documentElement.scrollTop=0;
    const field=stage.querySelector('[data-method="m2"].pv-method label span:last-child');
    field.textContent="M2 reference";
    stage.querySelector(".pv-key-head strong").textContent="Per 10,000 pairs";
  });
  await page.waitForFunction(()=>document.querySelector(".pv-plot").getAttribute("width")==="712");
  await page.evaluate(()=>document.fonts.ready);
  for (const [index,arm] of Object.keys(armLabel).entries()) {
    await page.evaluate(arm=>{
      const input=document.querySelector(".pv-arm");
      input.value=arm; input.dispatchEvent(new Event("change",{bubbles:true}));
    },arm);
    await page.evaluate(([n,question])=>{
      document.getElementById("cut").textContent="0"+n+"  /  03     ·     MEANS ACROSS 14 RECORDINGS";
      document.querySelector(".question").textContent=question;
    },[index+1,armLabel[arm]]);
    for (let bin=1;bin<=10;bin++) {
      const visible=await page.evaluate(bin=>{
        const x=document.getElementById("pv-scrub");
        x.value=String(bin);
        x.dispatchEvent(new Event("input",{bubbles:true}));
        return [document.querySelector(".pv-key-bin").textContent,
          document.querySelectorAll(".pv-trace").length,document.querySelector(".pv-note").textContent];
      },bin);
      assert.equal(visible[0],"Bin "+bin);
      assert.ok(visible[1]>=2);
      await frame(page,bin===1?1650:bin===10?1950:740);
    }
  }
  const picture=fs.readFileSync(profile,"utf8");
  await page.evaluate(svg=>{
    document.getElementById("cut").textContent="03  /  03     ·     CHECK EVERY RECORDING";
    document.querySelector("#slide h1").textContent="How much error disappears in the average?";
    document.querySelector(".question").textContent="Each line joins the error on ten averages to the error on all 140 individual rates.";
    document.getElementById("which").textContent="Exploratory · Part 4";
    const fig=new DOMParser().parseFromString(svg,"image/svg+xml").documentElement;
    for(const panel of fig.querySelectorAll("#panel-a,#panel-b")) panel.remove();
    fig.setAttribute("viewBox","0 174 519 179");
    fig.setAttribute("class","compare");
    fig.removeAttribute("width");fig.removeAttribute("height");
    document.getElementById("position-viz").replaceWith(document.importNode(fig,true));
  },picture);
  await frame(page,6000);
  assert.deepEqual(errors,[]);
  const movie=await sharp(Buffer.concat(shots),{raw:{width:W,height:H*shots.length,channels:3,pageHeight:H}})
    .gif({loop:0,delay:delays,dither:0,effort:6,colours:256}).toBuffer();
  const info=await sharp(movie,{animated:true}).metadata();
  assert.deepEqual([info.pages,info.width,info.pageHeight,info.delay],[21,W,H,delays]);
  fs.mkdirSync(out,{recursive:true});
  fs.writeFileSync(path.join(out,"speech-position.gif"),movie);
  console.log("Local animation",info.pages,"frames",delays.reduce((a,b)=>a+b)/1000,"seconds",movie.length,"bytes");
  await page.close();
  const view=await browser.newPage({viewport:{width:1557,height:1059},offline:true});
  await view.goto(pathToFileURL(profile).href);
  await view.evaluate(()=>{const svg=document.documentElement;svg.setAttribute("width","1557");svg.setAttribute("height","1059");});
  await view.evaluate(()=>document.fonts.ready);
  await view.screenshot({path:path.join(out,"speech-position.png")});
  await view.close();
  await printStudy(browser);
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.URD_BROWSER || undefined});
  try {await make(browser);} finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
