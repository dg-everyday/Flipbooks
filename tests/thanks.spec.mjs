/**
 * The Thank You page (apps/pages/thank-you.html) and the footer's "Thank you
 * to our supporters" link: names from assets/thanks.json whose gift is inside
 * the past month; with none, neither is shown.
 */
import { test, expect } from "@playwright/test";
import { manilaToday, monthBefore, recentDonors } from "../assets/scripts/thanks.js";

/** A day `days` before today in Manila, as YYYY-MM-DD. */
function daysAgo(days) {
    return manilaToday(new Date(Date.now() - days * 86_400_000));
}

const RECENT = [
    { name: "Recent One", date: daysAgo(1) },
    { name: "Recent Two", date: daysAgo(10) },
];
const OLD = [{ name: "Old Giver", date: daysAgo(45) }];

/** Serves thanks.json with these donors. */
async function serveThanks(page, donors) {
    await page.route(/\/assets\/thanks\.json/, (route) =>
        route.fulfill({ contentType: "application/json", body: JSON.stringify({ donors }) }),
    );
}

test.describe("which names are shown", () => {
    test("one month back, today included, the future and bad entries left out", () => {
        const donors = [
            { name: "Edge Out", date: "2026-11-14" },
            { name: "Edge In", date: "2026-11-15" },
            { name: "Today", date: "2026-12-14" },
            { name: "Tomorrow", date: "2026-12-15" },
            { name: "", date: "2026-12-10" },
            { name: "No Date" },
            { name: "Bad Date", date: "Dec 10" },
        ];
        expect(recentDonors(donors, "2026-12-14")).toEqual(["Today", "Edge In"]);
    });

    test("newest first, each name once", () => {
        const donors = [
            { name: "Anna", date: "2026-12-01" },
            { name: "Ben", date: "2026-12-05" },
            { name: "anna", date: "2026-12-09" },
        ];
        expect(recentDonors(donors, "2026-12-14")).toEqual(["anna", "Ben"]);
    });

    test("the month before keeps to the shorter month's last day", () => {
        expect(monthBefore("2026-03-31")).toBe("2026-02-28");
        expect(monthBefore("2026-01-15")).toBe("2025-12-15");
        expect(recentDonors("not a list")).toEqual([]);
    });
});

test.describe("the footer's link", () => {
    const link = (page) => page.locator("site-footer .footer-thanks");

    test.beforeEach(async ({ page }) => {
        await page.route(/dailygrace\.faith\/media\//, (route) => route.fulfill({ status: 404 }));
        await page.addInitScript(() => {
            localStorage.setItem("dailygrace:avatar", "AV-01");
            const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Manila" }).format(new Date());
            localStorage.setItem("dailygrace.trivia", JSON.stringify({ day, count: 99, last: Date.now() }));
        });
    });

    test("shows after Support while someone gave this month", async ({ page }) => {
        await serveThanks(page, [...RECENT, ...OLD]);
        await page.goto("/");
        await expect(link(page)).toBeVisible();
        await expect(link(page)).toHaveAttribute("href", /apps\/pages\/thank-you\.html$/);
        const order = await page
            .locator("site-footer")
            .evaluate((footer) => [...footer.shadowRoot.querySelectorAll(".footer-link")].map((el) => el.className));
        expect(order.indexOf("footer-link footer-thanks")).toBe(order.indexOf("footer-link footer-support") + 1);
    });

    test("is hidden when no gift is inside the month", async ({ page }) => {
        await serveThanks(page, OLD);
        await page.goto("/");
        await page.locator("site-footer .footer-support").scrollIntoViewIfNeeded();
        await expect(link(page)).toBeHidden();
    });
});

test.describe("the page", () => {
    test("lists this month's names, newest first, with the prayer at the bottom", async ({ page }) => {
        await serveThanks(page, [...OLD, ...RECENT]);
        await page.goto("/apps/pages/thank-you.html");
        await expect(page.getByRole("heading", { level: 1 })).toHaveText("Thank You");
        await expect(page.locator(".names li")).toHaveText(["Recent One", "Recent Two"]);
        await expect(page.locator(".prayer h2")).toHaveText("A prayer of thanks");
        await expect(page.locator(".prayer p")).toContainText("Amen.");
        const text = await page.locator("main").textContent();
        expect(text).not.toContain("Old Giver");
        expect(text).not.toMatch(/₱\s?\d|\$\s?\d|PHP\s?\d/);
    });

    test("its red share button copies the page's link where there is no share sheet", async ({ page }) => {
        await serveThanks(page, RECENT);
        await page.addInitScript(() => {
            delete Navigator.prototype.share;
            window.__copied = null;
            Object.defineProperty(navigator, "clipboard", {
                value: { writeText: async (text) => { window.__copied = text; } },
            });
        });
        await page.goto("/apps/pages/thank-you.html");
        const button = page.getByRole("button", { name: "Share this page" });
        await expect(button).toBeVisible();
        await button.click();
        await expect.poll(() => page.evaluate(() => window.__copied)).toBe("https://dailygrace.faith/apps/pages/thank-you.html");
        await expect(page.locator(".share-note")).toHaveText("Link copied");
    });

    test("a scroll that starts on the card moves the page", async ({ page, browserName, isMobile }) => {
        test.skip(browserName === "webkit" && isMobile, "no mouse wheel in mobile WebKit");
        // Enough names that the page is taller than any test screen.
        const many = Array.from({ length: 40 }, (_, i) => ({ name: `Supporter ${i + 1}`, date: daysAgo(i % 25) }));
        await serveThanks(page, many);
        await page.goto("/apps/pages/thank-you.html");
        const box = await page.locator(".thanks-card").boundingBox();
        await page.mouse.move(box.x + box.width / 2, box.y + 200);
        await page.mouse.wheel(0, 400);
        await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(50);
    });

    test("is not shown with no one to thank: the reader goes home", async ({ page }) => {
        await page.route(/dailygrace\.faith\/media\//, (route) => route.fulfill({ status: 404 }));
        await serveThanks(page, OLD);
        await page.goto("/apps/pages/thank-you.html");
        await page.waitForURL((url) => url.pathname.endsWith("/index.html") || url.pathname === "/");
    });
});
