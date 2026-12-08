// The link-preview card of each book of The Living Voice: a 1200 x 630 JPEG,
// assets/images/bible-walk/share/<plan id>.jpg, in the look of the page's own
// card (assets/images/share/living-voice.jpg): the book's cover in a gold ring,
// "The Living Voice · Audio guide", the book's name, its subtitle and how many
// chapters it has. The share pages (assets/scripts/build-voice-pages.mjs,
// /lv/<plan id>.html) name them, so a shared book shows its own card in
// Messenger, Facebook, X and the like. The cards are committed.
//
// Each card is drawn as a page in Chromium (Playwright, already installed for
// the tests) with the site's own fonts, and photographed. The covers come from
// the local copy of the media host when there is one (--media, by default
// E:/DailyGrace/r2/media), else from the live site.
//
//   node tools/bible-walk/make-share-cards.mjs            the books without a card yet
//   node tools/bible-walk/make-share-cards.mjs --all      every book, again
//   node tools/bible-walk/make-share-cards.mjs jude job   those books, again
//
// Run it after a new book is added to walk.json (build_bible_walk.py). A book
// without a card still shares, with the page's own card.
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "playwright-core";

const ROOT = fileURLToPath(new URL("../../", import.meta.url));
const WALK = resolve(ROOT, "assets/bible-walk/walk.json");
const OUT = resolve(ROOT, "assets/images/bible-walk/share");
const LIVE_MEDIA = "https://dailygrace.faith/media/";
const CARD = { width: 1200, height: 630, quality: 86 };

const args = process.argv.slice(2);
const valueOf = (flag) => (args.includes(flag) ? args[args.indexOf(flag) + 1] : null);
const mediaDir = valueOf("--media") ?? "E:/DailyGrace/r2/media";
const all = args.includes("--all");
const asked = args.filter((arg, i) => !arg.startsWith("--") && args[i - 1] !== "--media");

const escapeHtml = (text) =>
    String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** "media:images/…" as an address Chromium can load: the local copy if it has it, else the live site. */
function mediaUrl(value) {
    const path = String(value ?? "").replace(/^media:/, "");
    const local = resolve(mediaDir, decodeURIComponent(path.split("?")[0]));
    if (existsSync(local)) {
        return pathToFileURL(local).href;
    }
    return LIVE_MEDIA + path;
}

const font = (name) => pathToFileURL(resolve(ROOT, "assets/fonts", name)).href;
const asset = (path) => pathToFileURL(resolve(ROOT, path)).href;

/** "5 chapters, each told as a story…": the chapters, not counting a book's intro. */
function countLine(plan, walk) {
    // A recorded episode knows whether it is a chapter; one not recorded yet is
    // an intro by its number (jude-00, psalms-000).
    const isChapter = (e) => (walk.episodes[e.id] ? Boolean(walk.episodes[e.id].chapter) : !/-0+$/.test(e.id));
    const chapters = plan.episodes.filter(isChapter).length;
    if (!chapters) {
        return `${plan.episodes.length} episodes, told as a story and explained.`;
    }
    if (chapters === 1) {
        return "One chapter, told as a story and explained, in the King James words.";
    }
    return `${chapters} chapters, each told as a story and explained, in the King James words.`;
}

function cardHtml(plan, walk) {
    const symbol = /-symbol\.svg$/.test(plan.cover);
    const long = plan.title.length > 14;
    return `<!doctype html>
<html><head><meta charset="utf-8" />
<style>
  @font-face { font-family: Germania; src: url("${font("GermaniaOne-Regular.ttf")}"); }
  @font-face { font-family: Strait; src: url("${font("Strait-Regular.ttf")}"); }
  * { box-sizing: border-box; }
  html, body { margin: 0; width: ${CARD.width}px; height: ${CARD.height}px; overflow: hidden; }
  body {
    position: relative;
    background: linear-gradient(160deg, #0b2a47 0%, #031a31 55%, #062640 100%);
    color: #f3ead8;
    font-family: Strait, sans-serif;
  }
  .main { position: absolute; left: 84px; right: 84px; top: 0; height: 517px;
          display: flex; align-items: center; gap: 56px; }
  .ring { flex: none; width: 276px; height: 276px; border-radius: 50%; padding: 14px;
          background: rgb(255 255 255 / 6%); }
  .cover { width: 100%; height: 100%; border-radius: 50%; overflow: hidden;
           border: 4px solid #e2b85a; position: relative;
           background: radial-gradient(circle at 50% 35%, #12385c, #001b34 70%); }
  .cover img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .cover.symbol img { inset: 17%; width: 66%; height: 66%; object-fit: contain; }
  .text { min-width: 0; }
  .eyebrow { margin: 0 0 6px; color: #c9a24a; font-size: 25px; letter-spacing: 0.16em; text-transform: uppercase; }
  h1 { margin: 0; color: #e2b85a; font: 400 ${long ? 74 : 92}px/1.02 Germania, serif; }
  .sub { margin: 14px 0 0; font-size: 34px; line-height: 1.25; color: #f3ead8; }
  .count { margin: 12px 0 0; font-size: 27px; line-height: 1.3; color: #b9c3cf; }
  .rule { position: absolute; left: 84px; right: 84px; top: 517px; height: 1px; background: rgb(255 255 255 / 22%); }
  .logo { position: absolute; left: 82px; top: 545px; width: 156px; }
  .site { position: absolute; right: 84px; top: 548px; color: #e2b85a; font-size: 31px; letter-spacing: 0.02em; }
</style></head>
<body>
  <div class="main">
    <div class="ring"><div class="cover${symbol ? " symbol" : ""}"><img src="${escapeHtml(mediaUrl(plan.cover))}" alt="" /></div></div>
    <div class="text">
      <p class="eyebrow">The Living Voice · Audio guide</p>
      <h1>${escapeHtml(plan.title)}</h1>
      <p class="sub">${escapeHtml(plan.subtitle)}</p>
      <p class="count">${escapeHtml(countLine(plan, walk))}</p>
    </div>
  </div>
  <div class="rule"></div>
  <img class="logo" src="${asset("assets/images/daily-grace-white-480.webp")}" alt="" />
  <span class="site">dailygrace.faith</span>
</body></html>`;
}

async function main() {
    const walk = JSON.parse(readFileSync(WALK, "utf8"));
    mkdirSync(OUT, { recursive: true });
    const plans = walk.plans.filter((plan) => {
        if (asked.length) {
            return asked.includes(plan.id);
        }
        return all || !existsSync(resolve(OUT, `${plan.id}.jpg`));
    });
    const unknown = asked.filter((id) => !walk.plans.some((plan) => plan.id === id));
    if (unknown.length) {
        throw new Error(`No such plan in walk.json: ${unknown.join(", ")}`);
    }
    if (!plans.length) {
        console.log("Every book has its card. Give --all, or the books' ids, to make them again.");
        return;
    }
    // A page set from a string cannot load local files, so each card is a file of its own.
    const scratch = mkdtempSync(resolve(tmpdir(), "voice-cards-"));
    const browser = await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: CARD.width, height: CARD.height } });
        for (const plan of plans) {
            const file = resolve(scratch, `${plan.id}.html`);
            writeFileSync(file, cardHtml(plan, walk));
            await page.goto(pathToFileURL(file).href, { waitUntil: "load" });
            await page.evaluate(() => document.fonts.ready);
            const broken = await page.evaluate(() => [...document.images].some((img) => !img.naturalWidth));
            if (broken) {
                console.log(`! ${plan.id}: a picture did not load (${plan.cover}); its card was not written`);
                continue;
            }
            const target = resolve(OUT, `${plan.id}.jpg`);
            await page.screenshot({ path: target, type: "jpeg", quality: CARD.quality });
            console.log(`${plan.id}.jpg`);
        }
    } finally {
        await browser.close();
        rmSync(scratch, { recursive: true, force: true });
    }
}

await main();
