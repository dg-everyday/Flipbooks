/**
 * <site-footer>: the Facebook, YouTube and TikTok icons under "Our mission" link to
 * Daily Grace's pages and open in a new tab.
 */
import { test, expect } from "@playwright/test";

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

test("the footer links to Facebook, YouTube and TikTok, in a new tab", async ({ page }) => {
    const social = page.locator("site-footer").getByRole("navigation", { name: "Daily Grace on social media" });
    await social.scrollIntoViewIfNeeded();
    await expect(social).toBeVisible();

    const facebook = social.getByRole("link", { name: "Daily Grace on Facebook" });
    const youtube = social.getByRole("link", { name: "Daily Grace on YouTube" });
    const tiktok = social.getByRole("link", { name: "Daily Grace on TikTok" });
    await expect(facebook).toHaveAttribute("href", "https://www.facebook.com/dailygrace.everyday/");
    await expect(youtube).toHaveAttribute("href", "https://www.youtube.com/@dailygrace.everyday");
    await expect(tiktok).toHaveAttribute("href", "https://www.tiktok.com/@faithgrace0811");
    for (const link of [facebook, youtube, tiktok]) {
        await expect(link).toHaveAttribute("target", "_blank");
        await expect(link).toHaveAttribute("rel", "noopener");
    }
});

test("the icons sit under the mission link", async ({ page }) => {
    const footer = page.locator("site-footer");
    const mission = footer.locator(".footer-mission");
    const social = footer.locator(".footer-social");
    await social.scrollIntoViewIfNeeded();
    const m = await mission.boundingBox();
    const s = await social.boundingBox();
    expect(s.y).toBeGreaterThanOrEqual(m.y + m.height - 1);
});
