/**
 * <daily-grace-reels> — Daily Grace Reels: short vertical dramas of Bible
 * stories (four parts and a full cut each), hosted on YouTube and played here.
 *
 * The card shows the drama "Now Showing" (the file's current_drama_id, marked with
 * a film-strip badge), or the newest drama that has a part out when that one
 * has none: its cover, title, passage and description, the reader's next part ("Start here", "New",
 * "Up next", "Continue"), and a thumbnail for every part on a strip that
 * slides sideways like the banner (swipe it, drag it with the mouse, or use
 * the arrow keys; no scrollbar and no buttons), moved along to the reader's
 * next part. Parts that are out play;
 * a part still to come shows when it arrives ("Wed 7 PM"). Other dramas with
 * parts out are listed under "More reels"; when they would take a second line, only the two
 * newest show (the one Now Showing kept among them; one, or none, on a narrow screen), with a "Reels archive" pill to the shelf
 * page (`shelf-page`, default apps/pages/daily-grace-reels.html). The card stays hidden until a part
 * is out, so it never shows empty.
 *
 * Tapping the cover or a chip opens the player: a full-screen sheet with the
 * part playing from YouTube (privacy-enhanced youtube-nocookie.com), previous
 * and next parts, and "Watch on YouTube". Nothing loads from YouTube until a
 * part is opened; the card uses our own covers. When a part ends, the next one
 * starts after a short countdown, which the reader can cancel.
 *
 * Data: assets/dg-reels.json (see microdramas/RELEASE-PLAN.md §3).
 *   { "series", "playlist_id", "current_drama_id", "dramas": [ { "id", "title", "passage",
 *     "description", "cover", "playlist_id", "episodes": [ { "id", "part",
 *     "kind" ("full" for the full cut), "title", "name", "passage",
 *     "description", "youtube_id", "showing_date", "release", "duration", "cover" } ] } ] }
 * (playlist_id is kept for reference; the card no longer links to the playlist.)
 * A part is out once it has a youtube_id and its showing_date ("2026-12-04") has come in the
 * reader's own time zone: from that day on it plays and its thumbnail is enabled; before it, the
 * thumbnail is disabled and says when ("See it Tomorrow", "See it Saturday", "See it Dec 14"). A part with no
 * showing_date falls back to its release time (ISO 8601 with its time zone), so a scheduled upload
 * can appear at the moment YouTube makes it public. Covers are paths from
 * the site's root (assets/images/reels/<drama>/; the root is the folder above
 * the data file's assets/ folder, so they work from any page) or "media:" URLs
 * (settings.js); the player fits the largest 9:16 frame in the window. The file is fetched with cache revalidation,
 * so a new youtube_id shows without a new ?v= token here.
 *
 * The red share button at the top right (the page's --action colour, like the
 * poster's) shares the drama, and the share icon in the middle of the player's bottom row
 * shares the episode playing, through the share sheet, or copies the link. On the live site
 * the links are /r/<drama>.html and /r/<drama>/<episode>.html (written on deploy by
 * assets/scripts/build-reel-pages.mjs), which preview with the drama's or the episode's own
 * picture and forward to the player page, apps/pages/reels-player.html?reel=<drama>[&ep=<episode>].
 * Someone following a link lands straight in the player, not on the home page.
 *
 * Shelf page: with the `shelf` attribute the element lists every drama with a part out, as cards like
 * the home page's (the drama Now Showing first, then the newest), each with its parts strip and share
 * button; a part plays in the same player, over the page (apps/pages/daily-grace-reels.html, in the
 * Bible Study Guides menu). ?reel=<drama> scrolls to that drama.
 *
 * Player page: with the `player` attribute the card is not shown; the element is the player
 * alone, on a page of its own. It opens the episode in the address (?reel=<drama>&ep=<episode>),
 * or for a drama alone the reader's next episode (Episode 1 for someone new), and keeps the
 * address on the episode playing. Its Close goes to the home page's Reels card on that drama
 * (`home`). On the home page, an address with ?ep= forwards to the player page.
 *
 * "Watch on YouTube" pauses the part in the player before YouTube opens in a new tab.
 * On a phone the player goes fullscreen where the browser allows it (not iPhone), so the video
 * takes the full width. "Watch on YouTube" sits in the player's top bar; its bottom row has the
 * previous and next episode ("‹ Ep. 1", "Ep. 3 »": two chevrons when more episodes lie that way).
 *
 * Watched parts are kept on this device under dailygrace:reels-watched
 * ({ dramaId: [episodeId, …] }); a part counts as watched once opened.
 *
 * Preview: add ?reels-preview to the page's address to see the card before
 * launch: every part with a youtube_id plays whatever its release time, and
 * the card shows even when nothing is out yet.
 *
 * Usage
 *   <daily-grace-reels id="daily-grace-reels" data-card-name="Daily Grace Reels" hidden></daily-grace-reels>
 *   <script type="module" src="./apps/components/daily-grace-reels.js"></script>
 *
 * Shelf page
 *   <daily-grace-reels shelf src="../../assets/dg-reels.json" player-page="reels-player.html"></daily-grace-reels>
 *
 * Player page
 *   <daily-grace-reels player src="../../assets/dg-reels.json" home="../../"></daily-grace-reels>
 *
 * Attributes
 *   src          the JSON file, resolved against the page. Default: assets/dg-reels.json
 *   player       the player alone, for the player page (see above)
 *   shelf        every drama, for the shelf page (see above)
 *   player-page  the player page, resolved against the page. Default: apps/pages/reels-player.html
 *   home         on the player page, the home page Close goes to. Default: ../../
 */

import { resolveMedia } from "../settings/settings.js?v=20261009-1";

const DEFAULT_SRC = "assets/dg-reels.json";
const NAME = "Daily Grace Reels";
const SITE = "https://dailygrace.faith";
const WATCHED_KEY = "dailygrace:reels-watched";
const EMBED = "https://www.youtube-nocookie.com/embed/";
const EMBED_ORIGIN = "https://www.youtube-nocookie.com";
const COUNTDOWN = 5;
const WEEK = 7 * 24 * 60 * 60 * 1000;
const MAX_TIMER = 2 ** 31 - 1;

// A film strip: the frame with sprocket holes down both sides.
const REEL = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="2.5" width="18" height="19" rx="2"/><path d="M7 2.5v19M17 2.5v19M3 7h4M3 12h4M3 17h4M17 7h4M17 12h4M17 17h4"/></svg>`;
const TICK = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;
const CLOSE = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>`;
// The player's previous and next episode: one chevron when that is the last episode that way,
// two («, ») when there are more beyond it.
const CHEVRON = (path) => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
const PREV_ONE = CHEVRON("M15 5l-7 7 7 7");
const PREV_MORE = CHEVRON("M12 5l-7 7 7 7M19 5l-7 7 7 7");
const NEXT_ONE = CHEVRON("M9 5l7 7-7 7");
const NEXT_MORE = CHEVRON("M5 5l7 7-7 7M12 5l7 7-7 7");
// The same share icon as the poster's and the stories' share buttons.
const SHARE = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.6" y1="13.5" x2="15.4" y2="17.5"/><line x1="15.4" y1="6.5" x2="8.6" y2="10.5"/></svg>`;
// The YouTube logo: the red play button and the "YouTube" wordmark.
const YOUTUBE = `<span class="yt-logo" aria-hidden="true"><svg viewBox="0 0 28 20"><path fill="#ff0000" d="M27.4 3.1A3.5 3.5 0 0 0 24.9.6C22.7 0 14 0 14 0S5.3 0 3.1.6A3.5 3.5 0 0 0 .6 3.1C0 5.3 0 10 0 10s0 4.7.6 6.9a3.5 3.5 0 0 0 2.5 2.5C5.3 20 14 20 14 20s8.7 0 10.9-.6a3.5 3.5 0 0 0 2.5-2.5c.6-2.2.6-6.9.6-6.9s0-4.7-.6-6.9Z"/><path fill="#fff" d="M11.2 14.3 18.4 10l-7.2-4.3Z"/></svg><span class="yt-word">YouTube</span></span>`;

const STYLES = /* css */ `
  :host { display: block; padding-inline: 10px; }
  :host([hidden]) { display: none; }
  /* The player page: the player alone, no card. */
  :host([player]) { padding: 0; }
  :host([player]) .card { display: none; }
  .card[hidden] { display: none; }
  /* The shelf page: one card per drama. */
  .shelf { display: grid; gap: 18px; }
  .shelf[hidden] { display: none; }
  .shelf .card { scroll-margin-top: 80px; }
  .shelf .brand { padding-top: 10px; min-height: 48px; }
  .shelf .empty { margin: 0; padding: 32px 16px; text-align: center; color: #fff; }
  /* "Now Showing": the drama the home page plays, with the film strip. */
  .showing {
    display: inline-flex; align-items: center; gap: 6px;
    align-self: flex-start;
    margin: 0 0 2px;
    padding: 3px 10px 3px 8px;
    border-radius: 999px;
    background: #f2c531;
    color: #001b34;
    font-size: .74rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  }
  .showing[hidden] { display: none; }
  .showing svg { width: 15px; height: 15px; flex: none; }
  .gone { margin: 0; padding: 48px 24px; text-align: center; color: #fff; font: 400 1.1rem/1.5 'Roboto', Arial, sans-serif; }
  .gone[hidden] { display: none; }
  .gone a { color: #f2c531; }
  * { box-sizing: border-box; }
  button { font: inherit; color: inherit; }
  .card {
    overflow: hidden;
    border-radius: 10px;
    border-left: 5px solid #f2c531;
    background: #001b34;
    color: #fff;
    box-shadow: 0 10px 26px rgb(0 27 52 / 20%);
    font: 400 1rem/1.4 'Roboto', Arial, sans-serif;
  }
  /* The card's name, the same size and font as the other cards' titles (The Living Voice). */
  .brand { display: flex; align-items: center; gap: 10px; padding: 12px 12px 0 14px; }
  .name {
    display: flex; align-items: center; gap: 10px;
    margin: 0;
    font: 400 clamp(1.9rem, 1.4rem + 2.6vw, 2.9rem)/1 'Germania One', Georgia, serif;
    color: #f2c531;
  }
  .name svg { width: .85em; height: .85em; flex: none; }
  /* Share, top right: the same red round button as the poster's share (--action from the page). */
  .share {
    margin-left: auto;
    display: grid; place-items: center;
    width: 38px; height: 38px; padding: 0;
    border: 0; border-radius: 50%;
    background: var(--action, #c62828);
    color: var(--action-ink, #fff);
    box-shadow: var(--action-shadow, 0 5px 14px rgb(0 0 0 / 35%));
    cursor: pointer;
  }
  .share svg { width: 17px; height: 17px; transition: transform .2s ease; }
  .share:hover, .share:focus-visible { background: var(--action-hover, #a91f1f); }
  .share:hover svg, .share:focus-visible svg { transform: scale(1.08); }
  .share:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }
  .body { display: flex; gap: 14px; padding: 12px 14px; }
  .cover {
    position: relative;
    flex: none;
    width: clamp(96px, 26vw, 140px);
    aspect-ratio: 9 / 16;
    padding: 0;
    border: 0;
    border-radius: 8px;
    overflow: hidden;
    cursor: pointer;
    background: linear-gradient(160deg, #3b2a14, #0b2340 70%);
  }
  /* The title sits under the cover picture, so it shows until (or unless) the picture loads. */
  .cover .fallback {
    position: absolute; inset: auto 0 0 0;
    padding: 10px;
    font: 400 1.3rem/1.05 'Germania One', Georgia, serif;
    color: #f2c531;
    text-align: left;
  }
  .cover img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .cover.nocover img { display: none; }
  .cover:focus-visible, .part:focus-visible, .other:focus-visible { outline: 3px solid #f2c531; outline-offset: 2px; }
  .info { min-width: 0; display: flex; flex-direction: column; gap: 4px; }
  /* The drama's own title: smaller than the card's name, and it wraps, so longer titles fit. */
  .title {
    margin: 0;
    font: 400 clamp(1.25rem, 1.1rem + .8vw, 1.6rem)/1.1 'Germania One', Georgia, serif;
    color: #f2c531;
    overflow-wrap: anywhere;
  }
  .passage { margin: 0; font-size: .9rem; color: rgb(255 255 255 / 75%); }
  .desc {
    margin: 2px 0 0;
    font-size: .92rem;
    color: rgb(255 255 255 / 88%);
    display: -webkit-box;
    -webkit-line-clamp: 4;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .status { margin: auto 0 0; padding-top: 6px; font-size: .95rem; }
  .status b { color: #f2c531; }
  /* The parts: a strip of thumbnails that slides sideways, like the banner. Swipe it, drag it
     with the mouse, or use the arrow keys; it has no scrollbar and no buttons. */
  .rail { position: relative; padding-bottom: 14px; }
  .parts {
    display: flex; gap: 10px;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scroll-snap-type: x mandatory;
    scroll-padding-inline: 14px;
    padding: 2px 14px;
    scrollbar-width: none;
  }
  .parts::-webkit-scrollbar { display: none; }
  .parts.dragging { scroll-snap-type: none; cursor: grabbing; user-select: none; }
  .parts.dragging .part { pointer-events: none; }
  .part {
    flex: none;
    display: flex; flex-direction: column; gap: 2px;
    width: clamp(96px, 27vw, 124px);
    padding: 0;
    border: 0;
    background: transparent;
    text-align: left;
    cursor: pointer;
    scroll-snap-align: start;
  }
  .part .thumb {
    position: relative;
    margin-bottom: 4px;
    aspect-ratio: 3 / 4;
    border: 2px solid rgb(242 197 49 / 35%);
    border-radius: 9px;
    overflow: hidden;
    background: linear-gradient(160deg, #3b2a14, #0b2340 70%);
  }
  .part .thumb img {
    position: absolute; inset: 0;
    width: 100%; height: 100%;
    object-fit: cover; object-position: center 30%;
    -webkit-user-drag: none;
  }
  .part .num {
    position: absolute; left: 6px; top: 6px;
    display: grid; place-items: center;
    width: 26px; height: 26px;
    border-radius: 50%;
    background: #f2c531;
    color: #001b34;
    font-weight: 700;
    font-size: .85rem;
    box-shadow: 0 2px 6px rgb(0 0 0 / 45%);
  }
  .part .num svg { width: 14px; height: 14px; }
  .part .dur {
    position: absolute; right: 6px; bottom: 6px;
    padding: 1px 6px;
    border-radius: 4px;
    background: rgb(0 0 0 / 72%);
    font-size: .72rem; font-weight: 600;
  }
  .part .label { font-weight: 600; font-size: .88rem; white-space: nowrap; }
  .part .meta { font-size: .76rem; color: rgb(255 255 255 / 70%); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .part.next .thumb { border-color: #f2c531; box-shadow: 0 0 0 2px rgb(242 197 49 / 35%); }
  .part.watched .num { background: rgb(255 255 255 / 88%); }
  .part[disabled] { cursor: default; }
  .part[disabled] .thumb { border-style: dashed; border-color: rgb(255 255 255 / 30%); }
  .part[disabled] .thumb img { filter: grayscale(.7) brightness(.45); }
  .part[disabled] .num { background: rgb(255 255 255 / 30%); color: #fff; }
  .more { padding: 0 14px 14px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: .85rem; color: rgb(255 255 255 / 75%); }
  .more[hidden] { display: none; }
  .other {
    min-height: 36px;
    padding: 6px 12px;
    border: 1px solid rgb(255 255 255 / 30%);
    border-radius: 999px;
    background: transparent;
    cursor: pointer;
  }
  a.other { display: inline-flex; align-items: center; color: inherit; font-weight: 600; text-decoration: none; }
  a.other:hover { background: rgb(255 255 255 / 10%); }

  /* The player: a full-screen sheet over the page. */
  /* Sized to the window (100%, not 100vw, which counts the page's scrollbar and overflows). */
  dialog {
    inset: 0;
    width: 100%; height: 100%;
    max-width: 100%; max-height: 100%;
    margin: 0; padding: 0; border: 0;
    overflow: hidden;
    background: #000;
    color: #fff;
    font: 400 1rem/1.4 'Roboto', Arial, sans-serif;
  }
  dialog::backdrop { background: rgb(0 0 0 / 85%); }
  dialog:focus { outline: none; }
  .sheet { display: flex; flex-direction: column; height: 100%; }
  .bar {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 8px 8px 8px 16px;
    padding-top: max(8px, env(safe-area-inset-top));
  }
  .now { min-width: 0; }
  .now-drama { display: block; font: 400 1.25rem/1.1 'Germania One', Georgia, serif; color: #f2c531; }
  .now-part { display: block; font-size: .9rem; color: rgb(255 255 255 / 85%); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .icon {
    flex: none;
    display: grid; place-items: center;
    width: 44px; height: 44px;
    border: 0; border-radius: 50%;
    background: rgb(255 255 255 / 12%);
    cursor: pointer;
  }
  .icon svg { width: 22px; height: 22px; }
  /* The video is the largest 9:16 box that fits between the bars, on any window shape. */
  .screen { position: relative; flex: 1; min-height: 0; display: grid; place-items: center; container-type: size; overflow: hidden; }
  .frame {
    position: relative;
    width: min(100cqw, 100cqh * 9 / 16);
    height: min(100cqh, 100cqw * 16 / 9);
    background: #111;
  }
  .frame iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
  .notice, .ended {
    position: absolute; inset: 0;
    display: grid; place-content: center; justify-items: center; gap: 12px;
    padding: 24px;
    text-align: center;
    background: rgb(0 0 0 / 78%);
  }
  .notice[hidden], .ended[hidden] { display: none; }
  .ended p { margin: 0; color: rgb(255 255 255 / 80%); }
  .go-next {
    min-height: 48px;
    padding: 10px 20px;
    border: 0; border-radius: 999px;
    background: #f2c531; color: #001b34;
    font-weight: 700;
    cursor: pointer;
  }
  .stay { min-height: 44px; padding: 8px 16px; border: 1px solid rgb(255 255 255 / 40%); border-radius: 999px; background: transparent; cursor: pointer; }
  /* The previous and next episode at the two ends of the bottom row, the share button between them. */
  .controls {
    display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 8px;
    padding: 6px 10px;
    padding-bottom: max(6px, env(safe-area-inset-bottom));
    white-space: nowrap;
  }
  /* A label and its chevrons ("Ep. 2 »"), with a background only on hover or focus, like the link. */
  .step {
    display: inline-flex; align-items: center; gap: 2px;
    min-height: 44px;
    padding: 6px 12px;
    border: 0; border-radius: 999px;
    background: transparent;
    color: #fff;
    font-weight: 600;
    cursor: pointer;
  }
  .step:hover, .step:focus-visible { background: rgb(255 255 255 / 12%); }
  .step:focus-visible { outline: 3px solid #f2c531; outline-offset: 2px; }
  .step[hidden] { visibility: hidden; display: inline-flex; }
  .step svg { width: 22px; height: 22px; flex: none; }
  .back { justify-self: start; }
  .forward { justify-self: end; }
  /* Share this episode: the share icon alone in a bright red that stands out on the black bar,
     with a background only on hover or focus, like the episode buttons. */
  .share-ep {
    display: grid; place-items: center;
    width: 44px; height: 44px; padding: 0;
    border: 0; border-radius: 50%;
    background: transparent;
    color: #ff3b3b;
    cursor: pointer;
  }
  .share-ep svg { width: 22px; height: 22px; transition: transform .2s ease; }
  .share-ep:hover, .share-ep:focus-visible { background: rgb(255 255 255 / 12%); }
  .share-ep:hover svg, .share-ep:focus-visible svg { transform: scale(1.08); }
  .share-ep:focus-visible { outline: 3px solid #f2c531; outline-offset: 2px; }
  .yt {
    display: inline-flex; align-items: center; gap: 7px;
    min-height: 44px; padding: 6px 12px;
    border-radius: 999px;
    color: rgb(255 255 255 / 85%); font-size: .85rem; text-decoration: none;
  }
  .yt:hover, .yt:focus-visible { background: rgb(255 255 255 / 12%); }
  .yt:focus-visible { outline: 3px solid #f2c531; outline-offset: 2px; }
  .yt-logo { display: inline-flex; align-items: center; gap: 3px; color: #fff; }
  .yt-logo svg { width: 26px; height: 18px; flex: none; }
  .yt-word { font: 700 1.05rem/1 'Roboto', Arial, sans-serif; letter-spacing: -.04em; }
  .bar .yt { margin-left: auto; }
  /* On a phone, room for the drama's name beside the link and the close button. */
  @media (max-width: 600px) {
    .bar { gap: 6px; padding-top: max(6px, env(safe-area-inset-top)); padding-bottom: 4px; }
    .bar .yt { padding: 6px 8px; gap: 5px; }
    /* A slim bottom row, so the video keeps the full width. */
    .controls { padding: 0 6px; padding-bottom: env(safe-area-inset-bottom); }
  }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
`;

const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** "1:25" from seconds; "" when unknown. */
const clock = (seconds) => {
    const s = Math.round(Number(seconds) || 0);
    if (s <= 0) {
        return "";
    }
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};

/** "Ep. 2" for a part, "Full story" for the full cut: the player's previous and next buttons. */
const shortLabel = (episode) => (episode.kind === "full" ? "Full story" : `Ep. ${episode.part}`);

/** "Episode 2" for a part, "Full story" for the full cut. */
const partLabel = (episode) => (episode.kind === "full" ? "Full story" : `Episode ${episode.part}`);

/** The start of the reader's own day, `days` days after the one `now` falls in. */
function startOfDay(now, days = 0) {
    const day = new Date(now);
    day.setHours(0, 0, 0, 0);
    day.setDate(day.getDate() + days);
    return day.getTime();
}

/** An arrival inside a sentence: "arrives tomorrow", not "arrives Tomorrow". */
const inSentence = (when) => when.replace(/^Tomorrow\b/, "tomorrow");

/**
 * When a part still to come arrives: "Wed 7 PM" within the week ("Wednesday" for a showing date,
 * which has no time), "Tomorrow" or "Tomorrow 7 PM" on the reader's next day, "Dec 14" after,
 * "Soon" when unknown.
 */
function arrives(episode, now) {
    if (!Number.isFinite(episode.releaseAt)) {
        return "Soon";
    }
    const when = new Date(episode.releaseAt);
    if (episode.releaseAt - now < WEEK) {
        const tomorrow = startOfDay(now, 1);
        const isTomorrow = episode.releaseAt >= tomorrow && episode.releaseAt < startOfDay(now, 2);
        if (episode.dateOnly) {
            if (isTomorrow) {
                return "Tomorrow";
            }
            return new Intl.DateTimeFormat(undefined, { weekday: "long" }).format(when);
        }
        const day = isTomorrow ? "Tomorrow" : new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(when);
        let time = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" }).format(when);
        // "7:00 PM" reads as "7 PM"; a 24-hour "19:00" keeps its minutes.
        if (/[AP]\.?M/i.test(time)) {
            time = time.replace(":00", "");
        }
        return `${day} ${time}`;
    }
    return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).format(when);
}

/**
 * When a part comes out: the start of its showing_date ("2026-12-04") in the reader's own time
 * zone, or else its release time. dateOnly marks a showing date, which has no time to show.
 */
function releaseOf(episode) {
    const day = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(episode.showing_date ?? "").trim());
    if (day) {
        return {
            releaseAt: new Date(Number(day[1]), Number(day[2]) - 1, Number(day[3])).getTime(),
            dateOnly: true,
        };
    }
    return { releaseAt: Date.parse(episode.release ?? ""), dateOnly: false };
}

/**
 * The dramas from the JSON, cleaned: covers resolved (media URLs, and paths from the site's root,
 * `root`), parts in order, the full cut last.
 */
export function readDramas(data, root = document.baseURI) {
    const list = Array.isArray(data?.dramas) ? data.dramas : [];
    const picture = (path) => {
        const url = resolveMedia(path ?? "");
        if (!url) {
            return "";
        }
        try {
            return new URL(url, root).href;
        } catch {
            return url;
        }
    };
    return list
        .filter((drama) => drama?.id && Array.isArray(drama.episodes))
        .map((drama) => ({
            ...drama,
            cover: picture(drama.cover),
            episodes: drama.episodes
                .filter((episode) => episode?.id)
                .map((episode) => ({
                    ...episode,
                    youtube_id: String(episode.youtube_id ?? "").trim(),
                    cover: picture(episode.cover),
                    ...releaseOf(episode),
                }))
                .sort((a, b) => (a.kind === "full") - (b.kind === "full") || (a.part ?? 0) - (b.part ?? 0)),
        }));
}

/** Out: it has a YouTube ID and its showing date (or release time) has come (in preview, the ID is enough). */
export function isOut(episode, now, preview = false) {
    if (!episode.youtube_id) {
        return false;
    }
    if (preview || !Number.isFinite(episode.releaseAt)) {
        return true;
    }
    return episode.releaseAt <= now;
}

/** Whether a wrapping row has gone onto a second line (never while it has no width, unshown). */
function wraps(row) {
    const items = [...row.children];
    if (row.offsetWidth === 0 || items.length < 2) {
        return false;
    }
    const firstBottom = items[0].getBoundingClientRect().bottom;
    return items.some((item) => item.getBoundingClientRect().top >= firstBottom);
}

function readWatched() {
    try {
        const saved = JSON.parse(localStorage.getItem(WATCHED_KEY));
        return saved && typeof saved === "object" && !Array.isArray(saved) ? saved : {};
    } catch {
        return {};
    }
}

function markWatched(dramaId, episodeId) {
    const watched = readWatched();
    const list = new Set(Array.isArray(watched[dramaId]) ? watched[dramaId] : []);
    list.add(episodeId);
    watched[dramaId] = [...list];
    try {
        localStorage.setItem(WATCHED_KEY, JSON.stringify(watched));
    } catch {
        // Storage is off: the parts still play; only the ticks are lost.
    }
}

export class DailyGraceReels extends HTMLElement {
    static observedAttributes = ["src"];

    #root;
    #dramas = [];
    // The drama Now Showing (the file's current_drama_id).
    #current = "";
    #dramaId = "";
    #preview = false;
    #timer = 0;
    #loadId = 0;
    // The player: the drama and part open, the countdown into the next part.
    #playing = null;
    #countdown = 0;
    #sharing = false;
    #note = null;
    #noteTimer = 0;
    // Whether the card has shown itself yet (to answer a #daily-grace-reels link once).
    #shown = false;
    // The player page: the episode its address asks for (?ep=), opened once the data has loaded.
    #requested = null;
    // The page's own overflow style while the player holds it still (null when it doesn't).
    #pageOverflow = null;
    // The dramas listed under "More reels", and the row's width when they were last fitted to it.
    #others = [];
    #moreWidth = 0;

    constructor() {
        super();
        this.#root = this.attachShadow({ mode: "open" });
        this.#root.innerHTML = `
          <style>${STYLES}</style>
          <section class="card" aria-label="${NAME}">
            <div class="brand"><h2 class="name">${REEL}<span>${NAME}</span></h2><button class="share" type="button" aria-label="Share" title="Share">${SHARE}</button></div>
            <div class="body">
              <button class="cover" type="button">
                <span class="fallback"></span>
                <img alt="" loading="lazy" decoding="async" />
              </button>
              <div class="info">
                <p class="showing" hidden>${REEL}<span>Now Showing</span></p>
                <h3 class="title"></h3>
                <p class="passage"></p>
                <p class="desc"></p>
                <p class="status"></p>
              </div>
            </div>
            <div class="rail">
              <div class="parts" role="list" aria-label="Episodes"></div>
            </div>
            <div class="more" hidden></div>
          </section>
          <div class="shelf" hidden></div>
          <p class="gone" hidden></p>
          <dialog aria-label="${NAME} player">
            <div class="sheet">
              <header class="bar">
                <div class="now"><span class="now-drama"></span><span class="now-part"></span></div>
                <a class="yt" target="_blank" rel="noopener" aria-label="Watch on YouTube"><span>Watch on</span>${YOUTUBE}</a>
                <button class="icon close" type="button" aria-label="Close">${CLOSE}</button>
              </header>
              <div class="screen">
                <div class="frame"></div>
                <div class="notice" hidden><p>Connect to the internet to watch.</p></div>
                <div class="ended" hidden>
                  <p class="up">Up next</p>
                  <button class="go-next" type="button"></button>
                  <button class="stay" type="button">Stay here</button>
                </div>
              </div>
              <footer class="controls">
                <button class="step back" type="button"></button>
                <button class="share-ep" type="button" aria-label="Share this episode" title="Share this episode">${SHARE}</button>
                <button class="step forward" type="button"></button>
              </footer>
            </div>
          </dialog>`;

        const cover = this.#root.querySelector(".cover");
        cover.querySelector("img").addEventListener("error", () => cover.classList.add("nocover"));
        cover.addEventListener("click", () => this.#playNext());
        this.#root.querySelector(".share").addEventListener("click", () => this.#share());
        this.#root.querySelector(".share-ep").addEventListener("click", () => this.#share(this.#playing?.episode));
        const parts = this.#root.querySelector(".parts");
        parts.addEventListener("click", (event) => {
            const chip = event.target.closest(".part");
            if (chip && !chip.disabled) {
                this.#open(this.#dramaId, chip.dataset.ep);
            }
        });
        this.#setUpRail(parts);
        const more = this.#root.querySelector(".more");
        // A new width (a turned phone, a resized window) fits "More reels" to it again.
        new ResizeObserver(([entry]) => {
            const width = Math.round(entry.contentRect.width);
            if (width !== this.#moreWidth) {
                this.#moreWidth = width;
                this.#fillMore();
            }
        }).observe(more);
        more.addEventListener("click", (event) => {
            const other = event.target.closest(".other");
            if (other) {
                this.#dramaId = other.dataset.drama;
                this.#render();
            }
        });
        const dialog = this.#root.querySelector("dialog");
        this.#root.querySelector(".close").addEventListener("click", () => dialog.close());
        dialog.addEventListener("close", () => this.#stop());
        this.#root.querySelector(".back").addEventListener("click", () => this.#step(-1));
        this.#root.querySelector(".forward").addEventListener("click", () => this.#step(1));
        this.#root.querySelector(".go-next").addEventListener("click", () => this.#step(1));
        this.#root.querySelector(".stay").addEventListener("click", () => this.#cancelCountdown());
        // Leaving for YouTube pauses the part here first, so it doesn't keep playing behind the new tab;
        // the player stays open at the same moment for when the reader comes back.
        this.#root.querySelector(".yt").addEventListener("click", () => this.#pause());
        const shelf = this.#root.querySelector(".shelf");
        shelf.addEventListener("click", (event) => {
            const card = event.target.closest(".card[data-drama]");
            if (!card) {
                return;
            }
            const dramaId = card.dataset.drama;
            const chip = event.target.closest(".part");
            if (chip) {
                if (!chip.disabled) {
                    this.#open(dramaId, chip.dataset.ep);
                }
                return;
            }
            if (event.target.closest(".cover")) {
                this.#dramaId = dramaId;
                this.#playNext();
                return;
            }
            if (event.target.closest(".share")) {
                this.#dramaId = dramaId;
                this.#share();
            }
        });
    }

    connectedCallback() {
        const params = new URLSearchParams(location.search);
        this.#preview = params.has("reels-preview");
        // ?reel=<drama> shows that drama: on the card, or in the player on the player page.
        if (params.get("reel")) {
            this.#dramaId = params.get("reel");
        }
        if (this.#isPlayerPage) {
            this.#requested = { episode: params.get("ep") ?? "" };
        } else if (this.#isShelf) {
            this.#root.querySelector(".card").hidden = true;
            this.#root.querySelector(".shelf").hidden = false;
        } else {
            // An episode's address on the home page (an older shared link) belongs to the player page.
            if (params.get("reel") && params.get("ep")) {
                location.replace(this.#playerUrl(params.get("reel"), params.get("ep")));
                return;
            }
            this.hidden = true;
        }
        this.#load();
        window.addEventListener("pageshow", this.#onShow);
        window.addEventListener("message", this.#onMessage);
    }

    disconnectedCallback() {
        window.removeEventListener("pageshow", this.#onShow);
        window.removeEventListener("message", this.#onMessage);
        clearTimeout(this.#timer);
        clearTimeout(this.#noteTimer);
        if (this.#note) {
            this.#note.remove();
            this.#note = null;
        }
        this.#cancelCountdown();
    }

    attributeChangedCallback(name, before, after) {
        if (before !== after && this.isConnected) {
            this.#load();
        }
    }

    /** The player page: the player alone, no card. */
    get #isPlayerPage() {
        return this.hasAttribute("player");
    }

    /** The shelf page: every drama, each as a card. */
    get #isShelf() {
        return this.hasAttribute("shelf") && !this.#isPlayerPage;
    }

    /** The player page's address, opening this drama, and this episode when one is named. */
    #playerUrl(dramaId, episodeId = "") {
        const page = this.#isPlayerPage
            ? new URL(location.pathname, location.origin)
            : new URL(this.getAttribute("player-page") || "apps/pages/reels-player.html", document.baseURI);
        page.searchParams.set("reel", dramaId);
        if (episodeId) {
            page.searchParams.set("ep", episodeId);
        }
        if (this.#preview) {
            page.searchParams.set("reels-preview", "");
        }
        return page;
    }

    #onShow = (event) => {
        // Back to the home page from the back/forward cache: parts may be out since.
        if (event.persisted) {
            this.#render();
        }
    };

    async #load() {
        const loadId = ++this.#loadId;
        const src = new URL(this.getAttribute("src") || DEFAULT_SRC, document.baseURI);
        let data = null;
        try {
            // Revalidate every time, so a new youtube_id shows without a new ?v= token.
            const response = await fetch(src, { cache: "no-cache" });
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            data = await response.json();
        } catch (error) {
            console.error(`Unable to load ${NAME} from ${src}:`, error);
        }
        if (loadId !== this.#loadId) {
            return;
        }
        // The covers' paths start at the site's root: the folder that holds assets/dg-reels.json's assets/.
        this.#dramas = readDramas(data, new URL("../", src));
        this.#current = String(data?.current_drama_id ?? "");
        this.#render();
    }

    /** The dramas with a part out, in the file's order (the newest last). */
    #live(now) {
        return this.#dramas.filter((drama) =>
            this.#preview || drama.episodes.some((episode) => isOut(episode, now, this.#preview)),
        );
    }

    #render() {
        clearTimeout(this.#timer);
        const now = Date.now();
        const live = this.#live(now);
        if (this.#isShelf) {
            this.#schedule(now);
            this.#renderShelf(live, now);
            return;
        }
        if (!this.#isPlayerPage) {
            this.hidden = live.length === 0;
        }
        this.#schedule(now);
        if (live.length === 0) {
            this.#openRequested(null, []);
            return;
        }
        // The drama asked for (?reel=, "More reels"), else the one Now Showing, else the newest.
        let drama = live.find((item) => item.id === this.#dramaId) ?? live.find((item) => item.id === this.#current);
        if (!drama) {
            drama = live[live.length - 1];
        }
        this.#dramaId = drama.id;
        this.#root.querySelector(".share").setAttribute("aria-label", `Share ${drama.title}`);
        if (!this.#shown) {
            this.#shown = true;
            // A shared link (…/#daily-grace-reels) lands on the card, which only shows once loaded.
            if (this.id && location.hash === `#${this.id}`) {
                requestAnimationFrame(() => this.scrollIntoView({ block: "start" }));
            }
        }
        const watched = new Set(readWatched()[drama.id] ?? []);
        const out = drama.episodes.filter((episode) => isOut(episode, now, this.#preview));
        const next = this.#nextFor(drama, watched, now);

        const root = this.#root;
        const cover = root.querySelector(".cover");
        const img = cover.querySelector("img");
        cover.classList.remove("nocover");
        if (drama.cover) {
            img.src = drama.cover;
        } else {
            img.removeAttribute("src");
            cover.classList.add("nocover");
        }
        cover.querySelector(".fallback").textContent = drama.title ?? "";
        cover.disabled = out.length === 0;
        cover.setAttribute("aria-label", next ? `Play ${drama.title}, ${partLabel(next)}: ${next.title}` : `${drama.title}`);
        root.querySelector(".showing").hidden = drama.id !== this.#current;
        root.querySelector(".title").textContent = drama.title ?? "";
        root.querySelector(".passage").textContent = drama.passage ? `${drama.passage} · KJV` : "";
        root.querySelector(".desc").textContent = drama.description ?? "";
        root.querySelector(".status").innerHTML = this.#statusLine(drama, out, watched, next, now);

        root.querySelector(".parts").innerHTML = this.#chips(drama, out, watched, next, now);
        root.querySelectorAll(".part img").forEach((picture) =>
            picture.addEventListener("error", () => picture.remove(), { once: true }),
        );
        this.#bringIntoView(root.querySelector(".part.next"));

        this.#others = live.filter((item) => item.id !== drama.id);
        root.querySelector(".more").hidden = this.#others.length === 0;
        this.#fillMore();

        this.#openRequested(drama, out);
    }

    /**
     * "More reels": every other drama when they fit on one line; when they would wrap, the two
     * newest (the one Now Showing kept among them) and a pill to the shelf page, or fewer if even
     * that would wrap.
     */
    #fillMore() {
        const more = this.#root.querySelector(".more");
        const others = this.#others;
        if (others.length === 0) {
            more.innerHTML = "";
            return;
        }
        const label = `<span>More reels:</span>`;
        const pill = (item) => `<button class="other" type="button" data-drama="${escapeHtml(item.id)}">${escapeHtml(item.title)}</button>`;
        more.innerHTML = label + others.map(pill).join("");
        if (others.length <= 2 || !wraps(more)) {
            return;
        }
        // Two dramas and the archive pill; on a narrow screen one, or the pill alone, so it stays one line.
        const newest = others[others.length - 1];
        const showing = others.find((item) => item.id === this.#current);
        const archive = `<a class="other archive" href="${escapeHtml(this.#shelfUrl().href)}">Reels archive&nbsp;<span aria-hidden="true">→</span></a>`;
        for (const count of [2, 1, 0]) {
            let picks = others.slice(others.length - count);
            if (count === 2 && showing && !picks.includes(showing)) {
                picks = others.filter((item) => item === showing || item === newest);
            } else if (count === 1 && showing) {
                picks = [showing];
            } else if (count === 0) {
                picks = [];
            }
            more.innerHTML = label + picks.map(pill).join("") + archive;
            if (!wraps(more)) {
                return;
            }
        }
    }

    /** The shelf page's address: every drama, each as a card. */
    #shelfUrl() {
        const page = new URL(this.getAttribute("shelf-page") || "apps/pages/daily-grace-reels.html", document.baseURI);
        if (this.#preview) {
            page.searchParams.set("reels-preview", "");
        }
        return page;
    }

    /** The thumbnails of a drama's parts, for its strip. */
    #chips(drama, out, watched, next, now) {
        return drama.episodes
            .map((episode) => {
                const isPlayable = out.includes(episode);
                const seen = watched.has(episode.id);
                const classes = ["part"];
                if (isPlayable && next && next.id === episode.id) {
                    classes.push("next");
                }
                if (seen) {
                    classes.push("watched");
                }
                const length = clock(episode.duration);
                const when = isPlayable ? "" : arrives(episode, now);
                // A part with a showing date reads "See it Saturday" ("See it Tomorrow", "See it Dec 14") under its thumbnail.
                const comingLabel = episode.dateOnly && Number.isFinite(episode.releaseAt) ? `See it ${when}` : when;
                const num = seen ? TICK : escapeHtml(episode.kind === "full" ? "★" : episode.part);
                const state = isPlayable ? (seen ? ", watched" : "") : `, arrives ${inSentence(when)}`;
                const picture = episode.cover ? `<img src="${escapeHtml(episode.cover)}" alt="" loading="lazy" decoding="async" draggable="false" />` : "";
                return `<button class="${classes.join(" ")}" type="button" role="listitem" data-ep="${escapeHtml(episode.id)}"
                    ${isPlayable ? "" : "disabled"}
                    aria-label="${escapeHtml(`${partLabel(episode)}: ${episode.title}${state}`)}">
                    <span class="thumb">${picture}<span class="num">${num}</span>${isPlayable && length ? `<span class="dur">${length}</span>` : ""}</span>
                    <span class="label">${escapeHtml(partLabel(episode))}</span>
                    <span class="meta">${escapeHtml(isPlayable ? episode.title : comingLabel)}</span>
                  </button>`;
            })
            .join("");
    }

    /** The shelf page: a card for every drama with a part out, the one Now Showing first, then the newest. */
    #renderShelf(live, now) {
        const shelf = this.#root.querySelector(".shelf");
        const order = [...live].reverse().sort((a, b) => (b.id === this.#current) - (a.id === this.#current));
        if (order.length === 0) {
            shelf.innerHTML = `<p class="empty">The first Daily Grace Reels drama is coming soon.</p>`;
            return;
        }
        const watchedAll = readWatched();
        shelf.innerHTML = order
            .map((drama) => {
                const watched = new Set(watchedAll[drama.id] ?? []);
                const out = drama.episodes.filter((episode) => isOut(episode, now, this.#preview));
                const next = this.#nextFor(drama, watched, now);
                const label = next ? `Play ${drama.title}, ${partLabel(next)}: ${next.title}` : drama.title ?? "";
                const picture = drama.cover ? `<img src="${escapeHtml(drama.cover)}" alt="" loading="lazy" decoding="async" />` : "";
                return `<article class="card" data-drama="${escapeHtml(drama.id)}" id="reel-${escapeHtml(drama.id)}" aria-label="${escapeHtml(drama.title)}">
                    <div class="brand">${drama.id === this.#current ? `<p class="showing">${REEL}<span>Now Showing</span></p>` : ""}<button class="share" type="button" aria-label="${escapeHtml(`Share ${drama.title}`)}" title="Share">${SHARE}</button></div>
                    <div class="body">
                      <button class="cover${drama.cover ? "" : " nocover"}" type="button" aria-label="${escapeHtml(label)}"${out.length ? "" : " disabled"}>
                        <span class="fallback">${escapeHtml(drama.title)}</span>${picture}
                      </button>
                      <div class="info">
                        <h2 class="title">${escapeHtml(drama.title)}</h2>
                        <p class="passage">${drama.passage ? `${escapeHtml(drama.passage)} · KJV` : ""}</p>
                        <p class="desc">${escapeHtml(drama.description)}</p>
                        <p class="status">${this.#statusLine(drama, out, watched, next, now)}</p>
                      </div>
                    </div>
                    <div class="rail"><div class="parts" role="list" aria-label="${escapeHtml(`${drama.title}: episodes`)}">${this.#chips(drama, out, watched, next, now)}</div></div>
                  </article>`;
            })
            .join("");
        shelf.querySelectorAll(".cover img").forEach((picture) =>
            picture.addEventListener("error", () => picture.closest(".cover").classList.add("nocover"), { once: true }),
        );
        shelf.querySelectorAll(".part img").forEach((picture) =>
            picture.addEventListener("error", () => picture.remove(), { once: true }),
        );
        shelf.querySelectorAll(".parts").forEach((parts) => {
            this.#setUpRail(parts);
            this.#bringIntoView(parts.querySelector(".part.next"), parts);
        });
        if (!this.#shown) {
            this.#shown = true;
            // A link to one drama (?reel=<drama>) lands on its card.
            const target = this.#dramaId && shelf.querySelector(`#reel-${CSS.escape(this.#dramaId)}`);
            if (target) {
                requestAnimationFrame(() => target.scrollIntoView({ block: "start" }));
            }
        }
    }

    /**
     * The player page, once loaded: open the episode its address names if it is out, else the
     * reader's next episode of the drama; with nothing out, say so and link to the home page.
     */
    #openRequested(drama, out) {
        const requested = this.#requested;
        if (!requested) {
            return;
        }
        this.#requested = null;
        if (!drama || out.length === 0) {
            const gone = this.#root.querySelector(".gone");
            gone.innerHTML = `This drama isn't out yet. <a href="${escapeHtml(this.#homeUrl().href)}">See what's on Daily Grace Reels</a>`;
            gone.hidden = false;
            return;
        }
        const wanted = out.find((episode) => episode.id === requested.episode);
        const episode = wanted ?? this.#nextFor(drama, new Set(readWatched()[drama.id] ?? []), Date.now());
        if (episode) {
            this.#open(drama.id, episode.id);
        }
    }

    /** The player page's Close: the home page's Reels card, on the drama that was playing. */
    #homeUrl(dramaId = this.#dramaId) {
        const home = new URL(this.getAttribute("home") || "../../", document.baseURI);
        if (dramaId) {
            home.searchParams.set("reel", dramaId);
        }
        home.hash = "daily-grace-reels";
        return home;
    }

    // ---------------------------------------------------------------- sharing

    /** Share a drama (the card's button) or one episode (the player's): the share sheet, else the clipboard. */
    async #share(episodeId = "") {
        const dramaId = episodeId ? this.#playing?.drama : this.#dramaId;
        const drama = this.#dramas.find((item) => item.id === dramaId);
        if (!drama || this.#sharing) {
            return;
        }
        const episode = episodeId ? drama.episodes.find((item) => item.id === episodeId) : null;
        const url = this.#shareUrl(drama, episode);
        let title = `${drama.title} - a Bible drama from Daily Grace Reels`;
        if (episode) {
            title = `${drama.title}, ${partLabel(episode)}: ${episode.title} - a Bible drama from Daily Grace Reels`;
        }
        if (!navigator.share) {
            await this.#copy(url.href);
            return;
        }
        this.#sharing = true;
        try {
            // The link goes in `url` alone; in `text` as well, some apps paste it twice.
            await navigator.share({ title, text: title, url: url.href });
        } catch (error) {
            // The reader closed the share sheet without choosing anything.
            if (error.name !== "AbortError") {
                console.warn(`${NAME} could not be shared:`, error);
                await this.#copy(url.href);
            }
        } finally {
            this.#sharing = false;
        }
    }

    /**
     * On the live site: the drama's own page, /r/<drama>.html, or the episode's, /r/<drama>/<episode>.html
     * (written on deploy by assets/scripts/build-reel-pages.mjs), which previews with that drama's or
     * episode's own picture and forwards to the player page. Anywhere else (localhost, a preview)
     * those pages don't exist, so the link is the player page itself, to try it out.
     */
    #shareUrl(drama, episode) {
        if (location.origin === SITE) {
            const path = episode
                ? `/r/${encodeURIComponent(drama.id)}/${encodeURIComponent(episode.id)}.html`
                : `/r/${encodeURIComponent(drama.id)}.html`;
            return new URL(path, SITE);
        }
        const url = this.#playerUrl(drama.id, episode ? episode.id : "");
        url.searchParams.delete("reels-preview");
        return url;
    }

    async #copy(url) {
        try {
            await navigator.clipboard.writeText(url);
            this.#say("Link copied");
        } catch {
            this.#say("Couldn't copy the link");
        }
    }

    /**
     * A short word at the foot of the screen, on the page so nothing in the card can clip it;
     * inside the player while it is open, since the player sits above the whole page.
     */
    #say(words) {
        const dialog = this.#root.querySelector("dialog");
        const host = dialog.open ? dialog : document.body;
        if (!this.#note) {
            const note = document.createElement("p");
            note.className = "reels-share-note";
            note.setAttribute("role", "status");
            Object.assign(note.style, {
                position: "fixed",
                left: "50%",
                bottom: "max(24px, env(safe-area-inset-bottom))",
                transform: "translateX(-50%)",
                zIndex: "1000",
                margin: "0",
                padding: "10px 18px",
                borderRadius: "999px",
                background: "rgb(16 37 59 / 92%)",
                color: "#fff",
                font: "500 .9375rem/1.3 Roboto, Arial, sans-serif",
                boxShadow: "0 4px 14px rgb(0 0 0 / 30%)",
                pointerEvents: "none",
            });
            this.#note = note;
        }
        if (this.#note.parentNode !== host) {
            host.append(this.#note);
        }
        this.#note.textContent = words;
        this.#note.hidden = false;
        clearTimeout(this.#noteTimer);
        this.#noteTimer = setTimeout(() => {
            this.#note.hidden = true;
        }, 2200);
    }

    // ---------------------------------------------------------------- the parts strip

    /** Mouse dragging and arrow keys for the strip; touch screens swipe it natively. */
    #setUpRail(parts) {
        // The mouse drags the strip; a drag is not a click on the part under it.
        let drag = null;
        parts.addEventListener("pointerdown", (event) => {
            if (event.pointerType !== "mouse" || event.button !== 0) {
                return;
            }
            drag = { x: event.clientX, left: parts.scrollLeft, id: event.pointerId, moved: false };
        });
        parts.addEventListener("pointermove", (event) => {
            if (!drag || event.pointerId !== drag.id) {
                return;
            }
            const dx = event.clientX - drag.x;
            if (!drag.moved && Math.abs(dx) > 6) {
                drag.moved = true;
                parts.classList.add("dragging");
                parts.setPointerCapture(event.pointerId);
            }
            if (drag.moved) {
                parts.scrollLeft = drag.left - dx;
            }
        });
        const endDrag = (event) => {
            if (!drag || event.pointerId !== drag.id) {
                return;
            }
            if (drag.moved) {
                parts.classList.remove("dragging");
                // Swallow the click that follows the drag (if one does), and only that one.
                const swallow = (click) => click.stopPropagation();
                parts.addEventListener("click", swallow, { capture: true, once: true });
                setTimeout(() => parts.removeEventListener("click", swallow, { capture: true }), 0);
            }
            drag = null;
        };
        parts.addEventListener("pointerup", endDrag);
        parts.addEventListener("pointercancel", endDrag);

        // Left and right arrows move between the parts that are out (one still to come can't take focus).
        parts.addEventListener("keydown", (event) => {
            if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
                return;
            }
            const chips = [...parts.querySelectorAll(".part")];
            const index = chips.indexOf(event.target.closest(".part"));
            const step = event.key === "ArrowRight" ? 1 : -1;
            let target = null;
            for (let i = index + step; i >= 0 && i < chips.length; i += step) {
                if (!chips[i].disabled) {
                    target = chips[i];
                    break;
                }
            }
            if (target) {
                event.preventDefault();
                target.focus({ preventScroll: true });
                target.scrollIntoView({ block: "nearest", inline: "nearest", behavior: "smooth" });
            }
        });
    }

    /** Slide the strip so this part shows (the reader's next one), without moving the page. */
    #bringIntoView(chip, parts = this.#root.querySelector(".parts")) {
        if (chip) {
            const left = chip.offsetLeft - parts.offsetLeft - 14;
            const right = left + chip.offsetWidth + 28;
            if (left < parts.scrollLeft || right > parts.scrollLeft + parts.clientWidth) {
                parts.scrollLeft = Math.max(0, left);
            }
        }
    }

    /** The reader's next part: the first part out not yet watched, then the full cut, else the first. */
    #nextFor(drama, watched, now) {
        const out = drama.episodes.filter((episode) => isOut(episode, now, this.#preview));
        const parts = out.filter((episode) => episode.kind !== "full");
        return (
            parts.find((episode) => !watched.has(episode.id)) ??
            out.find((episode) => episode.kind === "full" && !watched.has(episode.id)) ??
            out[0] ??
            null
        );
    }

    #statusLine(drama, out, watched, next, now) {
        const name = (episode) => `${escapeHtml(partLabel(episode))} · ${escapeHtml(episode.title)}`;
        const coming = drama.episodes.find((episode) => !out.includes(episode));
        if (out.length === 0) {
            return coming ? `<b>${name(coming)}</b> arrives ${escapeHtml(inSentence(arrives(coming, now)))}` : "";
        }
        const seenAny = out.some((episode) => watched.has(episode.id));
        if (!seenAny) {
            return `<b>Start here:</b> ${name(next)}`;
        }
        if (next && !watched.has(next.id)) {
            const newest = out[out.length - 1];
            const fresh = next.id === newest.id && Number.isFinite(next.releaseAt) && now - next.releaseAt < 3 * 24 * 60 * 60 * 1000;
            return `<b>${fresh ? "New:" : "Up next:"}</b> ${name(next)}`;
        }
        if (coming) {
            return `<b>${name(coming)}</b> arrives ${escapeHtml(inSentence(arrives(coming, now)))}`;
        }
        return `<b>All episodes watched.</b> Watch again any time`;
    }

    /**
     * Show a part the moment it comes out, if that is within the week. While a part is still to
     * come, also redraw at the reader's midnight, so "See it Tomorrow" never outlives its day.
     */
    #schedule(now) {
        const upcoming = this.#dramas
            .flatMap((drama) => drama.episodes)
            .filter((episode) => episode.youtube_id && Number.isFinite(episode.releaseAt) && episode.releaseAt > now)
            .map((episode) => episode.releaseAt - now);
        if (upcoming.length) {
            const wait = Math.min(...upcoming, startOfDay(now, 1) - now);
            if (wait < WEEK) {
                this.#timer = setTimeout(() => this.#render(), Math.min(wait + 1000, MAX_TIMER));
            }
        }
    }

    // ---------------------------------------------------------------- player

    #playNext() {
        const drama = this.#dramas.find((item) => item.id === this.#dramaId);
        if (!drama) {
            return;
        }
        const next = this.#nextFor(drama, new Set(readWatched()[drama.id] ?? []), Date.now());
        if (next) {
            this.#open(drama.id, next.id);
        }
    }

    /** The parts out in the open drama, in order. */
    #playable() {
        const drama = this.#dramas.find((item) => item.id === this.#playing?.drama);
        if (!drama) {
            return [];
        }
        const now = Date.now();
        return drama.episodes.filter((episode) => isOut(episode, now, this.#preview));
    }

    #open(dramaId, episodeId) {
        const drama = this.#dramas.find((item) => item.id === dramaId);
        const episode = drama?.episodes.find((item) => item.id === episodeId);
        if (!drama || !episode || !episode.youtube_id) {
            return;
        }
        this.#cancelCountdown();
        this.#playing = { drama: drama.id, episode: episode.id };
        markWatched(drama.id, episode.id);
        if (this.#isPlayerPage) {
            // The address and the tab follow the episode playing, so a reload or a copied address keeps it.
            this.#dramaId = drama.id;
            history.replaceState(history.state, "", this.#playerUrl(drama.id, episode.id));
            document.title = `${drama.title}, ${partLabel(episode)}: ${episode.title} — ${NAME}`;
        }

        const root = this.#root;
        const dialog = root.querySelector("dialog");
        root.querySelector(".now-drama").textContent = drama.title ?? "";
        root.querySelector(".now-part").textContent = `${partLabel(episode)}: ${episode.title}`;
        const yt = root.querySelector(".yt");
        yt.href =
            episode.kind === "full"
                ? `https://www.youtube.com/watch?v=${encodeURIComponent(episode.youtube_id)}`
                : `https://www.youtube.com/shorts/${encodeURIComponent(episode.youtube_id)}`;

        const parts = this.#playable();
        const index = parts.findIndex((item) => item.id === episode.id);
        const back = root.querySelector(".back");
        const forward = root.querySelector(".forward");
        // "‹ Ep. 1" and "Ep. 3 »": one chevron when it is the last episode that way, two when more follow.
        const before = index > 0 ? parts[index - 1] : null;
        const after = index >= 0 && index < parts.length - 1 ? parts[index + 1] : null;
        back.hidden = !before;
        forward.hidden = !after;
        back.classList.toggle("more", index > 1);
        forward.classList.toggle("more", index >= 0 && index < parts.length - 2);
        back.innerHTML = before ? `${index > 1 ? PREV_MORE : PREV_ONE}<span>${escapeHtml(shortLabel(before))}</span>` : "";
        forward.innerHTML = after ? `<span>${escapeHtml(shortLabel(after))}</span>${index < parts.length - 2 ? NEXT_MORE : NEXT_ONE}` : "";
        back.setAttribute("aria-label", before ? `Previous: ${partLabel(before)}` : "Previous");
        forward.setAttribute("aria-label", after ? `Next: ${partLabel(after)}` : "Next");

        const frame = root.querySelector(".frame");
        const notice = root.querySelector(".notice");
        frame.replaceChildren();
        notice.hidden = navigator.onLine !== false;
        if (notice.hidden) {
            const iframe = document.createElement("iframe");
            const params = new URLSearchParams({
                autoplay: "1",
                playsinline: "1",
                rel: "0",
                modestbranding: "1",
                enablejsapi: "1",
                origin: location.origin,
            });
            iframe.src = `${EMBED}${encodeURIComponent(episode.youtube_id)}?${params}`;
            iframe.title = `${drama.title}, ${partLabel(episode)}: ${episode.title}`;
            iframe.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
            iframe.allowFullscreen = true;
            iframe.referrerPolicy = "strict-origin-when-cross-origin";
            iframe.addEventListener("load", () => {
                // Ask the player to report its state, so the end of a part is known.
                iframe.contentWindow?.postMessage(JSON.stringify({ event: "listening", id: 1, channel: "widget" }), EMBED_ORIGIN);
            });
            frame.append(iframe);
        }
        if (!dialog.open) {
            // The page behind keeps still while the player is open, so its scrollbar goes too.
            // Taken once: a reopen before the close event arrives must not save our own "hidden".
            if (this.#pageOverflow === null) {
                this.#pageOverflow = document.documentElement.style.overflow;
                document.documentElement.style.overflow = "hidden";
            }
            dialog.showModal();
            // The player page opens it without a tap, so the browser would ring its first link
            // ("Watch on YouTube") as if reached by keyboard; the player itself takes the focus.
            if (this.#isPlayerPage) {
                dialog.tabIndex = -1;
                dialog.focus({ preventScroll: true });
            }
            // On a phone, fill the screen: the browser's bars go and the video can take the
            // whole width. Only where the browser allows it (not iPhone); this tap is the gesture.
            if (matchMedia("(pointer: coarse) and (max-width: 600px)").matches && document.fullscreenEnabled && !document.fullscreenElement) {
                dialog.requestFullscreen({ navigationUI: "hide" }).catch(() => {
                    // Refused: the player stays as it is, inside the browser's bars.
                });
            }
        }
        this.#render();
    }

    #step(direction) {
        const parts = this.#playable();
        const index = parts.findIndex((item) => item.id === this.#playing?.episode);
        const target = parts[index + direction];
        if (target) {
            this.#open(this.#playing.drama, target.id);
        }
    }

    /** Messages from the YouTube player: when the part ends, count down into the next one. */
    #onMessage = (event) => {
        const iframe = this.#root.querySelector(".frame iframe");
        if (!iframe || event.source !== iframe.contentWindow) {
            return;
        }
        let data;
        try {
            data = typeof event.data === "string" ? JSON.parse(event.data) : event.data;
        } catch {
            return;
        }
        const state = data?.event === "onStateChange" ? data.info : data?.info?.playerState;
        if (state === 0) {
            this.#ended();
        }
    };

    #ended() {
        const parts = this.#playable();
        const index = parts.findIndex((item) => item.id === this.#playing?.episode);
        const next = parts[index + 1];
        if (!next || this.#countdown) {
            return;
        }
        const ended = this.#root.querySelector(".ended");
        const go = this.#root.querySelector(".go-next");
        let left = COUNTDOWN;
        const label = () => {
            go.textContent = `${partLabel(next)}: ${next.title} (${left})`;
        };
        label();
        ended.hidden = false;
        this.#countdown = setInterval(() => {
            left -= 1;
            if (left <= 0) {
                this.#cancelCountdown();
                this.#step(1);
                return;
            }
            label();
        }, 1000);
    }

    /** Pause the part playing, through the YouTube player's own command. */
    #pause() {
        this.#cancelCountdown();
        const iframe = this.#root.querySelector(".frame iframe");
        if (iframe && iframe.contentWindow) {
            iframe.contentWindow.postMessage(JSON.stringify({ event: "command", func: "pauseVideo", args: [] }), EMBED_ORIGIN);
        }
    }

    #cancelCountdown() {
        clearInterval(this.#countdown);
        this.#countdown = 0;
        this.#root.querySelector(".ended").hidden = true;
    }

    #stop() {
        // The player page has nothing behind its player: closing goes to the home page's card.
        if (this.#isPlayerPage) {
            const dramaId = this.#playing?.drama ?? this.#dramaId;
            this.#cancelCountdown();
            this.#root.querySelector(".frame").replaceChildren();
            this.#playing = null;
            location.assign(this.#homeUrl(dramaId));
            return;
        }
        // The shadow root names its own fullscreen element; the document only sees this card.
        if (this.#root.fullscreenElement && this.#root.fullscreenElement === this.#root.querySelector("dialog")) {
            document.exitFullscreen().catch(() => {
                // Already left (the back gesture, say).
            });
        }
        if (this.#pageOverflow !== null) {
            document.documentElement.style.overflow = this.#pageOverflow;
            this.#pageOverflow = null;
        }
        this.#cancelCountdown();
        this.#root.querySelector(".frame").replaceChildren();
        this.#playing = null;
        this.#render();
    }
}

if (!customElements.get("daily-grace-reels")) {
    customElements.define("daily-grace-reels", DailyGraceReels);
}
