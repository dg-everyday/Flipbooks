/**
 * Daily Grace Reels (apps/components/daily-grace-reels.js): the card stays
 * hidden until a part is out, shows the newest drama with its parts, reveals a
 * scheduled part at its release time, plays a part in the full-screen player
 * from youtube-nocookie.com (previous, next, close), counts down into the next
 * part when one ends, remembers what was watched, previews before launch with
 * ?reels-preview, and says so when offline.
 *
 * The card is tested on its own page (tests/fixtures/daily-grace-reels.html)
 * with its own data, and YouTube is replaced by an empty page.
 */
import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const PAGE = "/tests/fixtures/daily-grace-reels.html";
const PLAYER = "/apps/pages/reels-player.html";
const WATCHED = "dailygrace:reels-watched";

const episode = (id, part, title, youtubeId, release, extra = {}) => ({
    id,
    part,
    title,
    name: `Framed · Part ${part}: ${title}`,
    passage: "Genesis 39",
    description: `${title}.`,
    youtube_id: youtubeId,
    release,
    duration: 80,
    cover: "",
    ...extra,
});

/** An older drama with one part out, then Framed: parts 1–2 out by Dec 15, part 3 scheduled, part 4 and the full cut not uploaded. */
const DATA = {
    series: "Daily Grace Reels",
    playlist_id: "",
    dramas: [
        {
            id: "older",
            title: "An Older Reel",
            passage: "Genesis 1",
            description: "An earlier drama.",
            cover: "",
            episodes: [episode("ep1", 1, "Beginning", "OLDER000001", "2026-12-01T19:00:00+08:00")],
        },
        {
            id: "framed",
            title: "Framed",
            passage: "Genesis 39",
            description: "Sold, trusted, framed.",
            cover: "",
            playlist_id: "PLtest",
            episodes: [
                episode("ep1", 1, "Sold", "FRAMED00001", "2026-12-14T19:00:00+08:00", { duration: 85 }),
                episode("ep2", 2, "The Offer", "FRAMED00002", "2026-12-15T19:00:00+08:00", { duration: 77 }),
                episode("ep3", 3, "The Garment", "FRAMED00003", "2026-12-16T19:00:00+08:00"),
                episode("ep4", 4, "Trusted Again", "", "2026-12-17T19:00:00+08:00"),
                { ...episode("full", 0, "The Full Story", "", "2026-12-19T19:00:00+08:00"), kind: "full" },
            ],
        },
    ],
};

const NOTHING_OUT = {
    dramas: [{ ...DATA.dramas[1], episodes: DATA.dramas[1].episodes.map((item) => ({ ...item, youtube_id: "" })) }],
};

async function setUp(page, { data = DATA, watched = null } = {}) {
    const youtube = [];
    await page.route("**/assets/dg-reels.json", (route) =>
        route.fulfill({ contentType: "application/json", body: JSON.stringify(data) }),
    );
    await page.route(/youtube(-nocookie)?\.com/, (route) => {
        youtube.push(route.request().url());
        return route.fulfill({
            contentType: "text/html",
            // A stand-in player that keeps the commands it is sent.
            body: "<!doctype html><title>player</title><script>window.commands = []; addEventListener('message', (e) => commands.push(e.data));</script>",
        });
    });
    await page.addInitScript(
        ([key, saved]) => {
            if (saved && !sessionStorage.getItem("seeded")) {
                sessionStorage.setItem("seeded", "1");
                localStorage.setItem(key, JSON.stringify(saved));
            }
        },
        [WATCHED, watched],
    );
    return youtube;
}

/** The test page as if on the live site (https://dailygrace.faith), served from the test server. */
const LIVE_PAGE = `https://dailygrace.faith${PAGE}`;
async function onLiveSite(page, baseURL) {
    await page.route("https://dailygrace.faith/**", async (route) => {
        // The card's data stays the test's own (setUp), not the site's.
        if (new URL(route.request().url()).pathname.endsWith("/assets/dg-reels.json")) {
            await route.fallback();
            return;
        }
        const local = route.request().url().replace("https://dailygrace.faith", baseURL);
        await route.fulfill({ response: await route.fetch({ url: local }) });
    });
}

const card = (page) => page.locator("daily-grace-reels");
const chip = (page, id) => page.locator(`daily-grace-reels .part[data-ep="${id}"]`);
const dialog = (page) => page.locator("daily-grace-reels dialog");
const iframe = (page) => page.locator("daily-grace-reels dialog iframe");

test("the card stays hidden until a part is out", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-20T12:00:00+08:00"));
    await setUp(page, { data: NOTHING_OUT });
    await page.goto(PAGE);
    await page.waitForFunction(() => customElements.get("daily-grace-reels"));
    await page.waitForTimeout(300);
    await expect(card(page)).toBeHidden();
});

test("the newest drama shows its parts: out, scheduled and still to come", async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    const youtube = await setUp(page);
    await page.goto(PAGE);

    await expect(card(page)).toBeVisible();
    await expect(card(page).locator(".title")).toHaveText("Framed");
    await expect(card(page).locator(".passage")).toHaveText("Genesis 39 · KJV");
    await expect(card(page).locator(".status")).toHaveText("Start here: Episode 1 · Sold");
    await expect(card(page).locator(".part")).toHaveCount(5);
    await expect(chip(page, "ep1")).toBeEnabled();
    await expect(chip(page, "ep1")).toContainText("1:25");
    await expect(chip(page, "ep2")).toBeEnabled();
    await expect(chip(page, "ep3")).toBeDisabled();
    await expect(chip(page, "ep3")).toContainText("Tomorrow 7 PM");
    await expect(chip(page, "ep4")).toBeDisabled();
    await expect(chip(page, "full")).toContainText("Full story");
    await expect(card(page).locator(".other")).toHaveText("An Older Reel");
    // No link out to the YouTube playlist: everything plays here.
    await expect(card(page).locator(".playlist")).toHaveCount(0);
    // The cover is the picture alone, with no play badge over it.
    await expect(card(page).locator(".cover .play")).toHaveCount(0);

    // Our own covers only: nothing is fetched from YouTube until a part is opened.
    expect(youtube).toEqual([]);
    expect(errors).toEqual([]);
});

test("a part plays in the player, steps to the next, and is ticked when closed", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(PAGE);

    await chip(page, "ep1").click();
    await expect(dialog(page)).toBeVisible();
    await expect(iframe(page)).toHaveAttribute("src", /^https:\/\/www\.youtube-nocookie\.com\/embed\/FRAMED00001\?/);
    await expect(iframe(page)).toHaveAttribute("src", /autoplay=1/);
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 1: Sold");
    await expect(dialog(page).locator(".yt")).toHaveAttribute("href", "https://www.youtube.com/shorts/FRAMED00001");
    await expect(dialog(page).locator(".back")).toBeHidden();
    await expect(dialog(page).locator(".forward")).toHaveAttribute("aria-label", "Next: Episode 2");
    // "Ep. 2" with one chevron: Episode 2 is the last one out after this.
    await expect(dialog(page).locator(".forward")).toHaveText("Ep. 2");
    await expect(dialog(page).locator(".forward")).not.toHaveClass(/more/);
    // "Watch on YouTube" is in the top bar, not between the buttons.
    await expect(dialog(page).locator(".bar .yt")).toBeVisible();

    await dialog(page).locator(".forward").click();
    await expect(iframe(page)).toHaveAttribute("src", /embed\/FRAMED00002\?/);
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
    // Episode 3 is not out yet, so there is no next.
    await expect(dialog(page).locator(".forward")).toBeHidden();

    await dialog(page).locator(".close").click();
    await expect(dialog(page)).toBeHidden();
    await expect(iframe(page)).toHaveCount(0);
    await expect(chip(page, "ep1")).toHaveClass(/watched/);
    await expect(chip(page, "ep2")).toHaveClass(/watched/);
    await expect(card(page).locator(".status")).toHaveText("Episode 3 · The Garment arrives tomorrow 7 PM");

    const saved = await page.evaluate((key) => JSON.parse(localStorage.getItem(key)), WATCHED);
    expect(saved).toEqual({ framed: ["ep1", "ep2"] });
});

test("a returning viewer is offered their next part", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page, { watched: { framed: ["ep1"] } });
    await page.goto(PAGE);
    await expect(card(page).locator(".status")).toHaveText("New: Episode 2 · The Offer");
    await expect(chip(page, "ep2")).toHaveClass(/next/);
    await card(page).locator(".cover").click();
    await expect(iframe(page)).toHaveAttribute("src", /embed\/FRAMED00002\?/);
});

test("when a part ends, the next one starts after a countdown", async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-15T20:00:00+08:00") });
    await setUp(page);
    await page.goto(PAGE);
    await chip(page, "ep1").click();
    await expect(iframe(page)).toHaveAttribute("src", /FRAMED00001/);

    const player = page.frameLocator("daily-grace-reels dialog iframe");
    await player.locator("title").waitFor({ state: "attached" });
    const frame = page.frames().find((item) => item.url().includes("FRAMED00001"));
    await frame.evaluate(() => parent.postMessage(JSON.stringify({ event: "onStateChange", info: 0 }), "*"));

    await expect(dialog(page).locator(".ended")).toBeVisible();
    await expect(dialog(page).locator(".go-next")).toHaveText("Episode 2: The Offer (5)");
    await page.clock.runFor(5500);
    await expect(iframe(page)).toHaveAttribute("src", /FRAMED00002/);
    await expect(dialog(page).locator(".ended")).toBeHidden();
});

test("Watch on YouTube pauses the part here before YouTube opens", async ({ page, context }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    // The new tab goes nowhere real.
    await context.route(/youtube\.com\/shorts/, (route) => route.fulfill({ contentType: "text/html", body: "<title>YouTube</title>" }));
    await page.goto(PAGE);
    await chip(page, "ep1").click();
    const player = page.frameLocator("daily-grace-reels dialog iframe");
    await player.locator("title").waitFor({ state: "attached" });
    const frame = page.frames().find((item) => item.url().includes("FRAMED00001"));

    const popup = page.waitForEvent("popup");
    await dialog(page).locator(".yt").click();
    await (await popup).close();
    await expect
        .poll(() => frame.evaluate(() => window.commands.map((data) => JSON.parse(data)).filter((data) => data.event === "command").map((data) => data.func)))
        .toEqual(["pauseVideo"]);
    // The player stays open on the same part, ready to carry on.
    await expect(dialog(page)).toBeVisible();
    await expect(iframe(page)).toHaveAttribute("src", /FRAMED00001/);
});

test("a scheduled part appears at its release time", async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-16T18:59:30+08:00") });
    await setUp(page);
    await page.goto(PAGE);
    await expect(chip(page, "ep3")).toBeDisabled();
    await page.clock.runFor(60_000);
    await expect(chip(page, "ep3")).toBeEnabled();
    await expect(chip(page, "ep3")).toContainText("The Garment");
});

test("a part with a showing_date plays from the start of that day, whatever its release time", async ({ page }) => {
    // Part 3 shows on Dec 16, so its release time that evening no longer holds it back.
    const data = {
        ...DATA,
        dramas: [
            DATA.dramas[0],
            {
                ...DATA.dramas[1],
                episodes: DATA.dramas[1].episodes.map((item) =>
                    item.id === "ep3" ? { ...item, showing_date: "2026-12-16" } : item,
                ),
            },
        ],
    };
    await page.clock.install({ time: new Date("2026-12-15T23:59:30+08:00") });
    await setUp(page, { data });
    await page.goto(PAGE);
    await expect(chip(page, "ep3")).toBeDisabled();
    // A showing date has no time of day, and Dec 16 is the reader's next day: "Tomorrow".
    await expect(chip(page, "ep3").locator(".meta")).toHaveText("See it Tomorrow");
    await expect(chip(page, "ep3")).toHaveAttribute("aria-label", "Episode 3: The Garment, arrives tomorrow");
    await page.clock.runFor(60_000);
    await expect(chip(page, "ep3")).toBeEnabled();
    await expect(chip(page, "ep3")).toContainText("The Garment");
});

test("a part two days off names its day, and says \"Tomorrow\" from midnight without a reload", async ({ page }) => {
    const data = {
        ...DATA,
        dramas: [
            DATA.dramas[0],
            {
                ...DATA.dramas[1],
                episodes: DATA.dramas[1].episodes.map((item) =>
                    item.id === "ep3" ? { ...item, showing_date: "2026-12-17" } : item,
                ),
            },
        ],
    };
    await page.clock.install({ time: new Date("2026-12-15T23:59:30+08:00") });
    await setUp(page, { data });
    await page.goto(PAGE);
    await expect(chip(page, "ep3").locator(".meta")).toHaveText("See it Thursday");
    await page.clock.runFor(60_000);
    await expect(chip(page, "ep3").locator(".meta")).toHaveText("See it Tomorrow");
    await expect(chip(page, "ep3")).toBeDisabled();
});

test("a timed part two days off names its day and time", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-14T20:00:00+08:00"));
    await setUp(page);
    await page.goto(PAGE);
    await expect(chip(page, "ep3")).toContainText("Wed 7 PM");
});

test("?reels-preview shows every uploaded part before launch", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-11-30T12:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PAGE}?reels-preview`);
    await expect(card(page)).toBeVisible();
    await expect(chip(page, "ep3")).toBeEnabled();
    await expect(chip(page, "ep4")).toBeDisabled();
});

test("offline, the player says to connect instead of loading YouTube", async ({ page, context }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    const youtube = await setUp(page);
    await page.goto(PAGE);
    await expect(card(page)).toBeVisible();
    await context.setOffline(true);
    await chip(page, "ep1").click();
    await expect(dialog(page).locator(".notice")).toBeVisible();
    await expect(iframe(page)).toHaveCount(0);
    await context.setOffline(false);
    expect(youtube).toEqual([]);
});

test("the player fits the window, with nothing to scroll", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(PAGE);
    for (const size of [{ width: 640, height: 1300 }, { width: 1400, height: 800 }, { width: 390, height: 660 }]) {
        await page.setViewportSize(size);
        await chip(page, "ep1").click();
        await expect(dialog(page)).toBeVisible();
        const fit = await dialog(page).evaluate((d) => {
            const frame = d.querySelector(".frame").getBoundingClientRect();
            return {
                overflow: d.scrollWidth > d.clientWidth || d.scrollHeight > d.clientHeight,
                inside: frame.left >= 0 && frame.top >= 0 && frame.right <= innerWidth + 0.5 && frame.bottom <= innerHeight + 0.5,
                ratio: frame.width / frame.height,
            };
        });
        expect(fit.overflow, `${size.width}x${size.height}`).toBe(false);
        expect(fit.inside, `${size.width}x${size.height}`).toBe(true);
        expect(fit.ratio).toBeCloseTo(9 / 16, 2);
        // The page behind doesn't scroll, so no page scrollbar shows beside the player.
        expect(await page.evaluate(() => getComputedStyle(document.documentElement).overflow)).toBe("hidden");
        await dialog(page).locator(".close").click();
        await expect(dialog(page)).toBeHidden();
        // Scrolling comes back with the close event, a moment after the player closes.
        await expect.poll(() => page.evaluate(() => document.documentElement.style.overflow)).toBe("");
    }
});

test("the episodes slide sideways with no scrollbar and no buttons; a mouse drag and the arrow keys move them", async ({ page }) => {
    test.skip(test.info().project.name !== "desktop", "a mouse and keyboard");
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.setViewportSize({ width: 420, height: 900 });
    await page.goto(PAGE);
    const strip = card(page).locator(".parts");
    await expect(chip(page, "ep1")).toContainText("Episode 1");
    const box = await strip.evaluate((el) => ({ scroll: el.scrollWidth > el.clientWidth, bar: el.offsetHeight - el.clientHeight }));
    expect(box.scroll).toBe(true);
    expect(box.bar).toBe(0);
    await expect(card(page).locator(".rail button:not(.part)")).toHaveCount(0);

    // A drag to the left slides the strip on, and opens nothing.
    const area = await strip.boundingBox();
    await page.mouse.move(area.x + 300, area.y + 60);
    await page.mouse.down();
    await page.mouse.move(area.x + 40, area.y + 60, { steps: 10 });
    await page.mouse.up();
    await expect.poll(() => strip.evaluate((el) => el.scrollLeft)).toBeGreaterThan(50);
    await expect(dialog(page)).toBeHidden();

    // The arrow keys step between the episodes that are out, and bring them into view.
    await chip(page, "ep2").focus({ preventScroll: true });
    await page.keyboard.press("ArrowRight");
    await expect(chip(page, "ep2")).toBeFocused(); // Episodes 3 and 4 and the full story aren't out yet.
    await page.keyboard.press("ArrowLeft");
    await expect(chip(page, "ep1")).toBeFocused();
    await expect.poll(() => strip.evaluate((el) => el.scrollLeft)).toBeLessThan(10);
    // A plain click still opens one.
    await chip(page, "ep1").click();
    await expect(dialog(page)).toBeVisible();
});

test("the share button, top right in the share red, shares a link to the card", async ({ page, baseURL }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__shared = [];
        navigator.share = async (data) => {
            window.__shared.push(data);
        };
    });
    await setUp(page);
    await onLiveSite(page, baseURL);
    await page.goto(LIVE_PAGE);
    const share = card(page).locator(".share");
    await expect(share).toBeVisible();
    await expect(share).toHaveAttribute("aria-label", "Share Framed");
    // The same red as the poster's share button (--action, #c62828).
    expect(await share.evaluate((b) => getComputedStyle(b).backgroundColor)).toBe("rgb(198, 40, 40)");
    const cardBox = await card(page).locator(".card").boundingBox();
    const shareBox = await share.boundingBox();
    expect(cardBox.x + cardBox.width - (shareBox.x + shareBox.width)).toBeLessThan(24);
    expect(shareBox.y - cardBox.y).toBeLessThan(24);

    await share.click();
    const shared = await page.evaluate(() => window.__shared);
    expect(shared).toHaveLength(1);
    // The drama's own page, which previews with its picture (assets/scripts/build-reel-pages.mjs).
    expect(shared[0].url).toBe("https://dailygrace.faith/r/framed.html");
    expect(shared[0].title).toContain("Framed");
});

test("with no share sheet, the share button copies the link", async ({ page, baseURL }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__copied = [];
        Object.defineProperty(navigator, "share", { value: undefined, configurable: true });
        Object.defineProperty(navigator, "clipboard", {
            value: { writeText: async (text) => window.__copied.push(text) },
            configurable: true,
        });
    });
    await setUp(page);
    await onLiveSite(page, baseURL);
    await page.goto(LIVE_PAGE);
    await card(page).locator(".share").click();
    await expect(page.locator(".reels-share-note")).toHaveText("Link copied");
    expect(await page.evaluate(() => window.__copied)).toEqual(["https://dailygrace.faith/r/framed.html"]);
});

test("the player's share icon, between the episode buttons, shares the episode playing", async ({ page, baseURL }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__shared = [];
        navigator.share = async (data) => {
            window.__shared.push(data);
        };
    });
    await setUp(page);
    await onLiveSite(page, baseURL);
    await page.goto(LIVE_PAGE);
    await chip(page, "ep2").click();
    const share = dialog(page).locator(".share-ep");
    await expect(share).toBeVisible();
    // The icon alone: no word and no background.
    await expect(share).toHaveText("");
    await expect(share).toHaveAttribute("aria-label", "Share this episode");
    expect(await share.evaluate((b) => getComputedStyle(b).backgroundColor)).toBe("rgba(0, 0, 0, 0)");
    // The icon itself is a bright red (#ff3b3b), to stand out on the black bar.
    expect(await share.evaluate((b) => getComputedStyle(b).color)).toBe("rgb(255, 59, 59)");
    // In the bottom row, between "‹ Ep. 1" and the (hidden) next button, near the middle.
    const boxes = await dialog(page).evaluate((d) => {
        const box = (sel) => d.querySelector(sel).getBoundingClientRect();
        return { share: box(".share-ep"), back: box(".back"), controls: box(".controls"), width: innerWidth };
    });
    expect(boxes.share.top).toBeGreaterThanOrEqual(boxes.controls.top);
    expect(boxes.share.left).toBeGreaterThan(boxes.back.right);
    expect(Math.abs(boxes.share.left + boxes.share.width / 2 - boxes.width / 2)).toBeLessThan(4);

    await share.click();
    const shared = await page.evaluate(() => window.__shared);
    expect(shared).toHaveLength(1);
    expect(shared[0].url).toBe("https://dailygrace.faith/r/framed/ep2.html");
    expect(shared[0].title).toBe("Framed, Episode 2: The Offer - a Bible drama from Daily Grace Reels");
});

test("with no share sheet, the player's share icon copies the link and says so over the player", async ({ page, baseURL }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__copied = [];
        Object.defineProperty(navigator, "share", { value: undefined, configurable: true });
        Object.defineProperty(navigator, "clipboard", {
            value: { writeText: async (text) => window.__copied.push(text) },
            configurable: true,
        });
    });
    await setUp(page);
    await onLiveSite(page, baseURL);
    await page.goto(LIVE_PAGE);
    await chip(page, "ep1").click();
    await dialog(page).locator(".share-ep").click();
    await expect(dialog(page).locator(".reels-share-note")).toHaveText("Link copied");
    await expect(dialog(page).locator(".reels-share-note")).toBeVisible();
    expect(await page.evaluate(() => window.__copied)).toEqual(["https://dailygrace.faith/r/framed/ep1.html"]);
});

test("off the live site (localhost), the links are the player page, which plays the episode", async ({ page, baseURL }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__shared = [];
        navigator.share = async (data) => {
            window.__shared.push(data);
        };
    });
    await setUp(page);
    await page.goto(PAGE);
    // The card's share button: the drama on the player page.
    await card(page).locator(".share").click();
    await chip(page, "ep2").click();
    await dialog(page).locator(".share-ep").click();
    const [drama, episode] = await page.evaluate(() => window.__shared);
    // The /r/ pages are only written on deploy, so the links name the player page.
    expect(drama.url).toBe(`${baseURL}${PLAYER}?reel=framed`);
    expect(episode.url).toBe(`${baseURL}${PLAYER}?reel=framed&ep=ep2`);

    await page.goto("about:blank");
    await page.goto(episode.url);
    await expect(dialog(page)).toBeVisible();
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
});

test("the player page plays the episode in its address, with no card, and the address follows the episode", async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PLAYER}?reel=framed&ep=ep2`);
    await expect(dialog(page)).toBeVisible();
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
    await expect(iframe(page)).toHaveAttribute("src", /embed\/FRAMED00002\?/);
    await expect(card(page).locator(".card")).toBeHidden();
    await expect(page).toHaveTitle("Framed, Episode 2: The Offer — Daily Grace Reels");

    await dialog(page).locator(".back").click();
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 1: Sold");
    expect(page.url()).toMatch(/reels-player\.html\?reel=framed&ep=ep1$/);
    const saved = await page.evaluate((key) => JSON.parse(localStorage.getItem(key)), WATCHED);
    expect(saved).toEqual({ framed: ["ep2", "ep1"] });
    expect(errors).toEqual([]);
});

test("the player page, given a drama alone, plays the reader's next episode", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PLAYER}?reel=framed`);
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 1: Sold");

    // Someone who has seen Episode 1 gets Episode 2; an episode not out yet does the same.
    await page.goto(`${PLAYER}?reel=framed&ep=ep3`);
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
});

test("the player page's Close goes to the home page's Reels card, on that drama", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PLAYER}?reel=framed&ep=ep1`);
    await expect(dialog(page)).toBeVisible();
    await page.route(/\/\?reel=framed$/, (route) => route.fulfill({ contentType: "text/html", body: "<title>home</title>" }));
    await dialog(page).locator(".close").click();
    await page.waitForURL(/\/\?reel=framed#daily-grace-reels$/);
});

test("the player page says so when nothing is out, and links to the home page", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page, { data: NOTHING_OUT });
    await page.goto(`${PLAYER}?reel=framed&ep=ep1`);
    await expect(card(page).locator(".gone")).toContainText("isn't out yet");
    await expect(card(page).locator(".gone a")).toHaveAttribute("href", /\/\?reel=framed#daily-grace-reels$/);
    await expect(dialog(page)).toBeHidden();
});

test("on the home page, an episode's address (an older shared link) goes to the player page", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PAGE}?reel=framed&ep=ep2#daily-grace-reels`);
    await page.waitForURL(/reels-player\.html\?reel=framed&ep=ep2$/);
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
});

test("the card's name is larger than the drama's title, with the film strip", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(PAGE);
    await expect(card(page).locator("h2.name")).toHaveText("Daily Grace Reels");
    const sizes = await card(page).evaluate((el) => ({
        name: parseFloat(getComputedStyle(el.shadowRoot.querySelector(".name")).fontSize),
        title: parseFloat(getComputedStyle(el.shadowRoot.querySelector(".title")).fontSize),
    }));
    expect(sizes.name).toBeGreaterThan(sizes.title);
    // The share button sits beside the heading, not in it.
    await expect(card(page).locator("h2.name .share")).toHaveCount(0);
});

test("a shared link (?reel=…) opens the card on that drama", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page);
    await page.goto(`${PAGE}?reel=older#daily-grace-reels`);
    await expect(card(page).locator(".title")).toHaveText("An Older Reel");
});

test("each drama gets a share page that previews with its own picture and opens the player page", async ({ page }) => {
    const folder = mkdtempSync(join(tmpdir(), "reel-pages-"));
    execFileSync(process.execPath, [fileURLToPath(new URL("../assets/scripts/build-reel-pages.mjs", import.meta.url)), folder]);
    const html = readFileSync(join(folder, "r", "framed.html"), "utf8");
    expect(html).toContain('<meta property="og:url" content="https://dailygrace.faith/r/framed.html" />');
    expect(html).toContain('<meta property="og:image" content="https://dailygrace.faith/assets/images/reels/framed/share.jpg" />');
    expect(html).toContain('<meta property="og:title" content="Framed - a Bible drama from Daily Grace Reels" />');
    expect(html).toContain('<meta name="robots" content="noindex" />');
    // Crawlers follow a refresh and would preview the home page instead.
    expect(html).not.toContain("http-equiv");
    // It marks the visit as one from a shared link: no quiz and no avatar on the home page.
    expect(html).toContain('sessionStorage.setItem("dailygrace:shared-visit", "1")');
    // The picture it names is in the site.
    expect(readFileSync("assets/images/reels/framed/share.jpg").length).toBeGreaterThan(10_000);

    await page.route("**/r/framed.html", (route) =>
        route.fulfill({ path: join(folder, "r", "framed.html"), contentType: "text/html; charset=utf-8" }),
    );
    await page.goto("/r/framed.html", { waitUntil: "commit" });
    await page.waitForURL(/\/apps\/pages\/reels-player\.html\?reel=framed$/);

    // A drama's link with ?ep= (shared before the episode pages) carries its episode along.
    await page.route("**/r/framed.html?ep=ep2", (route) =>
        route.fulfill({ path: join(folder, "r", "framed.html"), contentType: "text/html; charset=utf-8" }),
    );
    await page.goto("/r/framed.html?ep=ep2", { waitUntil: "commit" });
    await page.waitForURL(/\/apps\/pages\/reels-player\.html\?reel=framed&ep=ep2$/);
});

test("each episode gets a share page that previews with its own picture and opens it in the player", async ({ page }) => {
    const folder = mkdtempSync(join(tmpdir(), "reel-pages-"));
    execFileSync(process.execPath, [fileURLToPath(new URL("../assets/scripts/build-reel-pages.mjs", import.meta.url)), folder]);
    const html = readFileSync(join(folder, "r", "framed", "ep2.html"), "utf8");
    expect(html).toContain('<meta property="og:url" content="https://dailygrace.faith/r/framed/ep2.html" />');
    expect(html).toContain('<meta property="og:image" content="https://dailygrace.faith/assets/images/reels/framed/share-ep2.jpg" />');
    expect(html).toContain('<meta property="og:title" content="Framed, Episode 2: The Offer - a Bible drama from Daily Grace Reels" />');
    expect(html).toContain('<meta name="robots" content="noindex" />');
    expect(html).not.toContain("http-equiv");
    expect(readFileSync(join(folder, "r", "framed", "full.html"), "utf8")).toContain("Framed, The Full Story");
    // Every episode's picture is in the site (tools/microdramas/make_share_cards.py).
    const data = JSON.parse(readFileSync("assets/dg-reels.json", "utf8"));
    for (const drama of data.dramas) {
        for (const item of drama.episodes) {
            expect(readFileSync(`assets/images/reels/${drama.id}/share-${item.id}.jpg`).length).toBeGreaterThan(10_000);
        }
    }

    await page.route("**/r/framed/ep2.html", (route) =>
        route.fulfill({ path: join(folder, "r", "framed", "ep2.html"), contentType: "text/html; charset=utf-8" }),
    );
    await page.goto("/r/framed/ep2.html", { waitUntil: "commit" });
    await page.waitForURL(/\/apps\/pages\/reels-player\.html\?reel=framed&ep=ep2$/);
});

test("on a phone the video takes the full width, with the episode buttons under it, and asks for fullscreen", async ({ page }) => {
    test.skip(test.info().project.name !== "android", "a phone's screen");
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.addInitScript(() => {
        window.__fullscreen = [];
        Element.prototype.requestFullscreen = function () {
            window.__fullscreen.push(this.localName);
            return Promise.resolve();
        };
    });
    await setUp(page);
    await page.goto(PAGE);
    await chip(page, "ep1").tap();
    await expect(dialog(page)).toBeVisible();
    const layout = await dialog(page).evaluate((d) => {
        const box = (sel) => d.querySelector(sel).getBoundingClientRect();
        return { width: innerWidth, frame: box(".frame"), yt: box(".yt"), bar: box(".bar"), forward: box(".forward"), back: box(".back") };
    });
    expect(Math.round(layout.frame.width)).toBe(layout.width);
    // "Watch on YouTube" is in the top bar; the episode buttons are in the row under the video.
    expect(layout.yt.bottom).toBeLessThanOrEqual(layout.bar.bottom + 1);
    expect(layout.forward.top).toBeGreaterThanOrEqual(layout.frame.bottom - 1);
    expect(await page.evaluate(() => window.__fullscreen)).toEqual(["dialog"]);
});

test("the episode buttons read \"‹ Ep. 1\" and \"Ep. 3 »\": two chevrons while more episodes lie that way", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-11-30T12:00:00+08:00"));
    await setUp(page);
    // In preview Episodes 1-3 play (Episode 4 and the full story have no video yet).
    await page.goto(`${PAGE}?reels-preview`);
    const back = dialog(page).locator(".back");
    const forward = dialog(page).locator(".forward");

    await chip(page, "ep1").click();
    await expect(back).toBeHidden();
    await expect(forward).toHaveText("Ep. 2");
    await expect(forward).toHaveClass(/more/);
    await expect(forward.locator("svg path")).toHaveAttribute("d", /M5 5l7 7-7 7M12 5/);

    await forward.click();
    await expect(dialog(page).locator(".now-part")).toHaveText("Episode 2: The Offer");
    await expect(back).toHaveText("Ep. 1");
    await expect(back).not.toHaveClass(/more/);
    await expect(forward).toHaveText("Ep. 3");
    await expect(forward).not.toHaveClass(/more/);

    await forward.click();
    await expect(back).toHaveText("Ep. 2");
    await expect(back).toHaveClass(/more/);
    await expect(forward).toBeHidden();
    await expect(back).toHaveAttribute("aria-label", "Previous: Episode 2");
});

test.describe("on a 24-hour clock", () => {
    test.use({ locale: "en-GB" });

    test("a part to come keeps its minutes (19:00, not 19)", async ({ page }) => {
        await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
        await setUp(page);
        await page.goto(PAGE);
        await expect(chip(page, "ep3")).toContainText("Tomorrow 19:00");
    });
});

// ---------------------------------------------------------------- Now Showing and the shelf page

/** The older drama marked Now Showing (current_drama_id), while Framed is the newest. */
const SHOWING_OLDER = { ...DATA, current_drama_id: "older" };

test("the card shows the drama Now Showing, with its badge, over the newest", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page, { data: SHOWING_OLDER });
    await page.goto(PAGE);
    await expect(card(page).locator(".title")).toHaveText("An Older Reel");
    await expect(card(page).locator(".body .showing")).toBeVisible();
    await expect(card(page).locator(".body .showing")).toHaveText(/Now Showing/i);
    await expect(card(page).locator(".body .showing svg")).toHaveCount(1);
    // Another drama, picked under "More reels", has no badge.
    await card(page).locator(".other").click();
    await expect(card(page).locator(".title")).toHaveText("Framed");
    await expect(card(page).locator(".body .showing")).toBeHidden();
});

test("a drama Now Showing with nothing out yet gives way to the newest drama", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-10T12:00:00+08:00"));
    await setUp(page, { data: { ...DATA, current_drama_id: "framed" } });
    await page.goto(PAGE);
    await expect(card(page).locator(".title")).toHaveText("An Older Reel");
    await expect(card(page).locator(".body .showing")).toBeHidden();
});

const SHELF = "/apps/pages/daily-grace-reels.html";

test("the Reels page lists every drama, the one Now Showing first, and plays a part over the page", async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await setUp(page, { data: SHOWING_OLDER });
    await page.goto(SHELF);
    await expect(page).toHaveTitle("Daily Grace Reels");
    const cards = page.locator("daily-grace-reels .shelf .card");
    await expect(cards).toHaveCount(2);
    await expect(cards.nth(0).locator(".title")).toHaveText("An Older Reel");
    await expect(cards.nth(0).locator(".showing")).toBeVisible();
    await expect(cards.nth(1).locator(".title")).toHaveText("Framed");
    await expect(cards.nth(1).locator(".showing")).toHaveCount(0);
    // The home page's single card is not on this page.
    await expect(page.locator("daily-grace-reels > .card, daily-grace-reels .card:not([data-drama])")).toBeHidden();

    // A part still to come can't be played; one that is out plays in the player, here.
    await expect(cards.nth(1).locator('.part[data-ep="ep3"]')).toBeDisabled();
    await cards.nth(1).locator('.part[data-ep="ep2"]').click();
    await expect(dialog(page)).toBeVisible();
    await expect(iframe(page)).toHaveAttribute("src", /youtube-nocookie\.com\/embed\/FRAMED00002/);
    await expect(page.locator("daily-grace-reels .now-drama")).toHaveText("Framed");
    await page.locator("daily-grace-reels .close").click();
    await expect(dialog(page)).toBeHidden();
    await expect(page).toHaveURL(new RegExp(`${SHELF}$`));
    // Opened, so ticked.
    await expect(page.locator('daily-grace-reels .shelf .card[data-drama="framed"] .part[data-ep="ep2"]')).toHaveClass(/watched/);
    expect(errors).toEqual([]);
});

test("the Reels page releases a scheduled part at its time", async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-16T18:59:00+08:00") });
    await setUp(page);
    await page.goto(SHELF);
    const ep3 = page.locator('daily-grace-reels .shelf .card[data-drama="framed"] .part[data-ep="ep3"]');
    await expect(ep3).toBeDisabled();
    await page.clock.runFor(2 * 60 * 1000);
    await expect(ep3).toBeEnabled();
});

test("the Reels page is in the Bible Study Guides menu, after the Archives", async ({ page }) => {
    await page.goto("/");
    const items = page.locator("study-guide-menu .menu-grid a.menu-item");
    await expect(items.filter({ hasText: "Daily Grace Reels" })).toHaveCount(1, { timeout: 15000 });
    const hrefs = await items.evaluateAll((links) => links.map((link) => link.getAttribute("href")));
    const archives = hrefs.findIndex((href) => href.endsWith("library.html"));
    expect(hrefs[archives + 1]).toMatch(/daily-grace-reels\.html$/);
});

test("the live data: 300 is Now Showing, one part a day from Dec 14, the full cut on Dec 18", () => {
    const data = JSON.parse(readFileSync(new URL("../assets/dg-reels.json", import.meta.url), "utf8"));
    expect(data.current_drama_id).toBe("300");
    const showing = (id) =>
        Object.fromEntries(data.dramas.find((item) => item.id === id).episodes.map((item) => [item.id, item.showing_date]));
    expect(showing("300")).toEqual({
        ep1: "2026-12-14",
        ep2: "2026-12-15",
        ep3: "2026-12-16",
        ep4: "2026-12-17",
        full: "2026-12-18",
    });
    expect(showing("father-who-ran")).toEqual({
        ep1: "2026-12-07",
        ep2: "2026-12-08",
        ep3: "2026-12-09",
        ep4: "2026-12-10",
        full: "2026-12-11",
    });
    expect(showing("fourth-man")).toEqual({
        ep1: "2026-12-01",
        ep2: "2026-12-02",
        ep3: "2026-12-03",
        ep4: "2026-12-04",
        full: "2026-12-05",
    });
    expect(Object.values(showing("framed"))).toEqual(Array(5).fill("2026-12-01"));
    // Every YouTube ID is a real one and none is used twice.
    const ids = [];
    for (const drama of data.dramas) {
        for (const item of drama.episodes) {
            expect(item.youtube_id).toMatch(/^[\w-]{11}$/);
            ids.push(item.youtube_id);
        }
    }
    expect(new Set(ids).size).toBe(ids.length);
});

/** Five dramas with a part out; the second is Now Showing. */
const MANY = {
    ...DATA,
    current_drama_id: "d2",
    dramas: ["The First Reel", "The Second Reel", "The Third Reel", "The Fourth Reel", "The Fifth Reel"].map((title, index) => ({
        ...DATA.dramas[0],
        id: `d${index + 1}`,
        title,
    })),
};

/** The "More reels" row: its pills' texts, and whether they all sit on one line. */
async function moreRow(page) {
    return card(page).locator(".more").evaluate((row) => {
        const items = [...row.children];
        const tops = items.map((item) => Math.round(item.getBoundingClientRect().top + item.getBoundingClientRect().height / 2));
        return {
            pills: [...row.querySelectorAll("button.other")].map((item) => item.textContent),
            archive: row.querySelector("a.other")?.getAttribute("href") ?? null,
            archiveText: row.querySelector("a.other")?.textContent.replace(/\s+/g, " ").trim() ?? null,
            oneLine: Math.max(...tops) - Math.min(...tops) < 10,
        };
    });
}

test("More reels lists every other drama when they fit on one line", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.setViewportSize({ width: 1400, height: 900 });
    await setUp(page, { data: MANY });
    await page.goto(PAGE);
    await expect(card(page).locator(".title")).toHaveText("The Second Reel");
    const row = await moreRow(page);
    expect(row.pills).toEqual(["The First Reel", "The Third Reel", "The Fourth Reel", "The Fifth Reel"]);
    expect(row.archive).toBeNull();
    expect(row.oneLine).toBe(true);
});

test("More reels that would wrap shows the newest, Now Showing kept, and a More… pill; never fewer than one", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-15T20:00:00+08:00"));
    await page.setViewportSize({ width: 1400, height: 900 });
    await setUp(page, { data: MANY });
    // Another drama picked: the one Now Showing is among "More reels" now.
    await page.goto(`${PAGE}?reel=d5`);
    await expect(card(page).locator(".title")).toHaveText("The Fifth Reel");

    const seen = new Set();
    for (const width of [900, 760, 640, 560, 480, 420, 360, 320]) {
        await page.setViewportSize({ width, height: 900 });
        // Settled once refitted: on one line, or down to the newest alone.
        await expect
            .poll(async () => {
                const row = await moreRow(page);
                return row.oneLine || row.pills.length === 1;
            }, { message: `refitted at ${width}px` })
            .toBe(true);
        const row = await moreRow(page);
        seen.add(row.pills.length);
        if (row.pills.length === 4) {
            expect(row.archive).toBeNull();
            expect(row.oneLine).toBe(true);
            continue;
        }
        expect(row.archive, `archive pill at ${width}px`).toMatch(/\/apps\/pages\/daily-grace-reels\.html$/);
        expect(row.archiveText).toBe("More…");
        if (row.pills.length === 2) {
            expect(row.oneLine, `two on one line at ${width}px`).toBe(true);
            expect(row.pills).toEqual(["The Second Reel", "The Fourth Reel"]);
        } else {
            // Even two would wrap: the newest stays.
            expect(row.pills).toEqual(["The Fourth Reel"]);
        }
    }
    expect([...seen].sort()).toEqual([1, 2, 4]);

    // Back to a wide window: every drama again.
    await page.setViewportSize({ width: 1400, height: 900 });
    await expect.poll(async () => (await moreRow(page)).pills.length).toBe(4);
});
