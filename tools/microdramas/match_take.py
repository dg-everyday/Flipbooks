"""Anchors that retime a lip-sync clip to a different recording of the same line (render "clip_map").

    python tools/microdramas/match_take.py <clip.mp4> <take.wav>
    python tools/microdramas/match_take.py <clip.mp4> <take.wav> --text "No. It's Jonas Bautista."
    python tools/microdramas/match_take.py <clip.mp4> <take.wav> --preview render/preview-ep1-s07.mp4

The clip's own soundtrack is the take its mouth was animated to (for example a Google Flow clip
that spoke the line in a voice of its own). Each word's start and end are found in both
recordings by forced alignment (torchaudio's MMS_FA, a wav2vec2 aligner; about 1.2 GB, downloaded
once to the torch hub cache), and each pair of the same word gives two anchors [voice_t, clip_t]:
at voice_t seconds into the take, show the clip at clip_t. The renderer interpolates between
anchors (real speed outside them), so every word, and every pause between words, lines up.

The words to align: --text if given; otherwise the shot's line from the episode's
script/epN-vo.txt, found by the clip's name (clips/ep1-s15b.mp4 is line "s15b" of
script/ep1-vo.txt); otherwise what Whisper hears in each recording. Whisper (small, English) also
transcribes both recordings either way, and prints them, so a recording that says something else
shows up. When the two say different words, only the words they share are paired.

Prints the JSON list to paste as the layer's "clip_map". --preview also writes a quick check: the
clip retimed through the anchors, with the take as its sound (not the renderer's output, but the
same mapping).

Why forced alignment and not Whisper's own word times: Whisper put the first word of a clip at
0.0 s when it really began 0.3 to 0.9 s in (Flow clips start with a breath of silence), which
threw the whole line out of sync.
"""
import difflib
import json
import os
import re
import subprocess
import sys

import numpy as np

SR = 16000
NUMBERS = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six",
           "7": "seven", "8": "eight", "9": "nine", "10": "ten", "100": "hundred", "1000": "thousand"}


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def tokens(text):
    """The words as the aligner spells them: lower case a to z only ("it's" is "its")."""
    out = []
    for word in text.lower().replace("’", "'").split():
        word = re.sub(r"[^a-z0-9]", "", word)
        if word.isdigit():
            if word in NUMBERS:
                out.append(NUMBERS[word])
            else:
                print(f"  (skipped the number {word}: give the line with --text, in words)", file=sys.stderr)
            continue
        if word:
            out.append(word)
    return out


def line_from_script(clip):
    """The shot's line from script/epN-vo.txt, by the clip's name, or None."""
    m = re.match(r"ep(\d+)-(s\d+[a-z]?)\.", os.path.basename(clip))
    if not m:
        return None
    drama = os.path.dirname(os.path.dirname(os.path.abspath(clip)))
    vo = os.path.join(drama, "script", f"ep{m.group(1)}-vo.txt")
    if not os.path.exists(vo):
        return None
    with open(vo, encoding="utf-8") as f:
        for line in f:
            found = re.match(r"(s\d+[a-z]?) \[\w+\] (?:\(.*?\) )?(.*)", line.strip())
            if found and found.group(1) == m.group(2):
                return found.group(2)
    return None


def hear(asr, audio):
    return asr({"raw": audio, "sampling_rate": SR})["text"].strip()


def align(fa, audio, words):
    """[(start, end)] of each word in the recording, in seconds."""
    import torch
    model, tokenizer, aligner = fa
    wav = torch.from_numpy(audio).unsqueeze(0)
    with torch.inference_mode():
        emission, _ = model(wav)
        spans = aligner(emission[0], tokenizer(words))
    ratio = wav.shape[1] / emission.shape[1] / SR
    return [(span[0].start * ratio, span[-1].end * ratio) for span in spans]


def anchors_for(take_words, take_times, clip_words, clip_times):
    sm = difflib.SequenceMatcher(None, take_words, clip_words, autojunk=False)
    anchors = []
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            (ts, te), (cs, ce) = take_times[a + k], clip_times[b + k]
            for vt, ct in ((ts, cs), (te, ce)):
                if not anchors or (vt > anchors[-1][0] + 0.02 and ct > anchors[-1][1] + 0.02):
                    anchors.append([round(vt, 3), round(ct, 3)])
    matched = sum(n for _, _, n in sm.get_matching_blocks())
    return anchors, matched


def clip_time(anchors, vt):
    """The renderer's mapping (render_episode.clip_time): slope 1 outside the anchors."""
    xs = [p[0] for p in anchors]
    ys = [p[1] for p in anchors]
    if vt <= xs[0]:
        return ys[0] + (vt - xs[0])
    if vt >= xs[-1]:
        return ys[-1] + (vt - xs[-1])
    return float(np.interp(vt, xs, ys))


def preview(clip, take, anchors, out):
    import cv2
    cap = cv2.VideoCapture(clip)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    h, w = frames[0].shape[:2]
    take_len = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", take], capture_output=True, text=True).stdout)
    silent = out + ".silent.mp4"
    writer = cv2.VideoWriter(silent, cv2.VideoWriter_fourcc(*"mp4v"), 30, (w, h))
    for i in range(int((take_len + 0.5) * 30)):
        src = int(round(max(clip_time(anchors, i / 30), 0.0) * fps))
        writer.write(frames[min(max(src, 0), len(frames) - 1)])
    writer.release()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", take, "-c:v", "libx264", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], check=True)
    os.remove(silent)
    print("preview:", out, file=sys.stderr)


def main():
    args = sys.argv[1:]
    text = out = None
    if "--text" in args:
        i = args.index("--text")
        text = args[i + 1]
        del args[i:i + 2]
    if "--preview" in args:
        i = args.index("--preview")
        out = args[i + 1]
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    clip, take = args

    from torchaudio.pipelines import MMS_FA
    from transformers import pipeline
    asr = pipeline("automatic-speech-recognition", model="openai/whisper-small.en", device="cpu")
    fa = (MMS_FA.get_model(), MMS_FA.get_tokenizer(), MMS_FA.get_aligner())

    clip_audio, take_audio = pcm(clip), pcm(take)
    clip_heard, take_heard = hear(asr, clip_audio), hear(asr, take_audio)
    print("clip :", clip_heard, file=sys.stderr)
    print("take :", take_heard, file=sys.stderr)

    if text is None:
        text = line_from_script(clip)
        if text:
            print("line :", text, "(from the script)", file=sys.stderr)
    if text:
        clip_words = take_words = tokens(text)
        for name, heard in (("clip", clip_heard), ("take", take_heard)):
            if tokens(heard) != clip_words:
                print(f"  note: the {name} may not say the line exactly; check the transcript above",
                      file=sys.stderr)
    else:
        clip_words, take_words = tokens(clip_heard), tokens(take_heard)

    clip_times = align(fa, clip_audio, clip_words)
    take_times = align(fa, take_audio, take_words)
    anchors, matched = anchors_for(take_words, take_times, clip_words, clip_times)
    for word, (cs, ce) in zip(clip_words, clip_times):
        print(f"  clip {cs:5.2f}-{ce:5.2f}  {word}", file=sys.stderr)
    print("matched %d of %d words" % (matched, len(take_words)), file=sys.stderr)
    print(json.dumps(anchors))
    if out:
        preview(clip, take, anchors, out)


if __name__ == "__main__":
    main()
