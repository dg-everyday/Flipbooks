/**
 * "Help keep Daily Grace free" (<support-dialog>): how to give, opened from
 * the menu's "Support Daily Grace" and the footer's link. No amount is ever
 * asked for.
 */
import { test, expect } from "@playwright/test";

const dialog = (page) => page.locator("support-dialog dialog");

test.beforeEach(async ({ page }) => {
    await page.route(/dailygrace\.faith\/media\//, (route) => route.fulfill({ status: 404 }));
    await page.addInitScript(() => {
        // An avatar, and today's trivia already shown, so no popup is in the way.
        localStorage.setItem("dailygrace:avatar", "AV-01");
        const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Manila" }).format(new Date());
        localStorage.setItem("dailygrace.trivia", JSON.stringify({ day, count: 99, last: Date.now() }));
    });
    await page.goto("/");
});

test("the menu's Support Daily Grace opens it", async ({ page }) => {
    await page.locator("study-guide-menu").evaluate((menu) => menu.open());
    await page.locator("study-guide-menu").locator('[data-show="support"]').click();
    await expect(dialog(page)).toBeVisible();
    await expect(dialog(page).locator("#support-title")).toHaveText("Help keep Daily Grace free");
});

test("the footer's link opens it, with both ways to give", async ({ page }) => {
    const link = page.locator("site-footer .footer-support");
    await link.scrollIntoViewIfNeeded();
    await link.click();
    await expect(dialog(page)).toBeVisible();
    await expect(dialog(page).getByRole("link", { name: "Give with PayPal" })).toHaveAttribute(
        "href",
        "https://www.paypal.com/paypalme/edwinvillapando",
    );
    await expect(dialog(page).getByRole("img", { name: "GCash QR code for giving to Daily Grace" })).toHaveAttribute(
        "src",
        /assets\/images\/ecv-gcash-qr\.png$/,
    );
    await expect(dialog(page)).toContainText("There is no set amount");
    await expect(dialog(page).locator(".give-note")).toContainText("please write Daily Grace in the message or note");
    await expect(dialog(page).locator(".give-note")).toContainText("add the name or alias you would like shown there");
    await expect(dialog(page).locator("cite")).toHaveText("2 Corinthians 9:7 (KJV)");

    await dialog(page).getByRole("button", { name: "Close" }).click();
    await expect(dialog(page)).toBeHidden();
});

test("asks for no amount", async ({ page }) => {
    await page.locator("support-dialog").evaluate((el) => el.open());
    const text = await dialog(page).textContent();
    expect(text).not.toMatch(/₱\s?\d|\$\s?\d|PHP\s?\d/);
});

test("shows the GCash QR code, loaded and whole, with no number to copy", async ({ page }) => {
    await page.locator("support-dialog").evaluate((el) => el.open());
    const qr = dialog(page).locator("img.qr");
    await qr.scrollIntoViewIfNeeded();
    await expect.poll(() => qr.evaluate((img) => img.complete && img.naturalWidth)).toBe(1524);
    const box = await qr.boundingBox();
    expect(box.width).toBeGreaterThan(150);
    expect(Math.abs(box.width - box.height)).toBeLessThanOrEqual(1);
    await expect(dialog(page).locator("button.copy")).toHaveCount(0);
    await expect(dialog(page)).not.toContainText("0998");
});

test("its share button copies the standalone page's link where there is no share sheet", async ({ page, context }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]).catch(() => {});
    await page.evaluate(() => {
        delete Navigator.prototype.share;
        window.__copied = null;
        navigator.clipboard.writeText = async (text) => {
            window.__copied = text;
        };
    });
    await page.locator("support-dialog").evaluate((el) => el.open());
    await dialog(page).getByRole("button", { name: "Share this page" }).click();
    await expect.poll(() => page.evaluate(() => window.__copied)).toBe("https://dailygrace.faith/apps/pages/support.html");
    await expect(dialog(page).locator(".share-note")).toHaveText("Link copied");
});

test.describe("the standalone page", () => {
    const card = (page) => page.locator("support-dialog[page] article");

    test.beforeEach(async ({ page }) => {
        await page.goto("/apps/pages/support.html");
    });

    test("shows the same card, in the page, with a share button and no close button", async ({ page }) => {
        await expect(card(page)).toBeVisible();
        await expect(card(page).getByRole("heading", { level: 1 })).toHaveText("Help keep Daily Grace free");
        await expect(card(page).getByRole("link", { name: "Give with PayPal" })).toHaveAttribute(
            "href",
            "https://www.paypal.com/paypalme/edwinvillapando",
        );
        await expect(card(page).getByRole("img", { name: "GCash QR code for giving to Daily Grace" })).toBeAttached();
        await expect(card(page).getByRole("button", { name: "Share this page" })).toBeVisible();
        await expect(card(page).getByRole("button", { name: "Close" })).toHaveCount(0);
        await expect(page.locator("support-dialog dialog")).toHaveCount(0);
        const text = await card(page).textContent();
        expect(text).not.toMatch(/₱\s?\d|\$\s?\d|PHP\s?\d/);
    });

    test("marks a visit from a shared link, so the home page asks nothing first", async ({ page }) => {
        expect(await page.evaluate(() => sessionStorage.getItem("dailygrace:shared-visit"))).toBe("1");
    });
});

test.describe("scrolling", () => {
    // Mobile WebKit has no mouse wheel; a wheel over an element follows the
    // same scroll chain as a finger on it.
    test.skip(({ browserName, isMobile }) => browserName === "webkit" && isMobile, "no mouse wheel in mobile WebKit");

    test("a scroll that starts on the standalone page's card moves the page", async ({ page }) => {
        await page.goto("/apps/pages/support.html");
        const card = page.locator("support-dialog[page] article");
        await expect(card).toBeVisible();
        const box = await card.boundingBox();
        await page.mouse.move(box.x + box.width / 2, box.y + 200);
        await page.mouse.wheel(0, 600);
        await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(100);
    });

    test("the popup scrolls inside itself and leaves the page still", async ({ page }) => {
        await page.locator("support-dialog").evaluate((el) => el.open());
        const box = await dialog(page).boundingBox();
        await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
        await page.mouse.wheel(0, 600);
        await expect.poll(() => dialog(page).evaluate((d) => d.scrollTop)).toBeGreaterThan(100);
        expect(await page.evaluate(() => scrollY)).toBe(0);
    });
});
