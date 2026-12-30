// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

"use strict";

// Only the public editor, guide, sheet assets and their notices enter the kit.
const { chromium } = require("playwright-core");
const { PDFDocument, PDFName } = require("pdf-lib");
const { writePsdBuffer } = require("ag-psd");
const { PNG } = require("pngjs");
const { zipSync } = require("fflate");
const { readFileSync, existsSync, writeFileSync } = require("node:fs");
const { resolve, join } = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");

const root = resolve(__dirname, "../..");
const out = join(root, "templates");
const skill = join(root, "skills/avatar-studio");
const editor = join(skill, "assets/sheets.html");
const kit = "Avatar-Studio-Sheets-V2";
const width = 4960, height = 3508;
const resolutionInfo = {
  horizontalResolution: 300, horizontalResolutionUnit: "PPI", widthUnit: "Centimeters",
  verticalResolution: 300, verticalResolutionUnit: "PPI", heightUnit: "Centimeters"
};

function openBrowser() {
  const executablePath = process.env.CHROME_PATH || [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/chromium", "/usr/bin/google-chrome"
  ].find(file => existsSync(file));
  return chromium.launch({ executablePath, headless: true, args: ["--disable-background-networking"] });
}

function pixels(bytes) {
  const {width: w, height: h, data} = PNG.sync.read(bytes);
  assert.equal(w, width);
  assert.equal(h, height);
  return {width, height, data};
}

async function raster(page, svg, scale = 2) {
  const url = await page.evaluate(async ([code, factor]) => {
    const blob = await png(code, factor);
    return new Promise((ok, reject) => {
      const reader = new FileReader();
      reader.onload = () => ok(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }, [svg, scale]);
  return Buffer.from(url.split(",")[1], "base64");
}

async function makeSheet(page, i, files) {
  const {file, vector, overlay, guides, labels} = await page.evaluate(i => ({
    file: sheets[i].file, vector: artboard(i),
    overlay: artboard(i, blank(), "overlay"),
    guides: artboard(i, blank(), "guides"),
    labels: artboard(i, blank(), "labels")
  }), i);
  const rasterLayer = async svg => pixels(await raster(page, svg));
  const paper = { width, height, data: Buffer.alloc(width * height * 4, 255) };
  const doc = {
    width, height,
    imageData: await rasterLayer(vector),
    imageResources: { resolutionInfo, layerState: 2 },
    children: [
      { name: "Paper / 바탕", imageData: paper },
      { name: "Guides / 기준선", imageData: await rasterLayer(guides) },
      { name: "Artwork / 원화" },
      { name: "Labels / 항목", imageData: await rasterLayer(labels) },
      { name: "Notes / 메모" }
    ]
  };
  files[`PSD/${file}.psd`] = writePsdBuffer(doc, { noBackground: true });
  files[`PNG/${file}.png`] = await raster(page, overlay);
  files[`SVG/${file}.svg`] = Buffer.from(vector);
  console.log(file, files[`PSD/${file}.psd`].length, "PSD bytes");
  return vector;
}

async function printSheets(page, pages) {
  // Use the same editable SVG for a vector PDF with embedded Korean text.
  await page.setContent(`<!doctype html><html lang="ko"><meta charset="utf-8">
    <style>
      @page{size:420mm 297mm;margin:0}
      html,body{margin:0;padding:0}
      section{break-after:page;width:420mm;height:296.9mm}
      section:last-child{break-after:auto}
      svg{display:block;width:100%;height:100%}
    </style><body>${pages.map(s => `<section>${s}</section>`).join("")}</body></html>`);
  await page.evaluate(() => document.fonts.ready.then(() => true));
  const raw = await page.pdf({ preferCSSPageSize: true, printBackground: true,
    displayHeaderFooter: false, tagged: false });
  const pdf = await PDFDocument.load(raw, { updateMetadata: false });
  assert.equal(pdf.getPageCount(), pages.length);
  for (const sheet of pdf.getPages()) {
    const w = 420 * 72 / 25.4, h = 297 * 72 / 25.4;
    assert.ok(Math.abs(sheet.getWidth() - w) < 2 && Math.abs(sheet.getHeight() - h) < 2);
    sheet.scale(w / sheet.getWidth(), h / sheet.getHeight());
  }
  pdf.setTitle("원화 시트 V2 / Character sheets V2");
  pdf.setAuthor("ListenJae");
  pdf.setSubject("Avatar Studio V2 © 2026 ListenJae | Avatar Studio Template License 1.0 | Commercial use allowed. No template resale. https://github.com/ListenJae/codex-avatar-studio#licenses");
  pdf.setProducer("Avatar Studio");
  pdf.setCreator("Avatar Studio");
  // Keep build-machine timestamps out of the public bundle.
  const info = pdf.context.lookup(pdf.context.trailerInfo.Info);
  for (const key of ["CreationDate","ModDate"]) info.delete(PDFName.of(key));
  return Buffer.from(await pdf.save());
}

async function build() {
  const browser = await openBrowser();
  try {
    const page = await browser.newPage({ offline: true, permissions: [] });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", req => { if (/^https?:/.test(req.url())) errors.push("Unexpected network request"); });
    await page.goto(pathToFileURL(editor).href);
    const files = { "sheets.html": readFileSync(editor), "START.md": readFileSync(join(out, "README.md")) };
    for (const name of ["MIT.txt", "Avatar-Studio-Template-1.0.txt"]) {
      files["LICENSES/" + name] = readFileSync(join(skill, "LICENSES", name));
    }
    const count = await page.evaluate(() => sheets.length);
    assert.equal(count, 10);
    const pages = [];
    for (let i = 0; i < count; i++) pages.push(await makeSheet(page, i, files));
    const sample = await page.evaluate(() => artboard(7, demo, "all", true));
    files["example/08_props-example.svg"] = Buffer.from(sample);
    const preview = await raster(page, sample, .625);
    files["example/08_props-example.png"] = preview;
    const pdf = await printSheets(page, pages);
    files[kit + ".pdf"] = pdf;
    assert.deepEqual(errors, []);
    const zip = zipSync({ [kit]: files }, { level: 6, mtime: new Date(2000, 0, 1) });
    writeFileSync(join(out, kit + ".pdf"), pdf);
    writeFileSync(join(out, kit + ".zip"), zip);
    writeFileSync(join(out, "preview-v2.png"), preview);
    console.log(Object.keys(files).length, "entries,", zip.byteLength, "bytes");
  } finally {
    await browser.close();
  }
}

module.exports = {openBrowser, editor, root, out, kit, width, height, raster};
if (require.main === module) build().catch(error => {console.error(error); process.exitCode = 1;});
