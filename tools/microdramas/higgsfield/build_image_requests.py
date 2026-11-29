"""Build Nano Banana Pro requests for one episode's shot stills.

usage: build_image_requests.py <project_dir> <episode>
  reads   <project>/prompts/image-shots.csv, <project>/elements.json,
          <project>/prompts/multi-stills.json (optional: "<ep>-<shot>": [[suffix, picture sentence], ...])
  writes  <project>/jobs/epNN-images.json   (then run submit.py images on it)

Each @Tag becomes <<<element_id>>>. A multi-still shot is expanded into one image per entry in
multi-stills.json, replacing only the first (picture) sentence of its prompt.
"""
import csv
import json
import os
import re
import sys

project, ep = sys.argv[1], int(sys.argv[2])
reg = {k: v["id"] for k, v in json.load(open(os.path.join(project, "elements.json"), encoding="utf-8")).items()
       if not k.startswith("_")}
multi_path = os.path.join(project, "prompts", "multi-stills.json")
multi = json.load(open(multi_path, encoding="utf-8")) if os.path.exists(multi_path) else {}
missing = set()


def tagify(text):
    def sub(m):
        tag = m.group(1)
        if tag in reg:
            return "<<<%s>>>" % reg[tag]
        missing.add(tag)
        return "@" + tag
    return re.sub(r"@([A-Z][A-Za-z]+)", sub, text)


rows = [r for r in csv.DictReader(open(os.path.join(project, "prompts", "image-shots.csv"), encoding="utf-8-sig"))
        if int(r["episode"]) == ep]
reqs = []
for r in rows:
    shot, prompt = int(r["shot"]), r["prompt"]
    key = "%d-%d" % (ep, shot)
    if r["type"] == "multi-still" and key in multi:
        rest = prompt[prompt.index(". ") + 2:]
        for n, (suf, pic) in enumerate(multi[key]):
            reqs.append({"index": shot * 10 + n + 1, "file": "ep%02d-%02d%s.png" % (ep, shot, suf),
                         "params": {"model": "nano_banana_pro", "prompt": tagify(pic + " " + rest),
                                    "aspect_ratio": "9:16", "resolution": "2k"}})
    else:
        if r["type"] == "multi-still":
            print("WARNING: multi-still shot %d has no entry in multi-stills.json; making one still" % shot)
        reqs.append({"index": shot * 10, "file": "ep%02d-%02d.png" % (ep, shot),
                     "params": {"model": "nano_banana_pro", "prompt": tagify(prompt),
                                "aspect_ratio": "9:16", "resolution": "2k"}})
os.makedirs(os.path.join(project, "jobs"), exist_ok=True)
out = os.path.join(project, "jobs", "ep%02d-images.json" % ep)
json.dump(reqs, open(out, "w", encoding="utf-8"), indent=1)
print(len(reqs), "images ->", out, "| missing Elements:", sorted(missing) or "none")
