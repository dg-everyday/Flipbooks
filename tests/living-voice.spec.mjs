/**
 * The Living Voice (apps/pages/living-voice.html, apps/components/living-voice-card.js):
 * the pocket player opening on the next chapter, its Albums, Tracks and Now
 * playing screens, the chapter beside it (read along, its words, its question),
 * picking up where the reader left off on the page and on the home card,
 * auto-play into the next chapter, speed, sleep timer and auto-play settings,
 * previous and next, the loading ring and ticks while a recording comes,
 * fetching the next chapter ahead at 75%, and "Write my answer" in My Faith Journal.
 *
 * The recordings are replaced by a three-second silence
 * (tests/fixtures/bible-walk-silence.webm), so nothing waits on R2.
 */
import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const PAGE = "/apps/pages/living-voice.html";
const KEY = "dailygrace:bible-walk";
const desktopOnly = () => test.skip(test.info().project.name !== "desktop", "runs on the desktop");

async function silence(page) {
    await page.route("**/audio/bible-walk/**", (route) =>
        route.fulfill({ path: "tests/fixtures/bible-walk-silence.webm", contentType: "audio/webm" }),
    );
}

/** The home page without its first-visit popups, and the reader's listening so far. */
async function seed(page, progress = null) {
    await page.addInitScript(
        ([key, saved]) => {
            if (sessionStorage.getItem("seeded")) {
                return;
            }
            sessionStorage.setItem("seeded", "1");
            localStorage.setItem("dailygrace:avatar", "AV-01");
            const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Manila" }).format(new Date());
            localStorage.setItem("dailygrace.trivia", JSON.stringify({ day, count: 99, last: Date.now() }));
            if (saved) {
                localStorage.setItem(key, JSON.stringify(saved));
            }
        },
        [KEY, progress],
    );
}

const lcd = (page) => page.locator(".device .lcd");
const button = (page, name) => page.locator(`.device [data-btn="${name}"]`);
const noSideways = (page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("a new listener's player opens on the first chapter, with the chapter beside it", async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(PAGE);

    await expect(page.locator(".dev-brand")).toHaveText("The Living Voice");
    await expect(lcd(page).locator(".lcd-title")).toHaveText("Now playing");
    await expect(lcd(page).locator(".now-title")).toHaveText("How to Walk Through a Chapter");
    await expect(lcd(page).locator(".now-meta")).toContainText("Track 1 of 18");
    await expect(lcd(page).locator(".upnext")).toContainText("Meet Mark · Meet the Book of Mark");
    await expect(lcd(page).locator(".t-left")).toHaveText("-4:12");
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Play");
    await expect(page).toHaveURL(/#walk-00$/);

    const chapter = page.locator(".chapter");
    await expect(chapter.locator("h2")).toHaveText("How to Walk Through a Chapter");
    await expect(chapter.locator(".question")).toContainText("what do you hope to find?");
    await expect(chapter.getByRole("button", { name: /^Read / })).toHaveCount(0);

    expect(await noSideways(page)).toBeLessThanOrEqual(1);
    expect(errors).toEqual([]);
});

test("List steps back to the tracks and the albums, and a track opens on Now playing", async ({ page }) => {
    await page.goto(PAGE);
    await button(page, "list").click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("First Steps");
    const tracks = lcd(page).locator(".row.track");
    await expect(tracks).toHaveCount(18);
    await expect(lcd(page).locator(".row.track:not([disabled])")).toHaveCount(18);
    await expect(tracks.nth(3)).toContainText("Mark 2");
    await expect(tracks.nth(3)).toContainText("Thy Sins Be Forgiven Thee");
    await expect(tracks.nth(17)).toContainText("He Is Risen; He Is Not Here");

    await button(page, "list").click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("The Living Voice");
    const albums = lcd(page).locator(".row.album");
    await expect(albums.nth(0)).toContainText("First Steps");
    await expect(albums.nth(0)).toContainText("18 tracks · 0 heard");
    await expect(albums.nth(1)).toBeEnabled();
    await expect(albums.nth(1)).toContainText("The Big Picture");
    await expect(albums.nth(1)).toContainText("31 tracks · 0 heard");

    await albums.nth(0).click();
    await lcd(page).locator('[data-track="mark-01"]').click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Prepare Ye the Way");
    await expect(lcd(page).locator(".now-meta")).toContainText("Track 3 of 18");
    await expect(lcd(page).locator(".upnext")).toContainText("Mark 2 · Thy Sins Be Forgiven Thee");
    await expect(page).toHaveURL(/#mark-01$/);
});

test("the player shows there are other books: Browse all books, All books, and a list button named for where it goes", async ({ page }) => {
    await page.goto(`${PAGE}#jude-00`);
    await expect(button(page, "list")).toHaveText("Chapters");
    const browse = lcd(page).locator(".row.books.browse");
    await expect(browse).toContainText("Browse all books");
    await expect(browse).toContainText(/\d+ ready to play/);
    await expect(browse.locator(".stack .cover")).toHaveCount(3);

    await browse.click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("The Living Voice");
    await expect(button(page, "list")).toHaveText("Playing");
    await button(page, "list").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Letter of Jude");

    await button(page, "list").click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("Jude");
    await expect(button(page, "list")).toHaveText("Books");
    await expect(lcd(page).locator(".row.track")).toHaveCount(2);
    await lcd(page).locator(".row.books.back").click();
    await expect(lcd(page).locator(".row.album").nth(0)).toContainText("First Steps");
});

test("Share <book> sends a link to the book's own page, or copies it", async ({ page }) => {
    await page.addInitScript(() => {
        window.__copied = null;
        Object.defineProperty(navigator, "share", { value: undefined, configurable: true });
        Object.defineProperty(navigator, "clipboard", {
            value: { writeText: async (text) => { window.__copied = text; } },
            configurable: true,
        });
    });
    await page.goto(`${PAGE}#jude-01`);
    await expect(button(page, "share")).toHaveAttribute("aria-label", "Share Jude");
    await button(page, "share").click();
    await expect(page.locator(".lv-note")).toHaveText("Link copied");
    expect(await page.evaluate(() => window.__copied)).toBe("https://dailygrace.faith/lv/jude.html");

    // On Tracks it shares the book listed there.
    await button(page, "list").click();
    await button(page, "list").click();
    await lcd(page).locator(".row.album").filter({ has: page.locator('b:text-is("Luke")') }).click();
    await expect(button(page, "share")).toHaveAttribute("aria-label", "Share Luke");
    await button(page, "share").click();
    await expect.poll(() => page.evaluate(() => window.__copied)).toBe("https://dailygrace.faith/lv/luke.html");
});

test("each book gets a share page that previews with its own card and opens the player at its first chapter", async ({ page }) => {
    const folder = mkdtempSync(join(tmpdir(), "voice-pages-"));
    execFileSync(process.execPath, [fileURLToPath(new URL("../assets/scripts/build-voice-pages.mjs", import.meta.url)), folder]);
    const html = readFileSync(join(folder, "lv", "jude.html"), "utf8");
    expect(html).toContain('<meta property="og:url" content="https://dailygrace.faith/lv/jude.html" />');
    expect(html).toContain('<meta property="og:image" content="https://dailygrace.faith/assets/images/bible-walk/share/jude.jpg" />');
    expect(html).toContain('<meta property="og:title" content="Jude - The Living Voice, from Daily Grace" />');
    expect(html).toContain('<meta name="robots" content="noindex" />');
    // Crawlers follow a refresh and would preview the player instead.
    expect(html).not.toContain("http-equiv");

    // Every book on the player's list has its page and its card (tools/bible-walk/make-share-cards.mjs);
    // a book not recorded yet has no page.
    const walk = JSON.parse(readFileSync("assets/bible-walk/walk.json", "utf8"));
    for (const plan of walk.plans) {
        const ready = Boolean(walk.episodes[plan.episodes[0].id]);
        expect(existsSync(join(folder, "lv", `${plan.id}.html`))).toBe(ready);
        if (ready) {
            expect(readFileSync(`assets/images/bible-walk/share/${plan.id}.jpg`).length).toBeGreaterThan(10_000);
        }
    }

    await silence(page);
    await page.route("**/lv/jude.html", (route) =>
        route.fulfill({ path: join(folder, "lv", "jude.html"), contentType: "text/html; charset=utf-8" }),
    );
    await page.goto("/lv/jude.html", { waitUntil: "commit" });
    await page.waitForURL(/\/apps\/pages\/living-voice\.html#jude-00$/);
    await expect(page.locator(".now-title")).toHaveText("Meet the Letter of Jude");
});

test("someone sent a shared book is asked no avatar and no quiz on the home page", async ({ page }) => {
    desktopOnly();
    const folder = mkdtempSync(join(tmpdir(), "voice-pages-"));
    execFileSync(process.execPath, [fileURLToPath(new URL("../assets/scripts/build-voice-pages.mjs", import.meta.url)), folder]);
    await silence(page);
    await page.route("**/lv/jude.html", (route) =>
        route.fulfill({ path: join(folder, "lv", "jude.html"), contentType: "text/html; charset=utf-8" }),
    );
    // A new reader: no avatar, no quiz yet today.
    await page.goto("/lv/jude.html", { waitUntil: "commit" });
    await expect(page.locator(".now-title")).toHaveText("Meet the Letter of Jude");

    await page.goto("/");
    await page.waitForLoadState("load");
    // The quiz would have opened 800 ms after load, the picker at once.
    await page.waitForTimeout(2500);
    await expect(page.locator("avatar-picker dialog")).toBeHidden();
    expect(await page.evaluate(() => document.querySelector("bible-trivia")?.shadowRoot?.querySelector("dialog")?.open ?? false)).toBe(false);

    // Their next visit, in a new tab, is an ordinary one.
    const next = await page.context().newPage();
    await next.goto("/");
    await expect(next.locator("avatar-picker dialog")).toBeVisible();
});

test("a shared book whose page was not written still opens, from the site's 404 page", async ({ page }) => {
    await silence(page);
    // GitHub Pages serves 404.html for an address it does not have.
    await page.route("**/lv/jude.html", (route) =>
        route.fulfill({ status: 404, path: "404.html", contentType: "text/html; charset=utf-8" }),
    );
    await page.goto("/lv/jude.html", { waitUntil: "commit" });
    await page.waitForURL(/\/apps\/pages\/living-voice\.html#jude-00$/);
    await expect(page.locator(".now-title")).toHaveText("Meet the Letter of Jude");
    expect(await page.evaluate(() => sessionStorage.getItem("dailygrace:shared-visit"))).toBe("1");
});

test("a chapter beside the player: read along, its words, and Write my answer", async ({ page }) => {
    await page.goto(`${PAGE}#mark-01`);
    const chapter = page.locator(".chapter");
    await expect(chapter.locator("h2")).toHaveText("Mark 1: Prepare Ye the Way");
    await expect(chapter.locator(".question")).toContainText("What is one thing you will lay down today to follow Jesus?");
    await expect(chapter.getByRole("link", { name: "Write my answer" })).toHaveAttribute("href", "journal.html#log/walk/mark-01");
    await chapter.locator(".transcript summary").click();
    await expect(chapter.locator(".transcript-body")).toContainText("A man with leprosy kneels in the dust");
    await chapter.getByRole("button", { name: "Read Mark 1" }).click();
    await expect(page.locator("passage-reader")).toBeAttached();
});

test("the player picks up where the reader left off, and so does the home card", async ({ page }) => {
    await seed(page, { done: { "walk-00": "2026-11-07", "mark-00": "2026-11-07" }, pos: { "mark-01": 120 }, last: "mark-01", speed: 1 });
    await page.goto(PAGE);
    await expect(lcd(page).locator(".now-title")).toHaveText("Prepare Ye the Way");
    await expect(lcd(page).locator(".t-now")).toHaveText("2:00");

    await button(page, "list").click();
    await expect(lcd(page).locator('[data-track="walk-00"] .num.heard')).toBeVisible();
    await expect(lcd(page).locator('[data-track="mark-00"] .num.heard')).toBeVisible();
    await button(page, "list").click();
    await expect(lcd(page).locator(".row.album").nth(0)).toContainText("2 heard");

    await page.goto("/");
    const order = await page.locator(".devotional-stack > *").evaluateAll((els) => els.map((e) => e.id));
    expect(order.indexOf("living-voice-card")).toBe(order.indexOf("memory-verse") + 1);
    const card = page.locator("living-voice-card");
    await expect(card.locator(".title")).toHaveText("The Living Voice");
    await expect(card.locator(".step")).toHaveText("Continue: Mark 1, Prepare Ye the Way · 6 min left");
    await expect(card.locator("a.card")).toHaveAttribute("href", /apps\/pages\/living-voice\.html#mark-01$/);
    expect(await noSideways(page)).toBeLessThanOrEqual(1);
    await card.locator("a.card").click();
    await expect(page.locator(".now-title")).toHaveText("Prepare Ye the Way");
});

test("opening another album selects where that album picks up, not the chapter of another album", async ({ page }) => {
    await seed(page, { done: { "luke-00": "2026-11-07" }, pos: { "luke-01": 100, "acts-03": 60 }, last: "luke-01", speed: 1 });
    await page.goto(PAGE);
    await expect(page).toHaveURL(/#luke-01$/);
    await button(page, "list").click();
    await button(page, "list").click();
    const album = (title) => lcd(page).locator(".row.album").filter({ has: page.locator(`b:text-is("${title}")`) });

    // Nothing played in Proverbs: its first chapter.
    await album("Proverbs").click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("Proverbs");
    await expect(lcd(page).locator(".row.track.on")).toHaveAttribute("data-track", "proverbs-00");
    await expect(page).toHaveURL(/#proverbs-00$/);

    // Acts was left part-way through chapter 3: there.
    await button(page, "list").click();
    await album("Acts").click();
    await expect(lcd(page).locator(".row.track.on")).toHaveAttribute("data-track", "acts-03");

    // Back in Luke: the chapter last played.
    await button(page, "list").click();
    await album("Luke").click();
    await expect(lcd(page).locator(".row.track.on")).toHaveAttribute("data-track", "luke-01");
});

test("after First Steps, the walk goes on into The Big Picture", async ({ page }) => {
    const day = "2026-11-12";
    const done = Object.fromEntries(["walk-00", "mark-00", ...Array.from({ length: 16 }, (_, i) => `mark-${String(i + 1).padStart(2, "0")}`)].map((id) => [id, day]));
    await seed(page, { done, pos: {}, last: "mark-16", speed: 1 });
    await page.goto(PAGE);
    await expect(lcd(page).locator(".now-title")).toHaveText("The One Great Story");
    await expect(lcd(page).locator(".now-meta")).toContainText("Track 1 of 31");
    await expect(lcd(page).locator(".now-meta")).toContainText("The Big Picture");
    await expect(lcd(page).locator(".upnext")).toContainText("Genesis 1 · In the Beginning");

    await button(page, "list").click();
    await expect(lcd(page).locator(".lcd-title")).toHaveText("The Big Picture");
    await expect(lcd(page).locator(".row.track:not([disabled])")).toHaveCount(31);
    await lcd(page).locator('[data-track="bp-psalms-23"]').click();
    await expect(lcd(page).locator(".now-title")).toHaveText("The LORD Is My Shepherd");
    await expect(page).toHaveURL(/#bp-psalms-23$/);
    await expect(page.locator(".chapter").getByRole("button", { name: "Read Psalm 23" })).toBeVisible();

    await page.goto("/");
    await expect(page.locator("living-voice-card .step")).toHaveText("Up next: The One Great Story · 4 min");
});

test("a new listener's home card starts with the first chapter", async ({ page }) => {
    await seed(page);
    await page.goto("/");
    const card = page.locator("living-voice-card");
    await expect(card.locator(".step")).toHaveText("Start here: How to Walk Through a Chapter · 4 min");
    await expect(card.locator("a.card")).toHaveAttribute("href", /living-voice\.html#walk-00$/);
});

test("a chapter that ends is ticked off and the next one plays by itself", async ({ page }) => {
    desktopOnly();
    await silence(page);
    await page.goto(`${PAGE}#walk-00`);
    await button(page, "play").click();
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Pause");
    await expect(page.locator(".device")).toHaveClass(/is-playing/);

    // The silence ends: heard, and auto-play moves on to Meet the Book of Mark.
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark", { timeout: 10_000 });
    await expect(page).toHaveURL(/#mark-00$/);
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Pause");
    const saved = await page.evaluate((key) => JSON.parse(localStorage.getItem(key)), KEY);
    expect(Object.keys(saved.done)).toContain("walk-00");

    // With auto-play off, the next chapter waits.
    await lcd(page).locator('[data-act="auto"]').click();
    await expect(lcd(page).locator('[data-act="auto"]')).toHaveText("Auto-play off");
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark");
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Play", { timeout: 10_000 });
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark");
});

test("a recording that is slow to come shows a turning ring, says Loading… and ticks", async ({ page }) => {
    desktopOnly();
    // Count the ticks: each is one oscillator note.
    await page.addInitScript(() => {
        window.ticks = 0;
        const Context = window.AudioContext;
        const create = Context.prototype.createOscillator;
        Context.prototype.createOscillator = function () {
            window.ticks += 1;
            return create.call(this);
        };
    });
    let release;
    const held = new Promise((resolve) => {
        release = resolve;
    });
    await page.route("**/audio/bible-walk/**", async (route) => {
        await held;
        await route.fulfill({ path: "tests/fixtures/bible-walk-silence.webm", contentType: "audio/webm" });
    });
    await page.goto(`${PAGE}#walk-00`);
    await button(page, "play").click();

    const device = page.locator(".device");
    await expect(device).toHaveClass(/is-loading/);
    await expect(device).toHaveAttribute("aria-busy", "true");
    await expect(device.locator(".lcd-status")).toHaveText(/^Loading…/);
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Pause");
    await expect.poll(() => page.evaluate(() => window.ticks)).toBeGreaterThanOrEqual(2);

    // The recording arrives: the ring and the ticks stop.
    release();
    await expect(device).not.toHaveClass(/is-loading/);
    await expect(device).toHaveAttribute("aria-busy", "false");
    await expect(device.locator(".lcd-status")).toHaveText(/^Playing/);
    const after = await page.evaluate(() => window.ticks);
    await page.waitForTimeout(1600);
    expect(await page.evaluate(() => window.ticks)).toBe(after);
});

/** Chapters as long as the three-second silence, so 75% comes; returns the recordings asked for. */
async function shortChapters(page) {
    await page.route("**/bible-walk/walk.json*", async (route) => {
        const walk = await (await route.fetch()).json();
        for (const episode of Object.values(walk.episodes)) {
            episode.seconds = 3;
        }
        await route.fulfill({ json: walk });
    });
    const asked = [];
    await page.route("**/audio/bible-walk/**", (route) => {
        asked.push(new URL(route.request().url()).pathname.split("/").pop());
        return route.fulfill({ path: "tests/fixtures/bible-walk-silence.webm", contentType: "audio/webm" });
    });
    return asked;
}

test("with auto-play off, the next chapter is not fetched ahead", async ({ page }) => {
    desktopOnly();
    await seed(page, { done: {}, pos: {}, last: null, speed: 1, auto: false });
    const asked = await shortChapters(page);
    await page.goto(`${PAGE}#walk-00`);
    await button(page, "play").click();
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Pause");
    // The chapter plays to its end and stops; nothing after it was asked for.
    await expect(button(page, "play")).toHaveAttribute("aria-label", "Play", { timeout: 10_000 });
    expect(asked.some((name) => name.startsWith("walk-00"))).toBe(true);
    expect(asked.some((name) => name.startsWith("mark-00"))).toBe(false);
});

test("at three-quarters of a chapter the next one is fetched ahead, and plays from that", async ({ page }) => {
    desktopOnly();
    const asked = await shortChapters(page);
    await page.goto(`${PAGE}#walk-00`);
    await button(page, "play").click();

    // Mark's introduction is fetched while How to Walk still plays...
    await expect.poll(() => asked.filter((name) => name.startsWith("mark-00")).length).toBe(1);

    // ...and plays from what was fetched, not fetched again.
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark", { timeout: 10_000 });
    await expect(page.locator(".device .lcd-status")).toHaveText(/^Playing/);
    expect(asked.filter((name) => name.startsWith("mark-00")).length).toBe(1);
});

test("next, previous, speed and the sleep timer", async ({ page }) => {
    desktopOnly();
    await page.goto(`${PAGE}#walk-00`);
    await button(page, "next").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark");
    await button(page, "next").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Prepare Ye the Way");
    await button(page, "next").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Thy Sins Be Forgiven Thee");
    await button(page, "prev").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Prepare Ye the Way");
    await button(page, "prev").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark");

    // Forward 30 seconds, then Previous goes back to the start of the chapter.
    await button(page, "forward").click();
    await expect(lcd(page).locator(".t-now")).toHaveText("0:30");
    await button(page, "prev").click();
    await expect(lcd(page).locator(".t-now")).toHaveText("0:00");
    await expect(lcd(page).locator(".now-title")).toHaveText("Meet the Book of Mark");

    // The last chapter of the album: next stays, and nothing is up next.
    await page.goto(`${PAGE}#mark-16`);
    await expect(lcd(page).locator(".now-title")).toHaveText("He Is Risen; He Is Not Here");
    await expect(lcd(page).locator(".upnext")).toContainText("End of the album");
    await button(page, "next").click();
    await expect(lcd(page).locator(".now-title")).toHaveText("He Is Risen; He Is Not Here");

    const speed = lcd(page).locator('[data-act="speed"]');
    await speed.click();
    await expect(speed).toHaveText("1.25×");
    const sleep = lcd(page).locator('[data-act="sleep"]');
    await expect(sleep).toHaveText("Sleep off");
    await sleep.click();
    await expect(sleep).toHaveText("Sleep 15:00");
    await sleep.click();
    await expect(sleep).toHaveText("Sleep 30:00");
    await sleep.click();
    await expect(sleep).toHaveText("Sleep: end of chapter");
    await page.reload();
    await expect(lcd(page).locator('[data-act="speed"]')).toHaveText("1.25×");
});

test("Write my answer opens a Daily Log entry with the question, and opens it again later", async ({ page, isMobile }) => {
    test.skip(isMobile, "the journal's three panes need a wide screen");
    await seed(page);
    await page.goto(`/apps/pages/journal.html#log/walk/mark-01`);
    const editor = page.locator(".entry-edit");
    await expect(editor).toBeVisible();
    await expect(editor.locator("#edit-kind")).toHaveValue("log");
    await expect(editor).toContainText("The Living Voice · Mark 1: Prepare Ye the Way");
    await expect(editor).toContainText("What is one thing you will lay down today to follow Jesus?");
    await editor.locator(".edit-body").click();
    await page.keyboard.type("My worry about work.");
    await expect(editor.locator(".edit-status")).toHaveText("Saved");
    await editor.getByRole("button", { name: "Done" }).click();
    await expect(page.locator(".entry-read .entry-body")).toHaveText("My worry about work.");

    // The same link later opens that answer, not a second entry.
    await page.goto(PAGE);
    await page.goto(`/apps/pages/journal.html#log/walk/mark-01`);
    await expect(page.locator(".entry-edit .edit-body")).toHaveText("My worry about work.");
    await page.locator('a.folder[data-folder="log"]').click();
    await expect(page.locator(".list-pane .row-text", { hasText: "My worry about work." })).toHaveCount(1);
});
