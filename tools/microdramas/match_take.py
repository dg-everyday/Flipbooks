"""Anchors that retime a lip-sync clip to a different recording of the same line (render "clip_map").

    python tools/microdramas/match_take.py <clip.mp4> <new_take.wav>

The clip's own soundtrack is the take its mouth was animated to. Both recordings are run through a
speech recogniser (Whisper small, word timestamps); the same words are paired up in order, and each
pair's start times become an anchor [voice_t, clip_t]: at voice_t seconds into the new take, show
the clip at clip_t. The renderer interpolates between anchors (real speed outside them).
Prints the JSON list to paste as the layer's "clip_map", plus each recording's transcript, so a
misread line shows up. Use it when a character's voice is recast after the lip-sync clip was made.
"""
import difflib
import json
import re
import subprocess
import sys

import numpy as np


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def words(asr, path):
    out = asr({"raw": pcm(path), "sampling_rate": 16000}, return_timestamps="word")
    found = []
    for chunk in out["chunks"]:
        w = re.sub(r"[^a-z]", "", chunk["text"].lower())
        if w:
            found.append((w, float(chunk["timestamp"][0])))
    return found, out["text"].strip()


def main():
    from transformers import pipeline
    asr = pipeline("automatic-speech-recognition", model="openai/whisper-small.en", device="cpu")
    clip_words, clip_text = words(asr, sys.argv[1])
    take_words, take_text = words(asr, sys.argv[2])
    print("clip :", clip_text, file=sys.stderr)
    print("take :", take_text, file=sys.stderr)
    sm = difflib.SequenceMatcher(None, [w for w, _ in take_words], [w for w, _ in clip_words], autojunk=False)
    anchors = []
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            vt, ct = take_words[a + k][1], clip_words[b + k][1]
            if not anchors or (vt > anchors[-1][0] + 0.05 and ct > anchors[-1][1] + 0.05):
                anchors.append([round(vt, 2), round(ct, 2)])
    print("matched %d of %d words" % (len(anchors), len(take_words)), file=sys.stderr)
    print(json.dumps(anchors))


if __name__ == "__main__":
    main()
