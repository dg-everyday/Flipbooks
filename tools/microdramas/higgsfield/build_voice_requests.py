"""Build Higgsfield text-to-speech requests for one episode's character lines.

usage: build_voice_requests.py <project_dir> <episode>
  reads   <project>/audio/tts/epNN-sSS[a]-<role>.txt   (written by the drama's build_tts_text.py)
          <project>/voices/voices.md §4 casting table  (script tag -> preset voice id)
  writes  <project>/jobs/epNN-voices.json               (then: submit.py audio ... <project>/audio/wav)

Every character uses ElevenLabs through text2speech_v2 (Seed Audio's content filter blocks Exodus
lines). The narrator is not here: the user records it as one take and split_take.py --parts cuts it.
"""
import glob
import json
import os
import re
import sys

project, ep = sys.argv[1], int(sys.argv[2])
cast = {}
for line in open(os.path.join(project, "voices", "voices.md"), encoding="utf-8"):
    m = re.match(r"\|\s*V\d+\s*\|\s*`(\w+)`\s*\|(.*)", line)
    if m:
        vid = re.search(r"preset `([0-9a-f-]{36})`", m.group(2))
        if vid:
            cast[m.group(1).lower()] = vid.group(1)

reqs, missing = [], set()
files = sorted(glob.glob(os.path.join(project, "audio", "tts", "ep%02d-s*-*.txt" % ep)))
for n, path in enumerate(files, 1):
    name = os.path.basename(path)[:-4]
    role = name.rsplit("-", 1)[1]
    if role not in cast:
        missing.add(role.upper())
        continue
    text = open(path, encoding="utf-8").read().strip()
    reqs.append({"index": n, "file": name + ".mp3", "params": {
        "model": "text2speech_v2", "variant": "elevenlabs", "prompt": text,
        "voice_type": "preset", "voice_id": cast[role]}})
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(project, "jobs", "ep%02d-voices.json" % ep)
json.dump(reqs, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(reqs), "lines, about %.1f credits ->" % (len(reqs) * 0.3), out)
if missing:
    print("NOT CAST in voices.md §4 (cast them first):", ", ".join(sorted(missing)))
