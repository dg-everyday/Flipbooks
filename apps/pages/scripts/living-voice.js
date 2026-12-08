/**
 * The Living Voice (apps/pages/living-voice.html): a chapter of the Bible a
 * day, told as a story and explained, in about eight minutes
 * (docs/bible-walk/plan.md; "Bible Walk" was its working name, which its data
 * and files keep).
 *
 * The page is a pocket player. Its screen has three views:
 *   Albums       the plans (First Steps, The Big Picture…), each with its
 *                cover; a plan with nothing recorded yet is coming soon.
 *   Tracks       a plan's chapters, ticked once heard; chapters not recorded
 *                yet are listed as coming soon.
 *   Now playing  the chapter in the player: its cover, track number, progress
 *                (a slider), speed, sleep timer, auto-play, and up next.
 * Below the screen are the buttons: previous, play/pause, next, the list
 * button (named for where it goes: Chapters from Now playing, Books from
 * Tracks, Playing from Albums), back 15 and forward 30 seconds. So that no
 * one takes the player for a single book, Now playing ends with "Browse all
 * books" (a few covers of the others) and Tracks starts with "All books".
 * Previous goes back to the start of the chapter first, as music players do.
 * When a chapter ends, the next one plays by itself unless auto-play is off
 * or the sleep timer says "end of chapter". The sleep timer can also pause
 * after 15 or 30 minutes of listening.
 *
 * Beside the player (below it on a phone) is the chapter shown on Now
 * playing: Read Mark 1 (the King James text, passage-reader.js), Write my
 * answer (its question in My Faith Journal, journal.html#log/walk/<id>), the
 * question, and Read the words (assets/bible-walk/transcripts/<id>.txt).
 *
 * The share button at the top of the player, beside the speaker grille,
 * shares the book on the screen (the one listed on Tracks, else the one
 * playing): a link to the book's own page, /lv/<plan id>.html, which previews
 * with the book's card and opens the player at its first chapter
 * (assets/scripts/build-voice-pages.mjs), through the device's share sheet,
 * or copied where there is none.
 *
 * The address names the chapter (#mark-01); with none, the player opens on
 * the next step of this reader's walk. While a chapter plays and the player
 * is scrolled away, a bar at the foot of the page (#mini-player) shows it.
 * The phone's lock screen and earbuds control it too (Media Session).
 * While a recording loads, a ring turns round the play button, the screen
 * says Loading…, and a soft tick sounds now and then. With auto-play on, at 75%
 * of a chapter the next one is fetched ahead, so it starts without that wait.
 * Progress, speed and auto-play are kept on this device
 * (assets/scripts/bible-walk/progress.js); a chapter counts as heard at 95%.
 *
 * Usage   import { start } from "./scripts/living-voice.js";
 *         start(viewElement, miniPlayerElement);
 */

import { resolveMedia } from "../../settings/settings.js?v=20261009-1";
import {
    loadWalk,
    nextStep,
    planCounts,
    planOf,
    readProgress,
    saveProgress,
    todayIso,
} from "../../../assets/scripts/bible-walk/progress.js?v=20261108-1";

const NAME = "The Living Voice";
const TRANSCRIPTS = new URL("../../../assets/bible-walk/transcripts/", import.meta.url);
const JOURNAL = "journal.html";
const SHARE_PAGES = "https://dailygrace.faith/lv/"; // a page per book, written on deploy
const NOTE_FOR = 1800; // ms the "Link copied" note shows
const SPEEDS = [1, 1.25, 1.5, 0.75];
const SLEEPS = [null, 15 * 60, 30 * 60, "end"]; // off, minutes of listening, end of chapter
const BACK_SECONDS = 15;
const FORWARD_SECONDS = 30;
const RESTART_AFTER = 3; // seconds in, after which Previous restarts the chapter
const HEARD_SHARE = 0.95;
const SAVE_EVERY = 5; // seconds of listening between saves of the position
const READ_AHEAD_SHARE = 0.75; // share of a chapter heard before the next one is fetched

const ICON = {
    play: `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2Z"/></svg>`,
    pause: `<svg viewBox="0 0 24 24" aria-hidden="true"><rect fill="currentColor" x="6" y="4.5" width="4.2" height="15" rx="1.2"/><rect fill="currentColor" x="13.8" y="4.5" width="4.2" height="15" rx="1.2"/></svg>`,
    prev: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><rect x="4" y="5" width="2.6" height="14" rx="1"/><path d="M20 5.5v13a1 1 0 0 1-1.5.86L8.7 12.86a1 1 0 0 1 0-1.72L18.5 4.64A1 1 0 0 1 20 5.5Z"/></svg>`,
    next: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><rect x="17.4" y="5" width="2.6" height="14" rx="1"/><path d="M4 5.5v13a1 1 0 0 0 1.5.86l9.8-6.5a1 1 0 0 0 0-1.72L5.5 4.64A1 1 0 0 0 4 5.5Z"/></svg>`,
    list: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h10"/></svg>`,
    moon: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>`,
    loop: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/></svg>`,
    speed: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 14l4-4"/><path d="M3.3 17a9 9 0 1 1 17.4 0"/></svg>`,
    book: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h6a2 2 0 0 1 2 2v12a2 2 0 0 0-2-2H4z"/><path d="M20 5h-6a2 2 0 0 0-2 2v12a2 2 0 0 1 2-2h6z"/></svg>`,
    // The same share icon as the Reels card's (daily-grace-reels.js).
    share: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.6" y1="13.5" x2="15.4" y2="17.5"/><line x1="15.4" y1="6.5" x2="8.6" y2="10.5"/></svg>`,
    pen: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>`,
    check: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>`,
    headphones: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/></svg>`,
};

const state = {
    walk: null,
    progress: null,
    view: null,
    mini: null,
    els: null, // the parts of the player, found once
    screen: "now", // albums, tracks or now
    album: 0, // the plan shown on Tracks
    current: null, // the episode on Now playing
    sleep: 0, // index into SLEEPS
    sleepLeft: null, // seconds of listening left on the sleep timer
    deviceVisible: true,
};

// The one recording: created on the first play.
const player = {
    audio: null,
    id: null, // the episode it holds
    seekTo: 0, // where to start once the recording's length is known
    savedAt: 0, // the position last saved
    lastTime: 0, // the position at the last timeupdate, for the sleep timer
    error: "",
    waiting: false, // asked to play, but no sound yet (fetching or buffering)
    loading: false, // waited long enough to say so: the spinner and the ticks
    waitTimer: 0,
    blobUrl: null, // the read-ahead blob URL it plays from, to let go of later
};

// The next chapter, fetched ahead once three-quarters of this one is heard, so
// it starts at once. R2 answers `Vary: Origin`, so a fetch would not warm the
// cache the <audio> uses; the recording is kept here instead, as a blob URL.
const ahead = {
    id: null, // the episode being or been fetched
    url: null, // its blob URL, once fetched
    controller: null, // to stop the fetch
};

// The soft ticks heard while a recording loads: a quiet note now and then,
// made on the spot (no file to fetch), stopping once the chapter is heard.
const cue = {
    context: null,
    timer: 0,
    count: 0,
};

const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** 7:37 */
function clock(seconds) {
    const s = Math.max(0, Math.floor(seconds || 0));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** "Mark 1: Prepare Ye the Way" for a chapter; an intro's title alone. */
const fullName = (episode) => (episode.chapter ? `${episode.label}: ${episode.title}` : episode.title);

const isSymbol = (art) => /-symbol\.svg$/.test(art ?? "");

function artHtml(art, className) {
    return `<span class="${className}${isSymbol(art) ? " is-symbol" : ""}"><img src="${escapeHtml(resolveMedia(art))}" alt="" decoding="async" /></span>`;
}

const episodeOf = (id) => state.walk.episodes[id] ?? null;

/** The next (step 1) or previous (step -1) recorded chapter in the episode's plan, or null. */
function neighbour(id, step) {
    const plan = planOf(state.walk, id);
    const list = plan.episodes;
    for (let i = list.findIndex((e) => e.id === id) + step; i >= 0 && i < list.length; i += step) {
        if (episodeOf(list[i].id)) {
            return list[i].id;
        }
        if (step > 0) {
            // The walk goes in order: a chapter not recorded yet ends it for now.
            return null;
        }
    }
    return null;
}

/** What comes after the episode: { id } recorded, { label } coming soon, or null at the end. */
function upNext(id) {
    const list = planOf(state.walk, id).episodes;
    const after = list[list.findIndex((e) => e.id === id) + 1];
    if (!after) {
        return null;
    }
    return episodeOf(after.id) ? { id: after.id } : { label: after.label };
}

const isPlaying = () => Boolean(player.audio && !player.audio.paused);

const LOADING_AFTER = 250; // ms without sound before the player says it is loading
const TICK_EVERY = 1400; // ms between the ticks while it loads

/* ---------- Starting ---------- */

export async function start(view, mini) {
    state.view = view;
    state.mini = mini;
    try {
        state.walk = await loadWalk();
    } catch (error) {
        console.error(error);
        view.innerHTML = `<p class="status">${NAME} could not be loaded. Check your connection, then reload the page.</p>`;
        return;
    }
    state.progress = readProgress();
    renderShell();
    const first = startingEpisode();
    if (first) {
        setCurrent(first);
    } else {
        state.screen = "albums";
        renderScreen();
    }
    window.addEventListener("hashchange", () => {
        const id = decodeURIComponent(location.hash.slice(1));
        if (episodeOf(id) && id !== state.current) {
            setCurrent(id);
        }
    });
    window.addEventListener("pagehide", () => savePosition(true));
    if (typeof IntersectionObserver === "function") {
        new IntersectionObserver((entries) => {
            state.deviceVisible = entries.some((e) => e.isIntersecting);
            renderMini();
        }).observe(state.els.device);
    }
}

/**
 * The chapter in the address, else the first of the book in ?book=<plan id>
 * (a shared book whose page was not written, forwarded by 404.html), else the
 * next step of the walk, else the last one played.
 */
function startingEpisode() {
    const { walk, progress } = state;
    const asked = decodeURIComponent(location.hash.slice(1));
    if (episodeOf(asked)) {
        return asked;
    }
    const book = new URLSearchParams(location.search).get("book");
    if (book !== null) {
        history.replaceState(null, "", location.pathname);
        const first = walk.plans.find((plan) => plan.id === book)?.episodes[0]?.id;
        if (episodeOf(first)) {
            return first;
        }
    }
    const step = nextStep(walk, progress);
    if (step.id) {
        return step.id;
    }
    if (progress.last && episodeOf(progress.last)) {
        return progress.last;
    }
    return Object.keys(walk.episodes)[0] ?? null;
}

function renderShell() {
    state.view.innerHTML = `
      <header class="lv-intro">
        <p class="eyebrow">Daily Grace · Audio guide</p>
        <h1><span class="lv-mark">${ICON.headphones}</span>${NAME}</h1>
        <p class="lede">A chapter of the Bible a day, told as a story and explained, in about eight minutes. Press play and listen your way through the Bible, in the King James words.</p>
      </header>
      <section class="lv-stage">
        <div class="device" id="player" aria-label="${NAME} player">
          <div class="dev-top">
            <span class="dev-brand">${ICON.headphones}<span>${NAME}</span></span>
            <span class="dev-right">
              <button class="dev-share" type="button" data-btn="share">${ICON.share}</button>
              <span class="grille" aria-hidden="true">${"<i></i>".repeat(21)}</span>
            </span>
          </div>
          <div class="lcd">
            <div class="lcd-bar"><b class="lcd-title"></b><span class="lcd-status" aria-live="polite"></span></div>
            <div class="lcd-body"></div>
          </div>
          <div class="pad">
            <div class="pad-main">
              <button class="btn round" type="button" data-btn="prev" aria-label="Previous chapter">${ICON.prev}</button>
              <button class="btn play" type="button" data-btn="play" aria-label="Play">${ICON.play}</button>
              <button class="btn round" type="button" data-btn="next" aria-label="Next chapter">${ICON.next}</button>
            </div>
            <div class="pad-small">
              <button class="btn small list-btn" type="button" data-btn="list"></button>
              <button class="btn small" type="button" data-btn="back" aria-label="Back ${BACK_SECONDS} seconds">−${BACK_SECONDS}</button>
              <button class="btn small" type="button" data-btn="forward" aria-label="Forward ${FORWARD_SECONDS} seconds">+${FORWARD_SECONDS}</button>
            </div>
          </div>
        </div>
        <section class="panel chapter" aria-live="polite"></section>
      </section>`;
    const device = state.view.querySelector(".device");
    state.els = {
        device,
        title: device.querySelector(".lcd-title"),
        status: device.querySelector(".lcd-status"),
        body: device.querySelector(".lcd-body"),
        play: device.querySelector('[data-btn="play"]'),
        list: device.querySelector('[data-btn="list"]'),
        share: device.querySelector('[data-btn="share"]'),
        chapter: state.view.querySelector(".chapter"),
    };
    device.addEventListener("click", onDeviceClick);
    device.addEventListener("input", onSeekInput);
    state.els.chapter.addEventListener("click", onChapterClick);
    state.els.chapter.addEventListener("toggle", onToggle, true);
    state.mini.addEventListener("click", onMiniClick);
}

/** Puts the episode on Now playing (and in the address); plays it if asked. */
function setCurrent(id, { play: andPlay = false } = {}) {
    state.current = id;
    state.album = state.walk.plans.indexOf(planOf(state.walk, id));
    state.screen = "now";
    history.replaceState(null, "", `#${encodeURIComponent(id)}`);
    document.title = `${NAME} — ${fullName(episodeOf(id))}`;
    renderScreen();
    renderChapter();
    if (andPlay) {
        play(id);
    }
}

/**
 * Where a plan picks up: the chapter last played if it is in the plan and part
 * heard, else the first one part heard, else the first one not heard yet, else
 * its first chapter. A plan nothing has been played in starts at its first.
 */
function albumStart(plan) {
    const { progress } = state;
    const recorded = plan.episodes.map((e) => e.id).filter((id) => episodeOf(id));
    const partHeard = (id) => !progress.done[id] && (progress.pos[id] ?? 0) > 0;
    if (recorded.includes(progress.last) && partHeard(progress.last)) {
        return progress.last;
    }
    return recorded.find(partHeard) ?? recorded.find((id) => !progress.done[id]) ?? recorded[0] ?? null;
}

/**
 * Opening a plan's tracks selects where that plan picks up, so Play starts
 * there and not on a chapter of another plan. A chapter playing is left alone,
 * so Play still pauses it.
 */
function selectInAlbum(plan) {
    if (isPlaying() || plan.episodes.some((e) => e.id === state.current)) {
        return;
    }
    const id = albumStart(plan);
    if (!id) {
        return;
    }
    state.current = id;
    history.replaceState(null, "", `#${encodeURIComponent(id)}`);
    document.title = `${NAME} — ${fullName(episodeOf(id))}`;
    renderChapter();
}

/* ---------- The screen ---------- */

/** The plans that can be played: those whose first episode is recorded. */
const readyPlans = () => state.walk.plans.filter((plan) => episodeOf(plan.episodes[0].id));

/** Where the list button goes from each screen, and what it says. */
const LIST_GOES = {
    now: { to: "tracks", text: "Chapters", label: "The chapters of this book", icon: "list" },
    tracks: { to: "albums", text: "Books", label: "All books", icon: "book" },
    albums: { to: "now", text: "Playing", label: "Back to Now playing", icon: "headphones" },
};

function renderListButton() {
    const goes = LIST_GOES[state.screen];
    state.els.list.innerHTML = `${ICON[goes.icon]}<span>${goes.text}</span>`;
    state.els.list.setAttribute("aria-label", goes.label);
    const book = sharedBook();
    const label = book ? `Share ${book.title}` : "Share";
    state.els.share.setAttribute("aria-label", label);
    state.els.share.title = label;
}

/** The book the share button shares: the one listed on Tracks, else the one on Now playing. */
function sharedBook() {
    if (state.screen === "tracks") {
        return state.walk.plans[state.album];
    }
    return state.current ? planOf(state.walk, state.current) : null;
}

/** A row that opens Albums: "Browse all books" on Now playing, "All books" atop Tracks. */
function booksRowHtml(className, title, current) {
    const ready = readyPlans();
    const covers = ready
        .filter((plan) => plan !== current)
        .slice(0, 3)
        .map((plan) => artHtml(plan.cover, "cover"))
        .join("");
    return `
      <button class="row books ${className}" type="button" data-screen="albums">
        <span class="stack" aria-hidden="true">${covers}</span>
        <span class="t"><b>${escapeHtml(title)}</b><small>${ready.length} ready to play</small></span>
        <span class="d" aria-hidden="true">›</span>
      </button>`;
}

function renderScreen() {
    const { els } = state;
    const playing = isPlaying();
    const loading = playing && player.loading;
    els.play.innerHTML = playing ? ICON.pause : ICON.play;
    els.play.setAttribute("aria-label", playing ? "Pause" : "Play");
    els.device.classList.toggle("is-playing", playing);
    els.device.classList.toggle("is-loading", loading);
    els.device.setAttribute("aria-busy", String(loading));
    let status = playing ? "Playing" : "Paused";
    if (loading) {
        status = "Loading…";
    }
    els.status.textContent = `${status} · ${state.progress.speed}×`;
    renderListButton();
    if (state.screen === "albums") {
        renderAlbums();
    } else if (state.screen === "tracks") {
        renderTracks();
    } else {
        renderNow();
    }
    renderMini();
}

function renderAlbums() {
    const { walk, progress, els } = state;
    els.title.textContent = NAME;
    els.body.innerHTML = walk.plans
        .map((plan, index) => {
            const counts = planCounts(plan, walk, progress);
            // A plan is walked in order, so it opens once its first episode is
            // recorded; a chapter it shares with another plan does not open it.
            const ready = Boolean(episodeOf(plan.episodes[0].id));
            const sub = ready ? `${counts.total} tracks · ${counts.heard} heard` : `Coming soon · ${counts.total} episodes`;
            return `
              <button class="row album" type="button" data-album="${index}" ${ready ? "" : "disabled"}>
                ${artHtml(plan.cover, "cover")}
                <span class="t"><b>${escapeHtml(plan.title)}</b><small>${escapeHtml(sub)}</small></span>
                <span class="d" aria-hidden="true">${ready ? "›" : ""}</span>
              </button>`;
        })
        .join("");
}

function renderTracks() {
    const { walk, progress, els } = state;
    const plan = walk.plans[state.album];
    els.title.textContent = plan.title;
    const back = booksRowHtml("back", "All books", plan);
    els.body.innerHTML = back + plan.episodes
        .map(({ id, label }, index) => {
            const episode = episodeOf(id);
            if (!episode) {
                return `
                  <button class="row track" type="button" disabled>
                    <span class="num">${index + 1}</span>
                    <span class="t"><b>${escapeHtml(label)}</b><small>Coming soon</small></span>
                    <span class="d"></span>
                  </button>`;
            }
            const on = id === state.current;
            const heard = Boolean(progress.done[id]);
            let mark = `<span class="num">${index + 1}</span>`;
            if (on && isPlaying()) {
                mark = `<span class="eq" aria-hidden="true"><i></i><i></i><i></i></span>`;
            } else if (heard) {
                mark = `<span class="num heard" aria-label="Heard">${ICON.check}</span>`;
            }
            return `
              <button class="row track${on ? " on" : ""}" type="button" data-track="${escapeHtml(id)}">
                ${mark}
                <span class="t"><b>${escapeHtml(episode.title)}</b><small>${escapeHtml(episode.label)}</small></span>
                <span class="d">${clock(episode.seconds)}</span>
              </button>`;
        })
        .join("");
    const on = els.body.querySelector(".row.on");
    if (on) {
        on.scrollIntoView({ block: "nearest" });
    }
}

function renderNow() {
    const { els, walk } = state;
    const id = state.current;
    const episode = episodeOf(id);
    const plan = planOf(walk, id);
    const index = plan.episodes.findIndex((e) => e.id === id);
    const next = upNext(id);
    let upNextText = "End of the album";
    if (next?.id) {
        const after = episodeOf(next.id);
        upNextText = `${escapeHtml(after.label)} · ${escapeHtml(after.title)}`;
    } else if (next) {
        upNextText = `${escapeHtml(next.label)} · coming soon`;
    }
    const sleep = SLEEPS[state.sleep];
    els.title.textContent = "Now playing";
    els.body.innerHTML = `
      <div class="now">
        <div class="now-head">
          ${artHtml(episode.art, "cover big")}
          <div class="now-meta">
            <small>Track ${index + 1} of ${plan.episodes.length}</small>
            <span class="now-label">${escapeHtml(episode.label)}</span>
            <b class="now-title">${escapeHtml(episode.title)}</b>
            <small>${escapeHtml(plan.title)}</small>
          </div>
        </div>
        <input class="lcd-seek" type="range" min="0" max="${Math.round(episode.seconds)}" step="1" value="0" aria-label="Position in the chapter" />
        <div class="times"><span class="t-now">0:00</span><span class="t-left"></span></div>
        <div class="lcd-icons">
          <button class="lcd-icon" type="button" data-act="speed" aria-label="Playback speed">${ICON.speed}<span>${state.progress.speed}×</span></button>
          <button class="lcd-icon${sleep === null ? " off" : ""}" type="button" data-act="sleep" aria-label="Sleep timer">${ICON.moon}<span class="sleep-text">${sleepText()}</span></button>
          <button class="lcd-icon${state.progress.auto ? "" : " off"}" type="button" data-act="auto" aria-pressed="${state.progress.auto}">${ICON.loop}<span>Auto-play ${state.progress.auto ? "on" : "off"}</span></button>
        </div>
        <p class="lcd-note" role="status">${escapeHtml(player.id === id ? player.error : "")}</p>
        <div class="upnext"><small>UP NEXT</small><span>${upNextText}</span></div>
        ${booksRowHtml("browse", "Browse all books", plan)}
      </div>`;
    syncTime();
}

function sleepText() {
    const sleep = SLEEPS[state.sleep];
    if (sleep === null) {
        return "Sleep off";
    }
    if (sleep === "end") {
        return "Sleep: end of chapter";
    }
    return `Sleep ${clock(state.sleepLeft ?? sleep)}`;
}

/** Moves the slider, the times and the sleep countdown, without drawing the screen again. */
function syncTime() {
    const id = state.current;
    const body = state.els.body;
    if (state.screen === "now" && id) {
        const episode = episodeOf(id);
        const at = positionOf(id);
        const seek = body.querySelector(".lcd-seek");
        if (seek) {
            if (document.activeElement !== seek) {
                seek.value = String(Math.round(at));
            }
            seek.style.setProperty("--fill", `${Math.min(100, (at / episode.seconds) * 100)}%`);
            seek.setAttribute("aria-valuetext", `${clock(at)} of ${clock(episode.seconds)}`);
        }
        const now = body.querySelector(".t-now");
        const left = body.querySelector(".t-left");
        if (now) {
            now.textContent = clock(at);
        }
        if (left) {
            left.textContent = `-${clock(episode.seconds - at)}`;
        }
        const sleep = body.querySelector(".sleep-text");
        if (sleep) {
            sleep.textContent = sleepText();
        }
    }
    const bar = state.mini.querySelector(".mini-bar i");
    if (bar && player.id) {
        bar.style.width = `${Math.min(100, (positionOf(player.id) / episodeOf(player.id).seconds) * 100)}%`;
    }
}

/* ---------- The chapter beside the player ---------- */

function renderChapter() {
    const id = state.current;
    const episode = episodeOf(id);
    const plan = planOf(state.walk, id);
    const read = episode.chapter
        ? `<button class="act" type="button" data-read>${ICON.book}<span>Read ${escapeHtml(episode.label)}</span></button>`
        : "";
    state.els.chapter.innerHTML = `
      <p class="eyebrow">This chapter · ${escapeHtml(plan.title)}</p>
      <h2>${escapeHtml(fullName(episode))}</h2>
      <div class="actions">
        ${read}
        <a class="act" href="${JOURNAL}#log/walk/${encodeURIComponent(id)}">${ICON.pen}<span>Write my answer</span></a>
      </div>
      <section class="question">
        <h3>The question</h3>
        <p>${escapeHtml(episode.question)}</p>
      </section>
      <details class="transcript">
        <summary>Read the words</summary>
        <div class="transcript-body"><p class="status">Loading…</p></div>
      </details>`;
}

function onChapterClick(event) {
    if (event.target.closest("[data-read]")) {
        openChapter(state.current);
    }
}

/* ---------- Sharing a book ---------- */

let sharing = false;
let noteTimer = 0;

/** A short word at the foot of the screen: "Link copied". */
function sayNote(words) {
    let note = document.querySelector(".lv-note");
    if (!note) {
        note = document.createElement("p");
        note.className = "lv-note";
        note.setAttribute("role", "status");
        document.body.append(note);
    }
    clearTimeout(noteTimer);
    note.textContent = words;
    note.hidden = false;
    noteTimer = setTimeout(() => {
        note.hidden = true;
    }, NOTE_FOR);
}

async function copyLink(url) {
    try {
        await navigator.clipboard.writeText(url);
        sayNote("Link copied");
    } catch {
        sayNote("Couldn't copy the link");
    }
}

/** Shares the book's page, which previews with its card and opens the book at its first chapter. */
async function shareBook(plan) {
    if (sharing || !plan) {
        return;
    }
    const url = `${SHARE_PAGES}${encodeURIComponent(plan.id)}.html`;
    const title = `${plan.title} on ${NAME}`;
    const text = `Listen to ${plan.title} on ${NAME}: a chapter of the Bible a day, told as a story and explained, in the King James words.`;
    if (!navigator.share) {
        await copyLink(url);
        return;
    }
    sharing = true;
    try {
        // The link goes in `url` alone; in `text` as well, some apps paste it twice.
        await navigator.share({ title, text, url });
    } catch (error) {
        // The reader closed the share sheet without choosing anything.
        if (error.name !== "AbortError") {
            console.warn("The book's link could not be shared:", error);
            await copyLink(url);
        }
    } finally {
        sharing = false;
    }
}

async function openChapter(id) {
    const episode = episodeOf(id);
    const { showPassageReader } = await import("../../components/passage-reader.js?v=20261106-1");
    showPassageReader({ book: episode.book, range: String(episode.chapter), title: episode.title });
}

/** Fetches the chapter's words the first time "Read the words" is opened. */
async function onToggle(event) {
    const details = event.target;
    if (!details.classList?.contains("transcript") || !details.open || details.dataset.loaded) {
        return;
    }
    details.dataset.loaded = "true";
    const id = state.current;
    const body = details.querySelector(".transcript-body");
    try {
        const response = await fetch(new URL(`${encodeURIComponent(id)}.txt`, TRANSCRIPTS));
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const text = await response.text();
        if (state.current !== id) {
            return;
        }
        body.innerHTML = text
            .split("\n")
            .filter((line) => line.trim())
            .map((line) => `<p>${escapeHtml(line)}</p>`)
            .join("");
    } catch {
        delete details.dataset.loaded;
        body.innerHTML = `<p class="status">The words could not be loaded. Close this and try again.</p>`;
    }
}

/* ---------- Playing ---------- */

function ensureAudio() {
    if (player.audio) {
        return player.audio;
    }
    const audio = new Audio();
    audio.preload = "metadata";
    audio.addEventListener("loadedmetadata", () => {
        if (player.seekTo > 0 && player.seekTo < audio.duration - 1) {
            audio.currentTime = player.seekTo;
        }
        player.seekTo = 0;
        player.lastTime = audio.currentTime;
        syncTime();
    });
    audio.addEventListener("timeupdate", onTime);
    for (const type of ["play", "pause", "ratechange"]) {
        audio.addEventListener(type, () => {
            if (type === "pause") {
                stopWaiting();
                savePosition(true);
            }
            renderScreen();
        });
    }
    // Sound has started (or started again after buffering).
    audio.addEventListener("playing", () => {
        stopWaiting();
        renderScreen();
    });
    // Playing, but the next part has not arrived yet: after a seek, or on a slow line.
    audio.addEventListener("waiting", () => {
        if (!audio.paused) {
            startWaiting();
        }
    });
    audio.addEventListener("ended", () => {
        stopWaiting();
        onEnded();
    });
    audio.addEventListener("error", () => {
        stopWaiting();
        if (!audio.getAttribute("src")) {
            return;
        }
        player.error = "This chapter could not be played. Check your connection and try again.";
        renderScreen();
    });
    player.audio = audio;
    setMediaHandlers();
    return audio;
}

/** Puts the episode in the player (once), ready where it was left. */
function load(id) {
    const audio = ensureAudio();
    if (player.id === id) {
        return audio;
    }
    savePosition(true);
    const episode = episodeOf(id);
    const at = state.progress.pos[id] ?? 0;
    player.id = id;
    player.error = "";
    player.seekTo = at < episode.seconds - 10 ? at : 0;
    player.savedAt = player.seekTo;
    player.lastTime = player.seekTo;
    const before = player.blobUrl;
    player.blobUrl = null;
    if (ahead.id === id && ahead.url) {
        // Fetched ahead: it is the player's now.
        audio.src = ahead.url;
        player.blobUrl = ahead.url;
        ahead.id = null;
        ahead.url = null;
    } else {
        dropAhead();
        audio.src = resolveMedia(episode.audio);
    }
    if (before) {
        URL.revokeObjectURL(before);
    }
    audio.defaultPlaybackRate = state.progress.speed;
    audio.playbackRate = state.progress.speed;
    state.progress.last = id;
    saveProgress(state.progress);
    setMetadata(id);
    return audio;
}

function play(id) {
    const audio = load(id);
    player.error = "";
    wakeCue();
    // Already sounding, no "playing" event will follow to end the wait.
    if (audio.paused || audio.readyState < HTMLMediaElement.HAVE_FUTURE_DATA) {
        startWaiting();
    }
    audio.play().catch((error) => {
        if (audio.paused) {
            stopWaiting();
        }
        if (error?.name !== "AbortError") {
            player.error = "This chapter could not be played. Check your connection and try again.";
        }
        renderScreen();
    });
}

/* ---------- While a recording loads ---------- */

/** Asked to play and no sound yet: after a moment, show the spinner and tick. */
function startWaiting() {
    if (player.waiting) {
        return;
    }
    player.waiting = true;
    clearTimeout(player.waitTimer);
    player.waitTimer = setTimeout(() => {
        if (!player.waiting || !isPlaying()) {
            return;
        }
        player.loading = true;
        startTicks();
        renderScreen();
    }, LOADING_AFTER);
}

function stopWaiting() {
    clearTimeout(player.waitTimer);
    stopTicks();
    const wasLoading = player.loading;
    player.waiting = false;
    player.loading = false;
    if (wasLoading) {
        renderScreen();
    }
}

/** Readies the sound for the ticks; browsers allow it only from a press. */
function wakeCue() {
    const Context = window.AudioContext ?? window.webkitAudioContext;
    if (!Context) {
        return;
    }
    try {
        if (!cue.context) {
            cue.context = new Context();
        }
        if (cue.context.state === "suspended") {
            cue.context.resume().catch(() => {});
        }
    } catch {
        cue.context = null; // no ticks; the spinner still shows
    }
}

function startTicks() {
    stopTicks();
    cue.count = 0;
    tick();
    cue.timer = setInterval(tick, TICK_EVERY);
}

function stopTicks() {
    clearInterval(cue.timer);
    cue.timer = 0;
}

/** One soft, short note, rising and falling between two pitches. */
function tick() {
    const context = cue.context;
    if (!context || context.state !== "running") {
        return;
    }
    try {
        const now = context.currentTime;
        const tone = context.createOscillator();
        const gain = context.createGain();
        tone.type = "sine";
        tone.frequency.value = cue.count % 2 === 0 ? 660 : 880;
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.exponentialRampToValueAtTime(0.06, now + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.25);
        tone.connect(gain).connect(context.destination);
        tone.start(now);
        tone.stop(now + 0.3);
        cue.count += 1;
    } catch {
        stopTicks();
    }
}

function toggle(id) {
    if (player.id === id && isPlaying()) {
        player.audio.pause();
    } else {
        play(id);
    }
}

/** Where the episode stands: from the player if it holds it, else as last left. */
function positionOf(id) {
    if (player.audio && player.id === id && player.audio.readyState > 0) {
        return player.audio.currentTime;
    }
    if (player.id === id && player.seekTo) {
        return player.seekTo;
    }
    return state.progress.pos[id] ?? 0;
}

/** Moves the episode to `seconds`, in the player or in what is remembered. */
function seek(id, seconds) {
    const episode = episodeOf(id);
    const to = Math.min(Math.max(0, seconds), episode.seconds - 1);
    if (player.audio && player.id === id && player.audio.readyState > 0) {
        player.audio.currentTime = to;
        player.lastTime = to;
    } else if (player.id === id) {
        player.seekTo = to;
    } else {
        state.progress.pos[id] = to;
        saveProgress(state.progress);
    }
    syncTime();
}

function onTime() {
    const audio = player.audio;
    const id = player.id;
    if (!id) {
        return;
    }
    // The sleep timer counts minutes of listening, whatever the speed.
    const moved = audio.currentTime - player.lastTime;
    player.lastTime = audio.currentTime;
    if (typeof SLEEPS[state.sleep] === "number" && state.sleepLeft !== null && moved > 0 && moved < 3) {
        state.sleepLeft -= moved / audio.playbackRate;
        if (state.sleepLeft <= 0) {
            state.sleep = 0;
            state.sleepLeft = null;
            audio.pause();
        }
    }
    if (!state.progress.done[id] && audio.currentTime >= episodeOf(id).seconds * HEARD_SHARE) {
        markHeard(id);
    }
    // Only with auto-play on: otherwise the next chapter may never be wanted.
    if (state.progress.auto && audio.currentTime >= episodeOf(id).seconds * READ_AHEAD_SHARE) {
        readAhead(id);
    }
    if (Math.abs(audio.currentTime - player.savedAt) >= SAVE_EVERY) {
        savePosition(false);
    }
    syncTime();
}

function onEnded() {
    const id = player.id;
    markHeard(id);
    if (SLEEPS[state.sleep] === "end") {
        state.sleep = 0;
        state.sleepLeft = null;
        renderScreen();
        return;
    }
    const next = state.progress.auto ? neighbour(id, 1) : null;
    if (next) {
        setCurrent(next, { play: true });
        return;
    }
    renderScreen();
}

/** Fetches the chapter after the episode (once), to start it without waiting. */
async function readAhead(id) {
    const next = neighbour(id, 1);
    if (!next || ahead.id === next) {
        return;
    }
    dropAhead();
    const controller = new AbortController();
    ahead.id = next;
    ahead.controller = controller;
    try {
        const response = await fetch(resolveMedia(episodeOf(next).audio), { signal: controller.signal });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const blob = await response.blob();
        if (ahead.controller !== controller) {
            return; // let go of while it came
        }
        ahead.url = URL.createObjectURL(blob);
        ahead.controller = null;
    } catch (error) {
        if (ahead.controller === controller) {
            // The next chapter streams as usual when it comes.
            ahead.controller = null;
            if (error?.name !== "AbortError") {
                console.warn("Could not fetch the next chapter ahead:", error);
            }
        }
    }
}

/** Stops and forgets the chapter fetched ahead. */
function dropAhead() {
    if (ahead.controller) {
        ahead.controller.abort();
    }
    if (ahead.url) {
        URL.revokeObjectURL(ahead.url);
    }
    ahead.id = null;
    ahead.url = null;
    ahead.controller = null;
}

function savePosition(force) {
    const audio = player.audio;
    const id = player.id;
    if (!audio || !id || audio.readyState === 0) {
        return;
    }
    if (!force && Math.abs(audio.currentTime - player.savedAt) < SAVE_EVERY) {
        return;
    }
    player.savedAt = audio.currentTime;
    if (audio.ended || audio.currentTime >= episodeOf(id).seconds - 10) {
        delete state.progress.pos[id];
    } else {
        state.progress.pos[id] = Math.round(audio.currentTime);
    }
    saveProgress(state.progress);
}

function markHeard(id) {
    if (!id || state.progress.done[id]) {
        return;
    }
    state.progress.done[id] = todayIso();
    delete state.progress.pos[id];
    saveProgress(state.progress);
    if (state.screen !== "now") {
        renderScreen();
    }
}

/* ---------- The buttons ---------- */

function onDeviceClick(event) {
    const target = event.target.closest("button");
    if (!target || target.disabled) {
        return;
    }
    const id = state.current;
    if (target.dataset.album) {
        state.album = Number(target.dataset.album);
        state.screen = "tracks";
        selectInAlbum(state.walk.plans[state.album]);
        renderScreen();
        return;
    }
    if (target.dataset.track) {
        setCurrent(target.dataset.track, { play: true });
        return;
    }
    if (target.dataset.act) {
        onScreenControl(target.dataset.act);
        return;
    }
    if (target.dataset.screen) {
        state.screen = target.dataset.screen;
        renderScreen();
        state.els.body.scrollTop = 0;
        return;
    }
    const button = target.dataset.btn;
    if (button === "share") {
        shareBook(sharedBook());
        return;
    }
    if (button === "list") {
        state.screen = LIST_GOES[state.screen].to;
        renderScreen();
        return;
    }
    if (!id) {
        return;
    }
    if (button === "play") {
        toggle(id);
    } else if (button === "prev") {
        previous();
    } else if (button === "next") {
        skipNext();
    } else if (button === "back") {
        seek(id, positionOf(id) - BACK_SECONDS);
    } else if (button === "forward") {
        seek(id, positionOf(id) + FORWARD_SECONDS);
    }
}

/** Back to the start of the chapter, or, near its start, the chapter before. */
function previous() {
    const id = state.current;
    const before = neighbour(id, -1);
    if (positionOf(id) > RESTART_AFTER || !before) {
        seek(id, 0);
        return;
    }
    setCurrent(before, { play: isPlaying() });
}

function skipNext() {
    const next = neighbour(state.current, 1);
    if (next) {
        setCurrent(next, { play: isPlaying() });
    }
}

function onScreenControl(action) {
    if (action === "speed") {
        const at = SPEEDS.indexOf(state.progress.speed);
        state.progress.speed = SPEEDS[(at + 1) % SPEEDS.length];
        if (player.audio) {
            player.audio.defaultPlaybackRate = state.progress.speed;
            player.audio.playbackRate = state.progress.speed;
        }
    } else if (action === "sleep") {
        state.sleep = (state.sleep + 1) % SLEEPS.length;
        const sleep = SLEEPS[state.sleep];
        state.sleepLeft = typeof sleep === "number" ? sleep : null;
    } else if (action === "auto") {
        state.progress.auto = !state.progress.auto;
    }
    saveProgress(state.progress);
    renderScreen();
}

function onSeekInput(event) {
    if (event.target.classList.contains("lcd-seek") && state.current) {
        seek(state.current, Number(event.target.value));
    }
}

/* ---------- The bar at the foot ---------- */

function renderMini() {
    const mini = state.mini;
    const id = player.id;
    const show = Boolean(
        id && player.audio && !player.audio.ended && !state.deviceVisible && (isPlaying() || positionOf(id) > 0),
    );
    mini.hidden = !show;
    document.body.classList.toggle("has-mini-player", show);
    if (!show) {
        mini.innerHTML = "";
        return;
    }
    const episode = episodeOf(id);
    const playing = isPlaying();
    mini.classList.toggle("is-loading", playing && player.loading);
    mini.innerHTML = `
      <span class="mini-bar"><i></i></span>
      <button class="mini-open" type="button" data-mini="open" aria-label="Back to the player">
        ${artHtml(episode.art, "mini-art")}
        <span class="mini-text"><span class="mini-label">${escapeHtml(episode.label)}</span><span class="mini-title">${escapeHtml(episode.title)}</span></span>
      </button>
      <button class="mini-play" type="button" data-mini="toggle" aria-label="${playing ? "Pause" : "Play"}">${playing ? ICON.pause : ICON.play}</button>`;
    syncTime();
}

function onMiniClick(event) {
    const target = event.target.closest("[data-mini]");
    if (!target) {
        return;
    }
    if (target.dataset.mini === "toggle") {
        toggle(player.id);
    } else {
        state.els.device.scrollIntoView({ behavior: "smooth", block: "center" });
    }
}

/* ---------- The phone's lock screen and earbuds ---------- */

function setMetadata(id) {
    if (!("mediaSession" in navigator) || typeof MediaMetadata !== "function") {
        return;
    }
    const episode = episodeOf(id);
    const art = resolveMedia(episode.art);
    try {
        navigator.mediaSession.metadata = new MediaMetadata({
            title: fullName(episode),
            artist: `${NAME} · Daily Grace`,
            album: planOf(state.walk, id)?.title ?? NAME,
            artwork: [{ src: art, sizes: "512x512", type: isSymbol(art) ? "image/svg+xml" : "image/webp" }],
        });
    } catch {
        // The lock screen shows less; the chapter still plays.
    }
}

function setMediaHandlers() {
    if (!("mediaSession" in navigator)) {
        return;
    }
    const handlers = {
        play: (id) => play(id),
        pause: () => player.audio.pause(),
        seekbackward: (id) => seek(id, positionOf(id) - BACK_SECONDS),
        seekforward: (id) => seek(id, positionOf(id) + FORWARD_SECONDS),
        seekto: (id, details) => seek(id, details.seekTime ?? 0),
        previoustrack: () => previous(),
        nexttrack: () => skipNext(),
    };
    for (const [action, handler] of Object.entries(handlers)) {
        try {
            navigator.mediaSession.setActionHandler(action, (details) => {
                if (player.id) {
                    handler(player.id, details);
                }
            });
        } catch {
            // This browser does not offer that control.
        }
    }
}
