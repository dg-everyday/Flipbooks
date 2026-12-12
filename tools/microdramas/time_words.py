"""Word timings for glass captions, from each shot's voice recording (Whisper).

    python tools/microdramas/time_words.py microdramas/<drama>/render/ep1.json [--force] [--model medium.en]

Writes render/ep1.words.json beside the edit list; render_episode.py reads it, so the words of a glass
caption light up as they are actually spoken. The edit list itself is never changed.

For each shot with a caption and a voice ("vo"):
  English    the recording goes through faster-whisper (medium.en, word timestamps). The caption's
             words are paired with the words heard, in order; a caption word that was not heard as
             such ("900" spoken as "nine hundred") is placed between its neighbours.
  "lang"     the caption is a translation, so its words cannot be heard. They are spread over the
             stretches where the character is speaking (voice activity detection), skipping pauses.
A shot with its own "cap_words" is left alone. Shots already timed are skipped unless their caption
or recording changed (or --force). Each shot prints how many caption words were heard, and what
Whisper heard, so a misread line shows up; under half heard is marked "check".
"""
import difflib
import json
import os
import re
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_episode import curly, layout  # noqa: E402

SR = 16000


def norm(word):
    return re.sub(r"[^0-9a-z]", "", word.lower().replace("’", "'"))


def caption_words(cap):
    """The caption's words exactly as the renderer splits them (the reference line is not timed)."""
    return curly(cap.split(" · ", 1)[0]).split()


def signature(shot):
    with open(shot["_vo_path"], "rb") as f:
        return {"cap": shot["cap"], "lang": shot.get("lang"), "vo": os.path.basename(shot["_vo_path"]),
                "crc": zlib.crc32(f.read())}


def speech_spans(audio):
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    spans = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=250, speech_pad_ms=60))
    return [(s["start"] / SR, s["end"] / SR) for s in spans] or [(0.0, len(audio) / SR)]


def spread(words, spans):
    """Start times for words spread over speech spans by length, skipping the gaps between spans."""
    weights = [len(w) + 2 for w in words]
    total_w = sum(weights)
    talk = sum(b - a for a, b in spans)
    out, acc = [], 0.0
    for w in weights:
        target = talk * acc / total_w            # seconds of speech before this word starts
        for a, b in spans:
            if target <= b - a:
                out.append(a + target)
                break
            target -= b - a
        else:
            out.append(spans[-1][1])
        acc += w
    return out


def between(words, t0, t1):
    """Start times for words placed evenly by length from t0 up to (not reaching) t1."""
    weights = [len(w) + 2 for w in words]
    total, acc, out = sum(weights), 0, []
    for w in weights:
        out.append(t0 + (t1 - t0) * acc / total)
        acc += w
    return out


def align(words, heard, spans):
    """Pair caption words with heard (word, start, end) in order; place the rest between neighbours."""
    sm = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(h[0]) for h in heard], autojunk=False)
    times = [None] * len(words)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = heard[b + k][1]
    matched = sum(t is not None for t in times)
    if matched == 0:
        return spread(words, spans), 0
    start, end = spans[0][0], spans[-1][1]
    if heard:
        start, end = min(start, heard[0][1]), max(end, heard[-1][2])
    i = 0
    while i < len(words):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and times[j] is None:
            j += 1
        t0 = times[i - 1] if i > 0 else start
        t1 = times[j] if j < len(words) else end
        if i > 0:                                # start after the previous word, not on top of it
            prev = next(h for h in heard if h[1] == times[i - 1])
            t0 = min(prev[2], t1)
        times[i:j] = between(words[i:j], t0, t1)
        i = j
    for k in range(1, len(times)):               # never earlier than the word before
        times[k] = max(times[k], times[k - 1])
    return times, matched


def main():
    edit_path = os.path.abspath(sys.argv[1])
    force = "--force" in sys.argv
    model_name = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "medium.en"
    with open(edit_path, encoding="utf-8") as f:
        edit = json.load(f)
    root = os.path.dirname(os.path.dirname(edit_path))
    layout(edit, root)
    out_path = os.path.splitext(edit_path)[0] + ".words.json"
    old = {}
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as f:
            old = json.load(f)

    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio
    model = None
    result, done, kept = {}, 0, 0
    for shot in edit["shots"]:
        sid = str(shot["id"])
        if not shot.get("cap") or not shot.get("_vo_path") or shot.get("type") == "verse":
            continue
        if "cap_words" in shot:
            print(f"  shot {sid}: has its own cap_words, left alone")
            continue
        sig = signature(shot)
        if not force and sid in old and all(old[sid].get(k) == v for k, v in sig.items()):
            result[sid] = old[sid]
            kept += 1
            continue
        words = caption_words(shot["cap"])
        audio = decode_audio(shot["_vo_path"], sampling_rate=SR)
        spans = speech_spans(audio)
        if shot.get("lang"):
            times, note = spread(words, spans), f"translated ({shot['lang']}): spread over speech"
            heard_text = ""
        else:
            if model is None:
                print(f"loading faster-whisper {model_name} ...", flush=True)
                model = WhisperModel(model_name, device="cpu", compute_type="int8")
            segs, _ = model.transcribe(audio, language="en", word_timestamps=True, beam_size=5,
                                       condition_on_previous_text=False)
            heard = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or []) if norm(w.word)]
            heard_text = " ".join(h[0] for h in heard)
            times, matched = align(words, heard, spans)
            flag = "  <- check" if matched < len(words) / 2 else ""
            note = f"{matched}/{len(words)} words heard{flag}"
        result[sid] = dict(sig, times=[round(t, 3) for t in times])
        done += 1
        print(f"  shot {sid}: {note}")
        print(f"      caption: {' '.join(words)}")
        if heard_text:
            print(f"      heard:   {heard_text}")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
    print(f"wrote {os.path.basename(out_path)}: {done} shot(s) timed, {kept} unchanged")


if __name__ == "__main__":
    main()
