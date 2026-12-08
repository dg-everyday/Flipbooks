// A page for each book of The Living Voice, written into the copy of the site being published, so a
// shared book shows its own card. The "Share <book>" button beside the player (living-voice.js) sends
// /lv/<plan id>.html. Crawlers such as Messenger's do not run scripts, and the player chooses its
// book by script, so living-voice.html#jude-00 always previews with the page's own picture. A page
// of its own carries the book's card, title and description in its meta tags, and sends a reader on
// by script at once to the player at the book's first chapter (living-voice.html#jude-00), marking
// the visit as one from a shared link, so the home page asks no quiz and no avatar of them
// (assets/scripts/shared-visit.js). It
// forwards by script only: crawlers follow a <meta http-equiv="refresh"> and would then preview the
// player instead. It asks search engines not to index it.
//
//   node assets/scripts/build-voice-pages.mjs _site      on deploy
//
// The books are the plans in assets/bible-walk/walk.json whose first episode is recorded, as on the
// player's book list. The picture is the book's 1200 x 630 card,
// assets/images/bible-walk/share/<plan id>.jpg (made by tools/bible-walk/make-share-cards.mjs and
// committed); a book without one names the page's own card. The pages are never committed; only the
// published copy has them. Nothing here may stop the day's devotional from going out: a failure is
// a warning.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = fileURLToPath(new URL("../../", import.meta.url));
const SITE = "https://dailygrace.faith";
const CARD = { width: 1200, height: 630 };
const PLAYER = "/apps/pages/living-voice.html";
const CARDS = "assets/images/bible-walk/share";
const PAGE_CARD = "assets/images/share/living-voice.jpg";
// A plan id becomes a file name and a URL; anything else is skipped.
const SAFE_ID = /^[a-z0-9][a-z0-9-]*$/;

const escapeHtml = (text) =>
    String(text ?? "").replace(
        /[&<>"']/g,
        (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );

/**
 * The share page of a book.
 * @param plan     the plan from walk.json
 * @param hasCard  whether its card (assets/images/bible-walk/share/<id>.jpg) is in the site
 */
export function page(plan, hasCard) {
    const url = `${SITE}/lv/${plan.id}.html`;
    const player = `${PLAYER}#${encodeURIComponent(plan.episodes[0].id)}`;
    const title = `${plan.title} - The Living Voice, from Daily Grace`;
    const description =
        plan.about ||
        "A chapter of the Bible a day, told as a story and explained, in about eight minutes, in the King James words.";
    const alt = `${plan.title}, on The Living Voice, the Daily Grace audio guide through the Bible`;
    const image = `${SITE}/${hasCard ? `${CARDS}/${plan.id}.jpg` : PAGE_CARD}`;
    return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>${escapeHtml(title)}</title>
    <meta name="description" content="${escapeHtml(description)}" />
    <meta name="robots" content="noindex" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="Daily Grace" />
    <meta property="og:locale" content="en_US" />
    <meta property="og:url" content="${url}" />
    <meta property="og:title" content="${escapeHtml(title)}" />
    <meta property="og:description" content="${escapeHtml(description)}" />
    <meta property="og:image" content="${escapeHtml(image)}" />
    <meta property="og:image:type" content="image/jpeg" />
    <meta property="og:image:width" content="${CARD.width}" />
    <meta property="og:image:height" content="${CARD.height}" />
    <meta property="og:image:alt" content="${escapeHtml(alt)}" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="theme-color" content="#001b34" />
    <link rel="icon" type="image/x-icon" href="/favicon.ico" />
    <script>
      // A visit from a shared link: the home page asks no quiz and no avatar (assets/scripts/shared-visit.js).
      try { sessionStorage.setItem("dailygrace:shared-visit", "1"); } catch (error) {}
      location.replace(${JSON.stringify(player)});
    </script>
    <style>
      body { margin: 0; padding: 24px 16px 40px; background: #001b34; color: #fff;
             font: 17px/1.5 Georgia, serif; text-align: center; }
      main { max-width: 600px; margin: 0 auto; }
      img { display: block; width: 100%; height: auto; border-radius: 10px; }
      .open { display: block; margin: 20px 0 0; padding: 14px 18px; border-radius: 10px;
              background: #c6922e; color: #001b34; font-weight: bold; text-decoration: none; }
    </style>
  </head>
  <body>
    <main>
      <a href="${escapeHtml(player)}"><img src="${escapeHtml(image)}" alt="${escapeHtml(alt)}" /></a>
      <a class="open" href="${escapeHtml(player)}">Listen to ${escapeHtml(plan.title)}</a>
    </main>
  </body>
</html>
`;
}

function build(out) {
    if (!out) {
        throw new Error("Give the folder to write into, e.g. _site.");
    }
    const walk = JSON.parse(readFileSync(resolve(ROOT, "assets/bible-walk/walk.json"), "utf8"));
    const folder = resolve(out, "lv");
    mkdirSync(folder, { recursive: true });
    let written = 0;
    for (const plan of Array.isArray(walk?.plans) ? walk.plans : []) {
        const first = plan?.episodes?.[0]?.id;
        // As on the player's book list: a book opens once its first episode is recorded.
        if (!plan?.id || !plan?.title || !first || !walk.episodes?.[first]) {
            continue;
        }
        if (!SAFE_ID.test(plan.id)) {
            console.log(`::warning::Living Voice plan id "${plan.id}" is not a plain slug; it gets no share page`);
            continue;
        }
        const hasCard = existsSync(resolve(ROOT, CARDS, `${plan.id}.jpg`));
        if (!hasCard) {
            console.log(`::warning::no share card for the Living Voice book ${plan.id}; its page names the page's own card`);
        }
        writeFileSync(resolve(folder, `${plan.id}.html`), page(plan, hasCard));
        written += 1;
    }
    console.log(`Wrote ${written} Living Voice share page(s) into ${folder}`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
    try {
        build(process.argv[2]);
    } catch (error) {
        console.log(`::warning::the Living Voice share pages were not written: ${error.message}`);
    }
}
