/**
 * The supporters thanked on the Thank You page (apps/pages/thank-you.html),
 * read from assets/thanks.json: one entry per gift, { name, date }, with the
 * date as YYYY-MM-DD.
 *
 * A name is shown for one month after its gift: on 14 December, gifts from
 * 15 November to 14 December. Days are counted in Manila time, like the rest
 * of Daily Grace. A date still to come is not shown yet. When no one is inside
 * the month, the footer's link is hidden and the page sends the reader home.
 *
 * Usage   import { loadRecentDonors } from "../../assets/scripts/thanks.js";
 *         const names = await loadRecentDonors();   // newest first; [] if none
 */

const THANKS_URL = new URL("../thanks.json", import.meta.url);
const DATE = /^(\d{4})-(\d{2})-(\d{2})$/;

/** Today in Manila, as YYYY-MM-DD. */
export function manilaToday(now = new Date()) {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Manila" }).format(now);
}

/** The same day one month before `day` (the month's last day when it is shorter). */
export function monthBefore(day) {
    const [, y, m, d] = DATE.exec(day).map(Number);
    const year = m === 1 ? y - 1 : y;
    const month = m === 1 ? 12 : m - 1;
    const last = new Date(Date.UTC(year, month, 0)).getUTCDate();
    const pad = (n) => String(n).padStart(2, "0");
    return `${year}-${pad(month)}-${pad(Math.min(d, last))}`;
}

/**
 * The names whose gift falls inside the month up to `today`, newest first,
 * each name once (a second gift moves it up, not in twice).
 */
export function recentDonors(donors, today = manilaToday()) {
    const after = monthBefore(today);
    const latest = new Map();
    for (const donor of Array.isArray(donors) ? donors : []) {
        const name = typeof donor?.name === "string" ? donor.name.trim() : "";
        const date = typeof donor?.date === "string" ? donor.date.trim() : "";
        if (!name || !DATE.test(date)) {
            continue;
        }
        if (date <= after || date > today) {
            continue;
        }
        const key = name.toLocaleLowerCase();
        if (!latest.has(key) || latest.get(key).date < date) {
            latest.set(key, { name, date });
        }
    }
    return [...latest.values()].sort((a, b) => b.date.localeCompare(a.date)).map((donor) => donor.name);
}

/** Reads thanks.json and returns the names to thank now; [] if none or it cannot be read. */
export async function loadRecentDonors() {
    try {
        // Fresh each time: a name added today should show today.
        const response = await fetch(THANKS_URL, { cache: "no-cache" });
        if (!response.ok) {
            return [];
        }
        const data = await response.json();
        return recentDonors(data?.donors);
    } catch {
        return [];
    }
}
