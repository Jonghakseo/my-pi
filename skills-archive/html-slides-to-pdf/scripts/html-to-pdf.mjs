#!/usr/bin/env node
// Convert HTML slides into a lightweight 16:9 PDF (one slide per page).
// Strips PDF-viewer-heavy effects (gradients, shadows, blur, animations) by default.
import puppeteer from 'puppeteer';
import { resolve, dirname, basename, extname } from 'node:path';
import { existsSync } from 'node:fs';

function usage() {
  console.error(`Usage: node html-to-pdf.mjs <input.html> [options]

Options:
  --out <output.pdf>     Output path (default: <input>-sharp.pdf next to input)
  --selector <css>       Slide selector (default: .slide)
  --width <css length>   Page width (default: 16in)
  --height <css length>  Page height (default: 9in)
  --bg <color>           Force solid background color (e.g. #0d1117)
  --keep-effects         Keep gradients/shadows/animations (heavier PDF)
  --timeout <ms>         goto timeout (default: 60000)
`);
}

const args = process.argv.slice(2);
let input = null, out = null;
let selector = '.slide';
let width = '16in', height = '9in';
let bg = null;
let keepEffects = false;
let timeout = 60000;

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '-h' || a === '--help') { usage(); process.exit(0); }
  else if (a === '--out') out = args[++i];
  else if (a === '--selector') selector = args[++i];
  else if (a === '--width') width = args[++i];
  else if (a === '--height') height = args[++i];
  else if (a === '--bg') bg = args[++i];
  else if (a === '--keep-effects') keepEffects = true;
  else if (a === '--timeout') timeout = Number(args[++i]);
  else if (a.startsWith('--')) { console.error('unknown flag:', a); usage(); process.exit(2); }
  else if (!input) input = a;
  else { console.error('extra positional argument:', a); usage(); process.exit(2); }
}

if (!input) { usage(); process.exit(2); }
input = resolve(input);
if (!existsSync(input)) { console.error('input not found:', input); process.exit(2); }
if (!out) {
  const dir = dirname(input);
  const base = basename(input, extname(input));
  out = resolve(dir, `${base}-sharp.pdf`);
} else {
  out = resolve(out);
}

const bgRule = bg
  ? `html, body, ${selector} { background: ${bg} !important; background-color: ${bg} !important; }`
  : '';

const effectsRule = keepEffects ? '' : `
*, *::before, *::after {
  background-image: none !important;
  box-shadow: none !important;
  text-shadow: none !important;
  filter: none !important;
  -webkit-backdrop-filter: none !important;
  backdrop-filter: none !important;
  mask-image: none !important;
  -webkit-mask-image: none !important;
  animation: none !important;
  transition: none !important;
  will-change: auto !important;
  transform: none !important;
}
${selector}, ${selector} *, [class*="fade"], [class*="reveal"], [data-step] {
  opacity: 1 !important;
  visibility: visible !important;
}
`;

const cssOverrides = `
@page { size: ${width} ${height}; margin: 0; }
html, body {
  margin: 0 !important;
  padding: 0 !important;
  scroll-snap-type: none !important;
  height: auto !important;
  overflow: visible !important;
}
body { display: block !important; }
${selector} {
  width: ${width} !important;
  height: ${height} !important;
  min-height: ${height} !important;
  max-height: ${height} !important;
  page-break-after: always !important;
  break-after: page !important;
  page-break-inside: avoid !important;
  break-inside: avoid !important;
  overflow: hidden !important;
  scroll-snap-align: unset !important;
  position: relative !important;
}
${selector}:last-of-type {
  page-break-after: auto !important;
  break-after: auto !important;
}
${bgRule}
${effectsRule}
`;

const url = 'file://' + input;
const browser = await puppeteer.launch({ headless: 'new' });
try {
  const page = await browser.newPage();
  await page.goto(url, { waitUntil: 'networkidle0', timeout });
  try { await page.evaluate(() => document.fonts.ready); } catch {}
  await page.addStyleTag({ content: cssOverrides });
  await page.emulateMediaType('print');
  const slides = await page.$$eval(selector, els => els.length);
  if (slides === 0) {
    throw new Error(`no elements matched selector "${selector}" in ${input}`);
  }
  await page.pdf({
    path: out,
    width, height,
    printBackground: true,
    preferCSSPageSize: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  console.log(JSON.stringify({ input, out, selector, slides, width, height, bg, keepEffects }, null, 2));
} finally {
  await browser.close();
}
