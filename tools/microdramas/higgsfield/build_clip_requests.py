"""Build Kling 3.0 clip requests for one episode.

usage: build_clip_requests.py <project_dir> <episode> [--priority A] [--plain 2,22] [--with-speaking]
  reads   <project>/prompts/animation-shots.csv, <project>/elements.json,
          <project>/jobs/epNN-images-jobs.json (the stills' job ids = start frames)
  writes  <project>/jobs/epNN-clips.json   (then run submit.py videos on it)

Kling 3.0 "pro" = 1080p at 1.75 credits a second and takes any whole-second length, so each clip is
the shot's trim + 0.3 s, rounded up (3-10 s). Kling has no negative field: it is appended as "Avoid:".
--plain writes the named shots' Elements as plain words instead of <<<id>>>: use it when Kling fails
twice on a shot ("Something went wrong" / "Reference element is not ready"); the start frame
already carries the look.
Speaking shots (a lip_sync speaker in the CSV) are left out: build_lipsync_requests.py makes them
in Wan 2.7 with the voice line. --with-speaking puts them back (Kling, mouth still).
"""
import csv
import json
import math
import os
import re
import sys

project, ep = sys.argv[1], int(sys.argv[2])
priority = sys.argv[sys.argv.index("--priority") + 1] if "--priority" in sys.argv else "A"
plain = set()
if "--plain" in sys.argv:
    plain = {int(x) for x in sys.argv[sys.argv.index("--plain") + 1].split(",")}
reg = {k: v for k, v in json.load(open(os.path.join(project, "elements.json"), encoding="utf-8")).items()
       if not k.startswith("_")}
stills = json.load(open(os.path.join(project, "jobs", "ep%02d-images-jobs.json" % ep), encoding="utf-8"))


def words(tag):
    """@SlaveMan -> 'slave man' style plain wording, from the Element's display name if it has one."""
    name = reg.get(tag, {}).get("plain") or re.sub(r"(?<!^)([A-Z])", r" \1", tag).lower()
    return name


reqs, total = [], 0
for r in csv.DictReader(open(os.path.join(project, "prompts", "animation-shots.csv"), encoding="utf-8-sig")):
    if int(r["episode"]) != ep or r["priority"] != priority:
        continue
    shot = int(r["shot"])
    if r["lip_sync"] and "--with-speaking" not in sys.argv:
        continue                     # speaking shots are made by build_lipsync_requests.py (Wan 2.7)
    still = r["start_frame"].split("/")[-1]
    if still not in stills:
        print("SKIP shot %d: no job id for %s" % (shot, still))
        continue
    dur = max(3, min(10, math.ceil(float(r["trim_s"]) + 0.3)))
    if shot in plain:
        prompt = re.sub(r"@([A-Z][A-Za-z]+)", lambda m: words(m.group(1)), r["prompt"])
    else:
        prompt = re.sub(r"@([A-Z][A-Za-z]+)",
                        lambda m: "<<<%s>>>" % reg[m.group(1)]["id"] if m.group(1) in reg else m.group(1),
                        r["prompt"])
    prompt += " Avoid: " + r["negative"]
    reqs.append({"index": shot, "file": r["clip"].split("/")[-1], "duration": dur, "params": {
        "model": "kling3_0", "prompt": prompt, "aspect_ratio": "9:16", "duration": dur, "mode": "pro",
        "sound": "off", "medias": [{"role": "start_image", "value": stills[still]["job_id"]}]}})
    total += dur
out = os.path.join(project, "jobs", "ep%02d-clips.json" % ep)
json.dump(reqs, open(out, "w", encoding="utf-8"), indent=1)
print(len(reqs), "clips,", total, "s, about %.2f credits ->" % (total * 1.75), out)
