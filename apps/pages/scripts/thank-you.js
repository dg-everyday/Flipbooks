/**
 * thank-you.html — the supporters of the past month (assets/thanks.json,
 * read by assets/scripts/thanks.js), with a prayer of thanks under them.
 *
 * With no one to thank inside the month, the page is not shown: the reader is
 * sent to the home page instead.
 *
 * The red share button at the header's top left shares this page (to send it
 * to the supporters), through the share sheet, or copies its link where there
 * is none. A supporter who opens it from that link and goes on to the home
 * page is not stopped there by the trivia or the avatar picker
 * (assets/scripts/shared-visit.js), as with the other shared pages.
 */
import { loadRecentDonors } from "../../../assets/scripts/thanks.js?v=20261214-1";
import { markSharedVisit } from "../../../assets/scripts/shared-visit.js";

const HOME_URL = new URL("../../index.html", location.href).href;

// The page on the live site (also from a local copy, so the link always works).
const SHARE_URL = "https://dailygrace.faith/apps/pages/thank-you.html";
const SHARE_TITLE = "Thank You — Daily Grace";
const SHARE_TEXT = "Thank you for helping keep Daily Grace free. Your gift helps share God's Word with everyone, every day.";

function cameFromDailyGrace() {
    try {
        return Boolean(document.referrer) && new URL(document.referrer).origin === location.origin;
    } catch {
        return false;
    }
}

let noteTimer = 0;

function sayNote(text) {
    const note = document.querySelector(".share-note");
    note.textContent = text;
    clearTimeout(noteTimer);
    noteTimer = setTimeout(() => {
        note.textContent = "";
    }, 2200);
}

async function copyLink() {
    try {
        await navigator.clipboard.writeText(SHARE_URL);
        sayNote("Link copied");
    } catch {
        sayNote("Couldn't copy the link");
    }
}

let sharing = false;

async function share() {
    if (sharing) {
        return;
    }
    if (!navigator.share) {
        await copyLink();
        return;
    }
    sharing = true;
    try {
        // The link goes in `url` alone; in `text` as well, some apps paste it twice.
        await navigator.share({ title: SHARE_TITLE, text: SHARE_TEXT, url: SHARE_URL });
    } catch (error) {
        // The reader closed the share sheet without choosing anything.
        if (error.name !== "AbortError") {
            console.warn("The Thank You page's link could not be shared:", error);
            await copyLink();
        }
    } finally {
        sharing = false;
    }
}

if (!cameFromDailyGrace()) {
    markSharedVisit();
}

const names = await loadRecentDonors();

if (names.length === 0) {
    location.replace(HOME_URL);
} else {
    const list = document.querySelector(".names");
    for (const name of names) {
        const item = document.createElement("li");
        item.textContent = name;
        list.append(item);
    }
    document.querySelector(".thanks-share").addEventListener("click", share);
    document.querySelector("main.thanks").hidden = false;
    document.querySelector(".page-footer").hidden = false;
}
