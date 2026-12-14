/**
 * <support-dialog> — "Help keep Daily Grace free": how to give, if a reader
 * wishes to, and other ways to help.
 *
 * Daily Grace asks no one for anything to use it; this only says how a gift
 * can be given, with no amount set: PayPal (a link to the PayPal.Me page) and
 * GCash (its QR code, assets/images/ecv-gcash-qr.png), then sharing and prayer as ways to
 * help without money, and 2 Corinthians 9:7. Opened from the menu's "Support
 * Daily Grace" and the footer's link (their `support` attribute names it).
 *
 * The share button at the header's top left shares the standalone page,
 * apps/pages/support.html, through the share sheet, or copies its link where
 * there is none. That page shows the same card with the `page` attribute: laid
 * in the page, not over it, with no close button.
 *
 * Usage
 *   <support-dialog id="support"></support-dialog>
 *   <support-dialog page></support-dialog>        (the standalone page)
 *   <script type="module" src="./apps/components/support-dialog.js"></script>
 *
 * Attributes   page    the card on its own page, not a dialog
 * Methods      open(), close()   (the dialog only)
 *
 * Fonts: Germania One and Strait are registered on the document by
 * assets/scripts/fonts.js.
 */

import { registerFonts } from "../../assets/scripts/fonts.js";

const asset = (path) => new URL(path, import.meta.url).href;
// The Daily Grace banner logo (navy, with the lighthouse), on the cream header.
const LOGO_URL = asset("../../assets/images/daily-grace-banner-02.webp");
// The GCash QR code to scan (an InstaPay QR, so other Philippine banks and
// e-wallets can scan it too).
const GCASH_QR_URL = asset("../../assets/images/ecv-gcash-qr.png");

// Where a gift goes.
const PAYPAL_URL = "https://www.paypal.com/paypalme/edwinvillapando";
const PAYPAL_NAME = "@edwinvillapando";

// The standalone page the share button sends, on the live site (also from a
// local copy, so the link always works for whoever receives it).
const SHARE_URL = "https://dailygrace.faith/apps/pages/support.html";
const SHARE_TITLE = "Support Daily Grace";
const SHARE_TEXT =
    "Daily Grace is free for everyone, with no ads. If it has been a blessing to you, here is how you can help it continue.";

// The same share icon as the poster's, the stories' and the Reels' share buttons.
const SHARE_ICON = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.6" y1="13.5" x2="15.4" y2="17.5"/><line x1="15.4" y1="6.5" x2="8.6" y2="10.5"/></svg>`;

const STYLES = /* css */ `
  :host { display: contents; }
  * { box-sizing: border-box; }
  .card {
    position: relative;
    width: min(560px, calc(100% - 24px));
    max-height: calc(100% - 32px);
    padding: 0;
    border: 0;
    border-radius: 18px;
    color: #10253b;
    background: #fffaf1;
    box-shadow: 0 24px 60px rgb(0 0 0 / 35%);
    font: 400 1.0625rem/1.5 'Strait', 'Roboto', Arial, sans-serif;
  }
  /* The popup scrolls inside itself, and a scroll that reaches its end stops
     there instead of moving the page underneath. */
  dialog.card {
    overflow: auto;
    overscroll-behavior: contain;
  }
  dialog::backdrop { background: rgb(0 27 52 / 70%); }
  /* The slim gold scrollbar of Help and About (study-guide-menu.js): a thin
     pill on a clear track, held off the rounded corners. */
  dialog::-webkit-scrollbar { width: 10px; }
  dialog::-webkit-scrollbar-track { margin-block: 20px; background: transparent; }
  dialog::-webkit-scrollbar-thumb {
    border: 3px solid transparent;
    border-radius: 999px;
    background: rgb(198 146 46 / 40%) padding-box;
  }
  dialog::-webkit-scrollbar-thumb:hover { background-color: rgb(198 146 46 / 75%); }
  /* Firefox has no ::-webkit-scrollbar; Chrome would drop the rules above if it
     saw these, so only browsers without them get the standard properties. */
  @supports not selector(::-webkit-scrollbar) {
    dialog {
      scrollbar-width: thin;
      scrollbar-color: rgb(198 146 46 / 50%) transparent;
    }
  }
  dialog[open] { animation: support-in .28s cubic-bezier(.2, .9, .25, 1); }
  @keyframes support-in { from { opacity: 0; transform: translateY(18px) scale(.98); } }

  /* The card on its own page (support.html): in the page's flow, not over it. */
  :host([page]) { display: block; }
  :host([page]) .card {
    width: min(560px, 100%);
    max-height: none;
    margin: 0 auto;
    /* Clips the gold header to the rounded corners without making the card a
       scroll box of its own: a swipe on it (most of a phone's screen) scrolls
       the page. "hidden" would make it one, and the popup's
       overscroll-behavior: contain then held every swipe there, so in
       Messenger's browser the page would not scroll at all (2026-12-14).
       Browsers without "clip" keep "hidden", now with no contain to trap it. */
    overflow: hidden;
    overflow: clip;
    box-shadow: 0 10px 30px rgb(16 37 59 / 14%);
    animation: support-in .28s cubic-bezier(.2, .9, .25, 1);
  }

  /* Over the header's corners, which then runs the full width: share at the
     top left, close at the top right. */
  .corner {
    position: absolute; top: 10px; z-index: 1;
    display: grid; place-items: center;
    width: 44px; height: 44px; padding: 0;
    border: 0; border-radius: 50%;
    background: rgb(255 255 255 / 35%);
    color: #001b34;
    cursor: pointer;
  }
  .corner:hover { background: rgb(255 255 255 / 55%); }
  .corner:focus-visible { outline: 2px solid #001b34; outline-offset: 2px; }
  .corner svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
  .close { right: 10px; }
  /* The red round share button of the poster, the stories and the Reels
     (--action from the page, where it sets one). */
  .share {
    left: 10px;
    background: var(--action, #c62828);
    color: var(--action-ink, #fff);
    box-shadow: var(--action-shadow, 0 5px 14px rgb(0 0 0 / 35%));
  }
  .share svg { width: 18px; height: 18px; stroke-width: 2.4; transition: transform .2s ease; }
  .share:hover, .share:focus-visible { background: var(--action-hover, #a91f1f); }
  .share:hover svg, .share:focus-visible svg { transform: scale(1.08); }
  .share:focus-visible { outline: 2px solid #fff; outline-offset: -4px; }
  @media (prefers-reduced-motion: reduce) {
    .share svg { transition: none; }
  }
  /* "Link copied", under the share button, where there is no share sheet. */
  .share-note {
    position: absolute; top: 60px; left: 10px; z-index: 1;
    padding: 5px 10px;
    border-radius: 999px;
    background: #001b34;
    color: #fff;
    font-size: .85rem; font-weight: 700;
    pointer-events: none;
  }
  .share-note:empty { display: none; }

  header {
    display: grid; justify-items: center; gap: 6px;
    padding: 26px 24px 18px;
    text-align: center;
    /* Burnished gold, as on the home page's gold bands: deep at the edges,
       pale where the light catches it. The navy logo reads on it. */
    background: linear-gradient(90deg, #e1aa37 0%, #dda742 20%, #fed86e 35%,
      #fdecae 50%, #f9d06e 65%, #f3c364 80%, #c5861d 100%);
    border-bottom: 2px solid #b07a1c;
    color: #001b34;
  }
  header img { width: min(230px, 70%); height: auto; }
  .eyebrow {
    margin: 0;
    color: #4a3006;
    font-size: .8rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase;
  }
  h1, h2 {
    margin: 0;
    color: #001b34;
    font: 400 clamp(1.8rem, 1.5rem + 1.6vw, 2.3rem)/1.1 'Germania One', Georgia, serif;
    text-wrap: balance;
  }
  .body { display: grid; gap: 14px; padding: 20px 24px 26px; }
  p { margin: 0; }
  .lead { font-size: 1.15rem; }
  h3 {
    margin: 8px 0 0;
    color: #001b34;
    font: 400 1.35rem/1.15 'Germania One', Georgia, serif;
  }
  .ways { display: grid; gap: 12px; }
  .way {
    display: grid; gap: 8px;
    padding: 14px 16px;
    border: 1px solid rgb(198 146 46 / 40%);
    border-radius: 12px;
    background: #fff;
  }
  .way-name { font-weight: 700; color: #001b34; }
  .way-detail { font-size: 1.15rem; font-weight: 700; letter-spacing: .02em; }
  .way-note { color: #5b6878; font-size: .95rem; }
  /* Under the ways to give: write "Daily Grace" in the gift's message. */
  .give-note {
    padding: 12px 16px;
    border: 1px dashed rgb(198 146 46 / 70%);
    border-radius: 12px;
    background: #fdf3dc;
    font-size: 1rem;
  }
  .give-note strong { color: #001b34; }
  .give-note q { font-weight: 700; color: #001b34; quotes: "“" "”"; }
  /* The QR code keeps its white quiet zone, so any scanner reads it. */
  .qr {
    justify-self: center;
    width: min(380px, 100%);
    height: auto;
    border: 1px solid rgb(198 146 46 / 30%);
    border-radius: 10px;
    background: #fff;
  }
  .button {
    justify-self: start;
    display: inline-flex; align-items: center; gap: 8px;
    padding: 10px 18px;
    border: 0; border-radius: 999px;
    background: #e1b65d;
    color: #001b34;
    font: 700 1rem/1 'Strait', 'Roboto', Arial, sans-serif;
    text-decoration: none;
    cursor: pointer;
  }
  .button:hover { background: #f0c66c; }
  .button:focus-visible { outline: 2px solid #001b34; outline-offset: 2px; }
  .other { display: grid; gap: 8px; margin: 0; padding-left: 1.2em; }
  blockquote {
    margin: 6px 0 0;
    padding: 14px 16px;
    border-left: 4px solid #c6922e;
    border-radius: 8px;
    background: #f3ead7;
  }
  cite { display: block; margin-top: 6px; font-style: normal; font-weight: 700; color: #7a5a1c; }
  .thanks { font-weight: 700; color: #001b34; }
  @media (prefers-reduced-motion: reduce) {
    dialog[open], :host([page]) .card { animation: none; }
  }
`;

// The card: a <dialog> over the home page, or an <article> on its own page,
// whose title is then the page's main heading.
const template = (page) => /* html */ `
<${page ? "article" : "dialog"} class="card" aria-labelledby="support-title">
  <button class="corner share" type="button" aria-label="Share this page" title="Share">${SHARE_ICON}</button>
  <span class="share-note" role="status" aria-live="polite"></span>
  ${
      page
          ? ""
          : `<button class="corner close" type="button" aria-label="Close" title="Close" autofocus>
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18" /></svg>
  </button>`
  }
  <header>
    <img src="${LOGO_URL}" alt="Daily Grace" width="1200" height="400" ${page ? "" : 'loading="lazy"'} />
    <p class="eyebrow">Support Daily Grace</p>
    ${page ? '<h1 id="support-title">Help keep Daily Grace free</h1>' : '<h2 id="support-title">Help keep Daily Grace free</h2>'}
  </header>
  <div class="body">
    <p class="lead">Daily Grace is free for everyone, with no ads and nothing to sign up for, and it will stay that way.</p>
    <p>Each day brings a new verse, reflection, poster, comic, narration and prayer, alongside the study guides, the stories and Daily Grace Kids. All of it is made by one person, with care, so that anyone with a phone can spend a few quiet minutes with God's Word.</p>
    <p>If Daily Grace has been a blessing to you, you are warmly welcome to help it continue and reach more people. There is no set amount. Any gift, large or small, once or now and then, helps make and share each new day.</p>

    <h3>Ways to give</h3>
    <div class="ways">
      <div class="way">
        <span class="way-name">PayPal</span>
        <span class="way-detail">${PAYPAL_NAME}</span>
        <a class="button" href="${PAYPAL_URL}" target="_blank" rel="noopener">Give with PayPal</a>
      </div>
      <div class="way">
        <span class="way-name">GCash</span>
        <img class="qr" src="${GCASH_QR_URL}" alt="GCash QR code for giving to Daily Grace" width="1524" height="1524" loading="lazy" decoding="async" />
        <span class="way-note">Scan it with the GCash app to donate.</span>
      </div>
    </div>
    <p class="give-note">
      <strong>A small request:</strong> when you send your gift, please write
      <q>Daily Grace</q> in the message or note. That way I know it is for
      Daily Grace and can thank you personally. If you would like to be
      thanked on our Thank You page, add the name or alias you would like
      shown there.
    </p>

    <h3>Other ways to help</h3>
    <ul class="other">
      <li>Share a day you loved with a friend: in the Daily Grace Archives, Share link sends it with its picture.</li>
      <li>Tell someone about Daily Grace, or let them scan the QR code at the bottom of the home page.</li>
      <li>Keep Daily Grace in your prayers.</li>
    </ul>

    <blockquote>
      “Every man according as he purposeth in his heart, so let him give; not grudgingly, or of necessity: for God loveth a cheerful giver.”
      <cite>2 Corinthians 9:7 (KJV)</cite>
    </blockquote>
    <p class="thanks">Thank you. Whether you give, share or simply read, you are part of Daily Grace.</p>
  </div>
</${page ? "article" : "dialog"}>`;

export class SupportDialog extends HTMLElement {
    #dialog;
    #sharing = false;
    #noteTimer = 0;

    connectedCallback() {
        registerFonts();
        // Built when first placed, once its `page` attribute can be read.
        if (this.shadowRoot) {
            return;
        }
        const page = this.hasAttribute("page");
        const root = this.attachShadow({ mode: "open" });
        root.innerHTML = `<style>${STYLES}</style>${template(page)}`;
        root.querySelector(".share").addEventListener("click", () => this.#share());
        if (page) {
            return;
        }
        this.#dialog = root.querySelector("dialog");
        root.querySelector(".close").addEventListener("click", () => this.close());
        // A tap on the dimmed page around the card closes it too.
        this.#dialog.addEventListener("click", (event) => {
            if (event.target === this.#dialog) {
                this.close();
            }
        });
        this.#dialog.addEventListener("close", () => {
            document.documentElement.style.overflow = "";
        });
    }

    /** Shares the standalone page through the share sheet, or copies its link. */
    async #share() {
        if (this.#sharing) {
            return;
        }
        if (!navigator.share) {
            await this.#copyLink();
            return;
        }
        this.#sharing = true;
        try {
            // The link goes in `url` alone; in `text` as well, some apps paste it twice.
            await navigator.share({ title: SHARE_TITLE, text: SHARE_TEXT, url: SHARE_URL });
        } catch (error) {
            // The reader closed the share sheet without choosing anything.
            if (error.name !== "AbortError") {
                console.warn("The support page's link could not be shared:", error);
                await this.#copyLink();
            }
        } finally {
            this.#sharing = false;
        }
    }

    async #copyLink() {
        try {
            await navigator.clipboard.writeText(SHARE_URL);
            this.#sayNote("Link copied");
        } catch {
            this.#sayNote("Couldn't copy the link");
        }
    }

    #sayNote(text) {
        const note = this.shadowRoot.querySelector(".share-note");
        note.textContent = text;
        clearTimeout(this.#noteTimer);
        this.#noteTimer = setTimeout(() => {
            note.textContent = "";
        }, 2200);
    }

    open() {
        if (!this.#dialog || this.#dialog.open) {
            return;
        }
        this.#dialog.showModal();
        this.#dialog.scrollTop = 0;
        // The page underneath stays put while the card is open.
        document.documentElement.style.overflow = "hidden";
    }

    close() {
        if (this.#dialog?.open) {
            this.#dialog.close();
        }
    }
}

if (!customElements.get("support-dialog")) {
    customElements.define("support-dialog", SupportDialog);
}
