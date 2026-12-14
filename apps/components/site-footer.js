/**
 * <site-footer> — the home page's footer, as a web component.
 *
 * The DG emblem beside the closing words (it moved here from the top of the
 * page, where the reader's avatar now shows), the way to Support Daily
 * Grace, then "Thank you to our supporters" (shown only while
 * assets/thanks.json has a gift from the past month, read by
 * assets/scripts/thanks.js), and the QR code on a
 * white tile that keeps it scannable over the photo; a tap on the code opens
 * the sponsorship splash. Under them, the brand and tagline, and a link to
 * Our mission with small black Facebook, YouTube and TikTok icons under it (they open
 * in a new tab). It sits on the hero photo, faded into the paper on the left so
 * the words stay legible.
 *
 * Usage
 *   <site-footer splash="splash"></site-footer>
 *   <sponsor-splash id="splash"></sponsor-splash>
 *   <script type="module" src="./apps/components/site-footer.js"></script>
 *
 * Attributes
 *   splash   id of the <sponsor-splash> the QR code opens.
 *   support  id of the <support-dialog> that "Support Daily Grace" opens;
 *            without one, that link is not shown.
 *
 * Fonts: Roboto (text) is registered on the document by
 * assets/scripts/fonts.js, because browsers do not reliably load @font-face
 * rules declared inside a shadow root.
 *
 * Colours: the page's --navy and --ink (assets/styles/styles.css), which
 * inherit into the shadow root.
 */

import { registerFonts } from "../../assets/scripts/fonts.js";
import { loadRecentDonors } from "../../assets/scripts/thanks.js?v=20261214-1";

const asset = (path) => new URL(path, import.meta.url).href;

const HOME_URL = asset("../../");
const PHOTO_URL = asset("../../assets/images/hero-1440.webp");
const QR_URL = asset("../../assets/images/qr.png");
const EMBLEM_URL = asset("../../assets/images/dg-icon-gold-256.webp");
const MISSION_URL = asset("../pages/mission-statement.html");
const THANKS_URL = asset("../pages/thank-you.html");
const FACEBOOK_URL = "https://www.facebook.com/dailygrace.everyday/";
const YOUTUBE_URL = "https://www.youtube.com/@dailygrace.everyday";
const TIKTOK_URL = "https://www.tiktok.com/@faithgrace0811";

const STYLES = /* css */ `
  :host { display: block; }
  :host([hidden]) { display: none; }
  * { box-sizing: border-box; }

  .site-footer {
    color: var(--navy);
    background: linear-gradient(90deg, rgba(243,231,210,.98) 0%, rgba(243,231,210,.94) 38%, rgba(243,231,210,.45) 65%, rgba(243,231,210,.08) 100%), url('${PHOTO_URL}') center / cover no-repeat;
    border-top: 1px solid rgba(0,27,52,.1);
    font-family: 'Roboto', Arial, sans-serif;
  }
  .footer-main {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    padding: 28px 28px 24px;
  }
  .footer-message { flex: 1 1 auto; min-width: 0; max-width: 420px; }
  /* White tile keeps the code scannable over the footer photo. */
  .footer-qr {
    display: grid;
    flex: 0 0 auto;
    justify-items: center;
    gap: 6px;
    margin: 0;
    padding: 8px 8px 6px;
    border-radius: 10px;
    background: #fff;
    box-shadow: 0 4px 14px rgba(0,27,52,.18);
  }
  .footer-qr-button {
    display: block;
    padding: 0;
    border: 0;
    border-radius: 4px;
    background: none;
    cursor: zoom-in;
    transition: transform .2s ease;
  }
  .footer-qr-button:hover { transform: scale(1.05); }
  .footer-qr-button:focus-visible { outline: 2px solid var(--navy); outline-offset: 3px; }
  .footer-qr img { display: block; width: 88px; height: 88px; }
  .footer-qr figcaption {
    color: var(--navy);
    font-size: .6875rem;
    font-weight: 600;
    letter-spacing: .04em;
    line-height: 1;
  }
  .footer-message h2 {
    display: flex;
    align-items: center;
    gap: .4em;
    margin: 0;
    font: 700 clamp(1.4rem, 1.15rem + 1vw, 1.75rem)/1.25 Georgia, 'Times New Roman', serif;
    /* Each line stays whole; the <br> is the only break. */
    white-space: nowrap;
  }
  /* The DG emblem, as tall as the two lines beside it. */
  .footer-emblem { flex: none; width: 2.5em; height: 2.5em; object-fit: contain; }
  /* "Our Faith Tomorrow." is about 11em wide in Georgia and in Android's Noto
     Serif, and the emblem and its gap take 2.9em more, so on a phone, beside
     the QR tile, the heading shrinks to fit its column instead of wrapping. */
  @supports (container-type: inline-size) {
    .footer-message { container-type: inline-size; }
    .footer-message h2 { font-size: min(clamp(1.4rem, 1.15rem + 1vw, 1.75rem), 100cqi / 14.4); }
  }
  .footer-message p {
    margin: 12px 0 16px;
    font-size: .9375rem;
    line-height: 1.6;
  }
  .footer-link {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 44px;
    color: var(--navy);
    font-size: .875rem;
    font-weight: 600;
    text-decoration: underline;
    text-underline-offset: 4px;
    text-decoration-color: rgba(0,27,52,.35);
  }
  .footer-link:hover { text-decoration-color: currentColor; }
  /* The words and the arrow in one piece, so one unbroken underline runs
     under both (as two flex items, each had its own, with a gap between). */
  .footer-link-text { white-space: nowrap; }
  /* "Support Daily Grace" is a button that reads as the link above it. */
  button.footer-link {
    /* On a line of its own, under the closing words, at any width. */
    display: flex;
    width: fit-content;
    padding: 0;
    border: 0;
    background: none;
    font-family: inherit;
    cursor: pointer;
  }
  button.footer-link[hidden] { display: none; }
  /* "Thank you to our supporters", on its own line under Support. */
  a.footer-thanks { display: flex; width: fit-content; }
  /* Support and Thank you read as one pair: still easy to tap (32px), with
     less space between them than two full 44px rows. */
  button.footer-support, a.footer-thanks { min-height: 32px; }
  a.footer-thanks[hidden] { display: none; }
  button.footer-link:focus-visible {
    outline: 2px solid var(--navy);
    outline-offset: 4px;
    border-radius: 2px;
  }
  .site-footer a:focus-visible {
    outline: 2px solid var(--navy);
    outline-offset: 4px;
    border-radius: 2px;
  }
  .footer-bottom {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 4px 16px;
    padding: 10px 28px 28px;
    border-top: 1px solid rgba(0,27,52,.1);
    background: rgba(243,231,210,.94);
    font-size: .75rem;
    line-height: 1.5;
  }
  .footer-brand {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-height: 44px;
    color: var(--navy);
    font-size: .875rem;
    font-weight: 600;
    text-decoration: none;
  }
  .footer-brand span { color: #805b18; }
  /* Brand name with the tagline tucked under it. */
  .footer-sign { display: flex; flex-direction: column; align-items: flex-start; }
  .footer-sign .footer-brand { min-height: 0; }
  .footer-tagline { color: var(--ink); }
  /* Our mission: a link to the Mission Statement page, where the social links were. */
  .footer-mission {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    justify-content: center;
    min-height: 44px;
    color: var(--navy);
    text-align: right;
    text-decoration: none;
  }
  .footer-mission-label {
    font-size: .68rem;
    font-weight: 700;
    letter-spacing: .12em;
    text-transform: uppercase;
    color: #805b18;
  }
  .footer-mission-text {
    font-size: .8rem;
    font-weight: 600;
    text-decoration: underline;
    text-decoration-color: rgb(0 27 52 / 25%);
    text-underline-offset: 3px;
  }
  .footer-mission:hover .footer-mission-text { text-decoration-color: currentColor; }
  /* Our mission, with the small black social icons under it. */
  .footer-end { display: flex; flex-direction: column; align-items: flex-end; }
  .footer-social { display: flex; gap: 4px; margin-right: -8px; }
  .footer-social a {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    color: #000;
    border-radius: 6px;
    opacity: .85;
    transition: opacity .2s ease;
  }
  .footer-social a:hover { opacity: 1; }
  .footer-social svg { width: 18px; height: 18px; fill: currentColor; }
  @media (max-width: 650px) {
    .site-footer { background-image: linear-gradient(90deg, rgba(243,231,210,.97), rgba(243,231,210,.78)), url('${PHOTO_URL}'); }
    .footer-main { padding: 24px 20px 18px; gap: 12px; }
    .footer-qr img { width: 76px; height: 76px; }
    .footer-bottom { flex-direction: column; justify-content: center; padding: 8px 20px 24px; text-align: center; }
    .footer-sign { align-items: center; }
    .footer-mission { align-items: center; text-align: center; }
    .footer-end { align-items: center; }
    .footer-social { margin-right: 0; }
  }
  @media (prefers-reduced-motion: reduce) {
    .footer-qr-button, .footer-social a { transition: none; }
  }
`;

const TEMPLATE = /* html */ `
<footer class="site-footer">
    <div class="footer-main">
        <div class="footer-message">
            <h2>
                <img class="footer-emblem" src="${EMBLEM_URL}" alt="" width="256" height="256" loading="lazy" />
                <span>Grace for today.<br />Our Faith Tomorrow.</span>
            </h2>
            <p>
                A quiet moment in God's Word.<br />Fresh strength
                for every day.
            </p>
            <button class="footer-link footer-support" type="button" aria-haspopup="dialog" hidden
                ><span class="footer-link-text">Support Daily Grace&nbsp;<span aria-hidden="true">→</span></span></button
            >
            <a class="footer-link footer-thanks" href="${THANKS_URL}" hidden
                ><span class="footer-link-text">Thank you to our supporters&nbsp;<span aria-hidden="true">→</span></span></a
            >
        </div>
        <figure class="footer-qr">
            <button
                class="footer-qr-button"
                type="button"
                aria-haspopup="dialog"
                aria-label="Sponsorships and donations"
                title="Sponsorships and donations"
            >
                <img
                    src="${QR_URL}"
                    alt="QR code to email Daily Grace"
                    width="88"
                    height="88"
                    loading="lazy"
                />
            </button>
            <figcaption>Scan to contact</figcaption>
        </figure>
    </div>
    <div class="footer-bottom">
        <div class="footer-sign">
            <a class="footer-brand" href="${HOME_URL}"
                >Daily Grace <span>Faith</span></a
            >
            <span class="footer-tagline"
                >A year of grace · One day at a time</span
            >
        </div>
        <div class="footer-end">
            <a class="footer-mission" href="${MISSION_URL}">
                <span class="footer-mission-label">Our mission</span>
                <span class="footer-mission-text"
                    >God's Word within reach of everyone, every day
                    <span aria-hidden="true">→</span></span
                >
            </a>
            <nav class="footer-social" aria-label="Daily Grace on social media">
                <a href="${FACEBOOK_URL}" target="_blank" rel="noopener" aria-label="Daily Grace on Facebook" title="Facebook">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M24 12.07C24 5.41 18.63 0 12 0S0 5.41 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.05V9.41c0-3.02 1.79-4.69 4.53-4.69 1.31 0 2.68.24 2.68.24v2.97h-1.51c-1.49 0-1.96.93-1.96 1.89v2.25h3.33l-.53 3.49h-2.8V24C19.61 23.1 24 18.1 24 12.07z"/></svg>
                </a>
                <a href="${YOUTUBE_URL}" target="_blank" rel="noopener" aria-label="Daily Grace on YouTube" title="YouTube">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.5 6.2a3.02 3.02 0 0 0-2.12-2.14C19.5 3.55 12 3.55 12 3.55s-7.5 0-9.38.51A3.02 3.02 0 0 0 .5 6.2C0 8.08 0 12 0 12s0 3.92.5 5.8a3.02 3.02 0 0 0 2.12 2.14c1.88.51 9.38.51 9.38.51s7.5 0 9.38-.51a3.02 3.02 0 0 0 2.12-2.14C24 15.92 24 12 24 12s0-3.92-.5-5.8zM9.55 15.57V8.43L15.82 12l-6.27 3.57z"/></svg>
                </a>
                <a href="${TIKTOK_URL}" target="_blank" rel="noopener" aria-label="Daily Grace on TikTok" title="TikTok">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.53.02C13.84 0 15.14.01 16.44 0c.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z"/></svg>
                </a>
            </nav>
        </div>
    </div>
</footer>`;

export class SiteFooter extends HTMLElement {
    #thanksChecked = false;

    constructor() {
        super();
        const root = this.attachShadow({ mode: "open" });
        root.innerHTML = `<style>${STYLES}</style>${TEMPLATE}`;
        root.querySelector(".footer-qr-button").addEventListener(
            "click",
            () => {
                document
                    .getElementById(this.getAttribute("splash") ?? "")
                    ?.open?.();
            },
        );
    }

    connectedCallback() {
        registerFonts();
        const support = this.shadowRoot.querySelector(".footer-support");
        support.hidden = !this.getAttribute("support");
        if (!support.dataset.wired) {
            support.dataset.wired = "true";
            support.addEventListener("click", () => {
                document
                    .getElementById(this.getAttribute("support") ?? "")
                    ?.open?.();
            });
        }
        this.#showThanks();
    }

    /** The thank-you link, once there is someone from the past month to thank. */
    async #showThanks() {
        if (this.#thanksChecked) {
            return;
        }
        this.#thanksChecked = true;
        const names = await loadRecentDonors();
        this.shadowRoot.querySelector(".footer-thanks").hidden = names.length === 0;
    }
}

if (!customElements.get("site-footer")) {
    customElements.define("site-footer", SiteFooter);
}
