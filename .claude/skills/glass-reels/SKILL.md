---
name: glass-reels
description: Make a "glass" version of a Daily Grace Reels microdrama episode — captions on translucent LCD glass with words lit as spoken (Whisper timing), speaker tags, a camera lens overlay, an alert card that freezes the picture, and a KJV verse card — rendered as a new epN-glass.mp4 beside the original, never over it. Use when the user asks to apply the glass captions, lenses, alert or verse card ("these features", "the glass look", "do the same for ep4") to an episode of any drama in microdramas/.
---

# Glass versions of microdrama episodes

The features live in `tools/microdramas/render_episode.py` (its docstring lists every option)
and `tools/microdramas/time_words.py`. This skill turns an episode's existing edit list
`microdramas/<drama>/render/epN.json` into a glass copy and renders it.
The user's illustrated guide is `microdramas/glass-reels/Glass_Reels_Guide.pdf` (source and
builder in `microdramas/glass-reels/source`); when an option or rule changes, update its
`part1.txt` and rebuild with `python build_glass_guide.py`.

**Input:** an edit list. Every Daily Grace Reels episode has one. A finished MP4 with no edit
list cannot take these features (the captions, lenses and cards are drawn per shot); say so
and offer to build an edit list for it first.

## Never overwrite

- Write the copy as `render/epN-glass.json`. The renderer names everything after the edit
  list, so this gives `epN-glass.mp4`, `.srt`, `.words.json` and leaves `epN.*` alone.
- If `epN-glass.json` already exists, edit it rather than starting again from `epN.json`
  (the user may have tuned it), unless they ask for a fresh copy.
- Never touch `epN.json`, `epN.mp4` or `optimized/epN.mp4`.

## Steps

1. **Read the episode.** List each shot's id, type, images, vo file and cap. Character voices
   are the vo files with a name suffix (`ep3-s12-dreamer.wav`, `ep1-s07-gideon.wav`); the rest
   are the narrator. Make a contact sheet of the pictures (`magick ... -resize 220x +append`)
   and look at it before choosing a lens or a verse-card height.

2. **Captions on glass.** In the copy set `"caption_style": "glass"`, a `"world"` tint
   (`outside` smoke grey for open country and Bible-era stories, `house` cool for modern
   interiors and machines, `tent` warm for worship and rest) and a `"speakers"` colour per
   voiced character (gold `[236, 199, 110]` for the lead; then blue, coral, green).
   - Give shots with a character voice `"speaker": "GIDEON"` (upper case) and remove that
     name from the caption's attribution: `"…" · Gideon · Judges 6:15` becomes `"…" · Judges 6:15`.
     Consecutive shots by one speaker keep one panel up: that is intended.
   - **Never tag the LORD as a speaker** (Daily Grace never voices or pictures Him). Leave
     "The LORD" in the reference line, as the classic caption had it.
   - Glass splits a caption at its first ` · `: what follows prints as the small amber
     reference line. If the second part is a sentence, not a reference (`Too many. Not too
     few. · To vaunt is to boast.`), join the two into one line. Don't change any quoted
     Scripture wording; a gloss such as `· Victuals are food.` after a reference may stay.

3. **One lens, where it fits.** Lenses are machines, so match them to the story's world:
   - Modern stories (Escaping Valthoria and the like): any of `cctv`, `bodycam`, `drone`,
     `livestream`, `phone`, where the scene is plausibly seen through that device.
   - Bible-era stories: only `drone`, on a high, wide shot (a column, a camp, a valley).
     Tell the user the others were left out because they would be anachronistic.
   - Drone example: `"lens": {"type": "drone", "alt": [62, 48], "heading": 212, "turn": -1.5, "battery": 71}`.

4. **One alert card, at the turn.** On the shot where the episode turns:
   `"alert": {"at": "vo+0", "title": "THE MUSTER", "text": "22,000 went home. 10,000 remain.", "hold": 0.7}`.
   Title in capitals, at most 20 characters; text one short line. It must state what the
   passage says (numbers that follow from it are fine). It must not invent Scripture or
   repeat the shot's caption word for word.

5. **One verse card, before the closing card.** Insert
   `{"id": "<last>v", "type": "verse", "verse": "Judg 7:2", "verse_y": 0.62}` just before the
   final `"type": "card"` shot (or at the end if there is none).
   - Choose the key verse of this episode's own passage, and not one already used for a
     verse card in another episode of the same drama (check the other `ep*-glass.json`).
   - The reference uses the app's book codes (`select book_id, book_name from books` in
     `assets/db/dailygrace.db`): `Exod`, `Judg`, `1Sam`, `Ps`, … The text comes from the
     database, never typed. An unknown reference stops the render.
   - The card freezes the previous shot's last frame. `verse_y` 0.62 keeps a face's eyes
     clear; 0.40 (the default) for a landscape. Do not go below 0.62 (app buttons).
   - It adds about words/3 + 2.5 seconds (8–22 s). Say how long the episode becomes; Escaping
     Valthoria episodes must stay within 3:00.

6. **Time the words.** From the repo root:
   `PYTHONIOENCODING=utf-8 python -u tools/microdramas/time_words.py microdramas/<drama>/render/epN-glass.json`
   (about 20 s a shot on CPU). Read the "<- check" shots: numbers heard as digits ("20 in
   2000") are harmless; a caption that is a summary in a different order from the speech will
   light early — mention it.

7. **Render in the background** (about 9–10 minutes for 2 minutes of video), then write the
   optimized copy, as every render does:
   ```
   PYTHONIOENCODING=utf-8 python -u tools/microdramas/render_episode.py microdramas/<drama>/render/epN-glass.json
   ffmpeg -v error -y -i epN-glass.mp4 -c:v libx264 -crf 25 -preset slow -c:a copy -movflags +faststart optimized/epN-glass.mp4
   ```
   Use `python -u` without a `grep` pipe so progress can be read while it runs. Run one
   render at a time; two at once share the CPU and both slow down.
   To check one shot first, `--shots 19v` writes `epN-glass-preview.mp4`; delete it after.

8. **Check and report.** Use the `.srt` to find shot times. Grab frames of a narrator caption,
   a speaker-tagged caption, the lens, the alert and the verse card into one contact sheet,
   look at it, and show it. Report the new files, what was changed in which shot, the old and
   new lengths, and confirm the originals are untouched.

## Don't

- Don't edit `render_episode.py` to suit one episode; options in the edit list cover it.
- Don't commit anything under `microdramas/` (git-ignored); commit tool changes only when asked.
- Don't number the commandments, tie events to dates or holidays, or put words in the LORD's mouth
  beyond the KJV text.
