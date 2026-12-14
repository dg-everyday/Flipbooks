/**
 * support.html — "Support Daily Grace" on its own page: the same card as the
 * home page's <support-dialog>, with its `page` attribute, so a link to it can
 * be shared.
 *
 * Someone sent this page who goes on to the home page is not stopped there by
 * the Bible trivia or the avatar picker (assets/scripts/shared-visit.js), as
 * with the other shared pages. A visit from within Daily Grace is not marked.
 */
import "../../components/support-dialog.js?v=20261214-4";
import { markSharedVisit } from "../../../assets/scripts/shared-visit.js";

function cameFromDailyGrace() {
    try {
        return Boolean(document.referrer) && new URL(document.referrer).origin === location.origin;
    } catch {
        return false;
    }
}

if (!cameFromDailyGrace()) {
    markSharedVisit();
}
