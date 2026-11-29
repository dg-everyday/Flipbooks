"""Build Wan 2.7 lip-sync clip requests for one episode's speaking shots.

usage: build_lipsync_requests.py <project_dir> <episode> [--keep-camera 15,22]
  reads   <project>/prompts/animation-shots.csv   (rows with a lip_sync speaker)
          <project>/jobs/epNN-images-jobs.json     (the still = start frame)
          <project>/jobs/epNN-voices-jobs.json     (the line's TTS job = the audio)
          <project>/audio/wav/epNN-sSS-<role>.wav  (for the clip length)
  writes  <project>/jobs/epNN-lipsync.json         (then: submit.py videos ... <project>/clips)

What worked on Exodus episode 1 (2026-11-29): start_image + audio_references in Wan 2.7 at 1080p
(2.5 credits a second). The clip's soundtrack is our recording at offset 0. Wan knows no
Elements, only the start frame, so a push-in invents a new face and a 3D background: the camera
is LOCKED by default. --keep-camera keeps the script's camera move for the named shots (fine when
the start frame is already close on the face, as in ep 1 shot 15).
Clip length = the line + 0.4 s, rounded up (2-15 s).
"""
import csv
import json
import math
import os
import re
import sys
import wave

project, ep = sys.argv[1], int(sys.argv[2])
keep = set()
if "--keep-camera" in sys.argv:
    keep = {int(x) for x in sys.argv[sys.argv.index("--keep-camera") + 1].split(",")}
reg = {k: v for k, v in json.load(open(os.path.join(project, "elements.json"), encoding="utf-8")).items()
       if not k.startswith("_")}
stills = json.load(open(os.path.join(project, "jobs", "ep%02d-images-jobs.json" % ep), encoding="utf-8"))
voices = json.load(open(os.path.join(project, "jobs", "ep%02d-voices-jobs.json" % ep), encoding="utf-8"))

LOCKED = ("Camera: locked off and completely still, the same framing as the start frame from the first frame "
          "to the last: no zoom, no push-in, no dolly, no cut, no close-up.")
SPEAK = ("{who} speaks the words of the audio in exact lip-sync: the clay lips and jaw shape each syllable "
         "clearly. The expression stays as in the start frame throughout: no smile, no grin, no bared teeth, "
         "no widening of the eyes.")
AVOID_EXTRA = "camera movement, zoom, close-up, extra teeth, the background turning photographic"


def plain(tag):
    """Wan has no Elements: write @Tag as words (elements.json "plain" if set)."""
    return reg.get(tag, {}).get("plain") or re.sub(r"(?<!^)([A-Z])", r" \1", tag).lower()


reqs, total = [], 0
for r in csv.DictReader(open(os.path.join(project, "prompts", "animation-shots.csv"), encoding="utf-8-sig")):
    if int(r["episode"]) != ep or not r["lip_sync"]:
        continue
    shot = int(r["shot"])
    role, element = r["lip_sync"].split(":")
    audio = "ep%02d-s%02d-%s" % (ep, shot, role.lower())
    if audio + ".mp3" not in voices:
        print("SKIP shot %d: no voice job for %s (make the voice lines first)" % (shot, audio))
        continue
    still = r["start_frame"].split("/")[-1]
    with wave.open(os.path.join(project, "audio", "wav", audio + ".wav")) as w:
        secs = w.getnframes() / w.getframerate()
    dur = max(2, min(15, math.ceil(secs + 0.4)))
    prompt = r["prompt"]
    prompt = re.sub(r"@\w+ keeps exactly the expression.*?added afterwards\.",
                    SPEAK.format(who="@" + element), prompt)
    if shot not in keep:
        prompt = re.sub(r"Camera: [^.]*\.", LOCKED, prompt)
    prompt = re.sub(r"@([A-Z][A-Za-z]+)", lambda m: plain(m.group(1)), prompt)
    prompt += " Avoid: " + AVOID_EXTRA + ", " + r["negative"]
    reqs.append({"index": shot, "file": "ep%02d-%02d.mp4" % (ep, shot), "params": {
        "model": "wan2_7", "aspect_ratio": "9:16", "resolution": "1080p", "duration": dur, "prompt": prompt,
        "medias": [{"role": "start_image", "value": stills[still]["job_id"]},
                   {"role": "audio_references", "value": voices[audio + ".mp3"]["job_id"]}]}})
    total += dur
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(project, "jobs", "ep%02d-lipsync.json" % ep)
json.dump(reqs, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(reqs), "lip-sync clips,", total, "s, about %.1f credits ->" % (total * 2.5), out)
