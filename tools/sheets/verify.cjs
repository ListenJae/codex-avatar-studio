// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

"use strict";
const { unzipSync } = require("fflate");
const { readPsd } = require("ag-psd");
const { PDFDocument } = require("pdf-lib");
const { PNG } = require("pngjs");
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { readFileSync } = require("node:fs");
const { pathToFileURL } = require("node:url");
const { openBrowser, out, kit, editor, width, height } = require("./build.cjs");

function equalBytes(a, b, message) {
  assert.ok(a && b && Buffer.from(a).equals(b), message);
}
function checkDensity(png) {
  const found = [];
  for(let pos = 8;pos < png.length;pos += 12 + png.readUInt32BE(pos)){
    if(png.toString("ascii",pos+4,pos+8)==="pHYs"){
      found.push([png.readUInt32BE(pos+8),png.readUInt32BE(pos+12),png[pos+16]]);
    }
  }
  assert.deepEqual(found,[[11811,11811,1]]);
}
function checkPackage(archive, sheet) {
  const { file, vector } = sheet;
  const item = (folder, ext) => archive[`${kit}/${folder}/${file}.${ext}`];
  equalBytes(item("SVG", "svg"), Buffer.from(vector), `Stale vector for ${file}`);
  const data = Buffer.from(item("PNG", "png"));
  checkDensity(data);
  const png = PNG.sync.read(data);
  assert.deepEqual([png.width, png.height], [width, height]);
  assert.equal(png.data[3], 0);
  assert.ok(png.data.some((value, k) => k % 4 === 3 && value === 255));
  const psd = readPsd(item("PSD","psd"), {
    skipCompositeImageData: true, skipLayerImageData: true, skipThumbnail: true
  });
  assert.deepEqual([psd.width, psd.height], [width, height]);
  assert.equal(psd.imageResources.resolutionInfo.horizontalResolution, 300);
  assert.equal(psd.imageResources.resolutionInfo.verticalResolution, 300);
  assert.deepEqual(psd.children.map(l => l.name), [
    "Paper / 바탕","Guides / 기준선","Artwork / 원화","Labels / 항목","Notes / 메모"
  ]);
  assert.deepEqual(psd.children.map(l => l.right > l.left && l.bottom > l.top), [true,true,false,true,false]);
  assert.ok(!psd.children.some(l => l.hidden));
}
async function checkBrowser(page) {
  const sheets = await page.evaluate(() => {
    const results = [];
    const choices = document.querySelectorAll("#files button");
    for (const [i,button] of Array.from(choices).entries()) {
      button.click();
      const svg = document.querySelector("#sheet svg");
      const ids = Array.from(document.querySelectorAll("[id]"), el => el.id);
      if(new Set(ids).size !== ids.length) throw Error("Duplicate identifier");
      const text = Array.from(svg.querySelectorAll("text")).map(el => [el.textContent, el.getBBox()]);
      for (const [j,[label,r]] of text.entries()) {
        if (r.x < 30 || r.x + r.width > 2450 || r.y < 10 || r.y + r.height > 1740) {
          throw Error(`Label outside page ${i + 1}: ${label}`);
        }
        for (const [other,q] of text.slice(j+1)) {
          if (q.y < r.y + r.height && r.y < q.y + q.height && q.x < r.x + r.width && r.x < q.x + q.width) {
            throw Error(`Labels overlap on ${i + 1}: ${label}, ${other}`);
          }
        }
      }
      const boxes = panels(i);
      for (const [j,p] of boxes.entries()) {
        if (!/[가-힣]/.test(p.ko) || !/[A-Za-z]/.test(p.en) || p.w < 300 || p.h < 250) throw Error("Invalid panel");
        if (!text.some(([t]) => t === p.ko) || !text.some(([t]) => t === p.en)) throw Error("Missing panel name");
        if (boxes.slice(j+1).some(b => b.y < p.y+p.h && p.y < b.y+b.h && p.x < b.x+b.w && b.x < p.x+p.w)) {
          throw Error("Overlapping panels");
        }
      }
      results.push({ file: document.querySelector("#filename").textContent.split(".")[0],
        vector: artboard(i), cells: boxes.map(({ x,y,w,h }) => [x,y,w,h]) });
    }
    return results;
  });
  assert.equal(sheets.length, 10);
  assert.equal(new Set(sheets.map(s => s.file)).size, sheets.length);
  assert.deepEqual(sheets[3].cells, sheets[4].cells);
  for (const size of [1440,1090,860,751,610,390,320]) {
    await page.setViewportSize({width: size, height: 860});
    for (let i=0; i<sheets.length; i++) {
      const overflows = await page.evaluate(i => {
        turn(i);
        return document.documentElement.scrollWidth > innerWidth;
      },i);
      assert.equal(overflows,false,`Sheet ${i+1} overflows at ${size}px`);
    }
  }
  return sheets;
}

async function editAndExport(page) {
  const get = id => page.locator("#"+id);
  const download = async (button,name) => {
    const pending = page.waitForEvent("download", {timeout: 20000});
    await get(button).click();
    const file = await pending;
    assert.equal(file.suggestedFilename(),name);
    const bytes = readFileSync(await file.path());
    await file.delete();
    return bytes;
  };
  await page.setViewportSize({ width: 1340, height: 980 });
  await get("files").locator("button").nth(8).click();
  await get("side").selectOption("R");
  const marker = "A&B <title> 지우";
  await get("character").fill(marker);
  await get("revision").fill("r2");
  await get("note").fill("손바닥 / Palm");
  await get("guideToggle").uncheck();
  const art = new PNG({width: 32,height: 32});
  for (let i=0; i<art.data.length; i+=4) art.data.set([184,51,78,255], i);
  const source = { name:"swatch.png",mimeType:"image/png",buffer:PNG.sync.write(art) };
  const panel = get("spots").locator("button").first();
  const picker = page.waitForEvent("filechooser");
  await panel.click();
  await (await picker).setFiles(source);
  await get("inspector").waitFor();
  await panel.press("ArrowRight");
  await get("size").focus();
  await get("size").press("ArrowRight");
  assert.equal(await get("percent").textContent(),"101%");
  await get("fit").click();
  await get("sample").click();
  assert.equal(await get("spots").locator("button").count(),0);
  await get("sample").click();
  assert.equal(await get("character").inputValue(),marker);
  assert.equal(await get("side").inputValue(),"R");
  assert.equal(await page.locator("#sheet image").count(),1);
  assert.equal(await page.locator("#sheet #guides path").count(),0);
  await panel.press("ArrowRight");
  await get("size").press("ArrowRight");
  await page.locator("#swatches input").nth(4).fill("#d43956");
  await get("files").locator("button").first().click();
  await get("note").fill("Face / 얼굴");
  await get("files").locator("button").nth(8).click();
  const work=await download("saveProject","Avatar-Studio-Project-V2.json");
  const project=JSON.parse(work.toString("utf8"));
  assert.equal(project.format,"avatar-studio/sheets/2");
  assert.equal(Object.keys(project.sheets).length,10);
  assert.equal(project.sheets["09_hands"].images[0].dx,3);
  assert.equal(project.sheets["09_hands"].images[0].zoom,1.01);
  assert.equal(project.sheets["09_hands"].colors[4],"#d43956");
  assert.equal(project.sheets["01_face"].note,"Face / 얼굴");
  async function loadProject(buffer){
    const picker=page.waitForEvent("filechooser");
    await get("openProject").click();
    await (await picker).setFiles({name:"demo.json",mimeType:"application/json",buffer});
    await page.waitForFunction(()=>!document.getElementById("openProject").disabled);
  }
  await page.reload();
  assert.equal(await get("character").inputValue(),"");
  await loadProject(work);
  await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("Project opened"));
  assert.equal(await get("side").inputValue(),"R");
  assert.equal(await get("note").inputValue(),"손바닥 / Palm");
  assert.equal(await get("character").inputValue(),marker);
  assert.equal(await page.locator("#sheet image").count(),1);
  assert.equal(await get("guideToggle").isChecked(),false);
  equalBytes(work,await download("saveProject","Avatar-Studio-Project-V2.json"),"Save / open lost project data");
  await loadProject(Buffer.from(JSON.stringify({...project,format:"avatar-studio/sheets/1"})));
  assert.match(await get("status").textContent(),/V1 editor/);
  equalBytes(work,await download("saveProject","Avatar-Studio-Project-V2.json"),"V1 import replaced the current project");
  await get("note").fill("Keep this");
  page.once("dialog",dialog=>dialog.dismiss());
  await loadProject(work);
  assert.equal(await get("note").inputValue(),"Keep this");
  const bad=JSON.parse(work);
  bad.sheets["09_hands"].images[0].src="https://example.invalid/blocked.png";
  await loadProject(Buffer.from(JSON.stringify(bad)));
  await page.waitForFunction(()=>document.querySelector("#status").dataset.error==="true");
  assert.equal(await get("note").inputValue(),"Keep this");
  assert.equal(await page.locator("#sheet image").count(),1);
  page.once("dialog",dialog=>dialog.accept());
  await loadProject(work);
  assert.equal(await get("note").inputValue(),"손바닥 / Palm");
  await panel.click();
  await get("fit").click();
  const saved = await download("vector","09_hands_R.svg");
  const doc = saved.toString("utf8");
  assert.match(doc,/A&amp;B &lt;title&gt; 지우/);
  assert.ok(doc.includes(source.buffer.toString("base64")));
  const { firstX,firstY }=await page.evaluate(() => {
    const {x,y,w,h}=panels(8)[0];
    return {firstX:Math.round(2*x+w),firstY:Math.round(2*y+h)};
  });
  function colorAt(data) {
    checkDensity(data);
    const pic = PNG.sync.read(data);
    assert.deepEqual([pic.width,pic.height],[width,height]);
    const k=(firstY*width+firstX)*4;
    return Array.from(pic.data.slice(k,k+4));
  }
  assert.deepEqual(colorAt(await download("save","09_hands_R.png")), [184,51,78,255]);
  assert.equal(colorAt(await download("overlay","09_hands-overlay.png"))[3],0);
  await page.setViewportSize({width:320,height:750});
  await get("whichPanel").selectOption("0");
  assert.match(await get("panelAction").textContent(),/Edit/);
  await get("panelAction").click();
  await get("inspector").waitFor();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth>innerWidth), false);
  await get("remove").click();
  assert.equal(await page.locator("#sheet image").count(),0);
  assert.match(await get("panelAction").textContent(),/Add/);
  await get("pick").selectOption("2");
  assert.equal(await get("note").inputValue(),"");
  assert.equal(await get("character").inputValue(),marker);
}

async function verify() {
  const archive = unzipSync(readFileSync(join(out,kit+".zip")));
  const get = file => archive[`${kit}/${file}`];
  assert.equal(Object.keys(archive).filter(k => !k.endsWith('/')).length, 37);
  for (const name of ["MIT.txt", "Avatar-Studio-Template-1.0.txt"]) {
    assert.ok(get("LICENSES/" + name)?.length, "Missing " + name);
  }
  equalBytes(get("sheets.html"), readFileSync(editor), "Editor is out of date");
  equalBytes(get("START.md"), readFileSync(join(out,"README.md")), "Instructions differ");
  equalBytes(get("example/08_props-example.png"), readFileSync(join(out,"preview-v2.png")), "Example differs");
  const pdfBytes=readFileSync(join(out,kit+".pdf"));
  equalBytes(get(kit+".pdf"), pdfBytes, "Printable file differs");
  const pdf = await PDFDocument.load(pdfBytes);
  assert.equal(pdf.getPageCount(),10);
  assert.equal(pdf.getAuthor(),"ListenJae");
  assert.ok(pdf.getSubject().includes("Avatar Studio Template License 1.0"));
  for(const p of pdf.getPages()) {
    assert.ok(Math.abs(p.getWidth()*25.4/72-420)<.1 && Math.abs(p.getHeight()*25.4/72-297)<.1);
  }
  const browser = await openBrowser();
  try {
    const errors=[];
    const page = await browser.newPage({offline:true,permissions:[],acceptDownloads:true});
    page.on("request",req => {if(/^https?:/.test(req.url())) errors.push("Network request");});
    page.on("pageerror",error => errors.push(error.message));
    await page.goto(pathToFileURL(editor).href);
    await page.locator("#licenses > summary").click();
    await page.locator("#licenses details > summary").click();
    assert.equal(await page.locator("#terms").textContent(),
      Buffer.from(get("LICENSES/Avatar-Studio-Template-1.0.txt")).toString("utf8").trim());
    assert.equal(await page.locator("#licenses > pre").textContent(),
      Buffer.from(get("LICENSES/MIT.txt")).toString("utf8").trim());
    const sheets = await checkBrowser(page);
    equalBytes(get("example/08_props-example.svg"), Buffer.from(await page.evaluate(() =>
      artboard(7,demo,"all",true))), "Stale example");
    await editAndExport(page);
    assert.deepEqual(errors,[]);
    for (const sheet of sheets) checkPackage(archive,sheet);
    console.log("Passed: 10 bilingual sheets,",sheets.reduce((n,s) => n+s.cells.length,0),
      "panels, 7 widths, local project round-trip, PNG and SVG export, five PSD layers, A3 PDF and ZIP.");
  } finally {
    await browser.close();
  }
}
verify().catch(error => {console.error(error); process.exitCode=1;});
