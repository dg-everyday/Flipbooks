/**
 * Whether this visit came from a shared Daily Grace Reels link: /r/<drama>.html (or ?ep=<episode>)
 * forwards to the home page as ?reel=<drama>[&ep=<episode>]#daily-grace-reels, and the Reels card
 * opens that drama, and that episode in the player (apps/components/daily-grace-reels.js).
 *
 * Someone following a friend's link came to watch, so the home page's welcome pop-ups stand aside
 * for that visit: the avatar picker (apps/components/avatar-picker.js) and the Bible trivia quiz
 * (apps/components/bible-trivia.js). The card keeps ?reel= in the address (it only drops ?ep= once
 * the episode is open), so this answers the same for the whole visit.
 */
export function arrivedFromReelLink() {
    return new URLSearchParams(location.search).has("reel");
}
