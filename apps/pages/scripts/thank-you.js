/**
 * thank-you.html — the supporters of the past month (assets/thanks.json,
 * read by assets/scripts/thanks.js), with a prayer of thanks under them.
 *
 * With no one to thank inside the month, the page is not shown: the reader is
 * sent to the home page instead.
 */
import { loadRecentDonors } from "../../../assets/scripts/thanks.js?v=20261214-1";

const HOME_URL = new URL("../../index.html", location.href).href;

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
    document.querySelector("main.thanks").hidden = false;
    document.querySelector(".page-footer").hidden = false;
}
