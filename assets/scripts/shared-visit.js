/**
 * A visit that began from a shared link: someone was sent one book of The
 * Living Voice, say, so the home page does not stop them with a quiz or ask
 * them to choose an avatar first. The share pages mark the visit before they
 * forward: a book of The Living Voice (/lv/, build-voice-pages.mjs, and
 * 404.html for one not written), a week of the Flipbook (/w/,
 * build-week-pages.mjs), a story (/s/, build-story-pages.mjs) and a Reels
 * drama or episode (/r/, build-reel-pages.mjs). A day's page (/d/) does not
 * forward; its button opens the Archives with ?from=link, and library.js
 * marks the visit (markSharedVisit). The mark lasts as long as the tab, so
 * the reader's next visit is an ordinary one.
 *
 * Read by <avatar-picker> (it does not open by itself) and <bible-trivia>
 * (it does not run).
 *
 * Usage   import { isSharedVisit, markSharedVisit } from "../../assets/scripts/shared-visit.js";
 */

export const SHARED_VISIT_KEY = "dailygrace:shared-visit";

export function markSharedVisit() {
    try {
        sessionStorage.setItem(SHARED_VISIT_KEY, "1");
    } catch {
        // Blocked storage: the home page may ask, as on any visit.
    }
}

export function isSharedVisit() {
    try {
        return sessionStorage.getItem(SHARED_VISIT_KEY) === "1";
    } catch {
        return false;
    }
}
