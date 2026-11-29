"""Submit image, video or audio requests to Higgsfield, wait, and download the results.

usage: submit.py images|videos|audio <requests.json> <out_dir> [--only 2,22] [--skip 1] [--dry]
       submit.py wait <out_dir> <file>=<job_id> [...]

<requests.json> is a list of {index, file, params} (from build_image_requests.py,
build_clip_requests.py or by hand). Job ids are kept in <requests>-jobs.json, so a rerun never
resubmits a file that already has a job id or already exists in out_dir; to redo a file, move the
old file aside and delete its entry from the -jobs.json file.

Always quote the cost and get the user's OK before running without --dry.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hf_mcp  # noqa: E402

TOOLS = {"images": "generate_image_batch", "videos": "generate_video_batch", "audio": "generate_audio_batch"}
mode = sys.argv[1]

if mode == "wait":
    out_dir = sys.argv[2]
    state = {}
    for n, arg in enumerate(sys.argv[3:]):
        f, jid = arg.split("=", 1)
        state[f] = {"index": n, "job_id": jid}
    hf_mcp.wait_and_download(hf_mcp.Session(), state, out_dir, os.devnull)
    sys.exit()

req_path, out_dir = sys.argv[2], sys.argv[3]
reqs = json.load(open(req_path, encoding="utf-8"))
only = skip = None
if "--only" in sys.argv:
    only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
if "--skip" in sys.argv:
    skip = {int(x) for x in sys.argv[sys.argv.index("--skip") + 1].split(",")}
state_path = hf_mcp.state_path_for(req_path)
state = hf_mcp.load_state(state_path)
os.makedirs(out_dir, exist_ok=True)

todo = []
for q in reqs:
    if only is not None and q["index"] not in only:
        continue
    if skip is not None and q["index"] in skip:
        continue
    if q["file"] in state or os.path.exists(os.path.join(out_dir, q["file"])):
        continue
    todo.append(q)
msg = "%d to submit, %d already have a job id" % (len(todo), len(state))
if mode == "videos":
    secs = sum(q["params"].get("duration", 5) for q in todo)
    msg += ", %d s of video" % secs
print(msg, flush=True)
if "--dry" in sys.argv:
    sys.exit()
hf = hf_mcp.Session()
hf_mcp.submit(hf, TOOLS[mode], "DailyGrace microdrama: episode " + mode, todo, state, state_path)
hf_mcp.wait_and_download(hf, state, out_dir, state_path)
if mode == "audio":
    # the renderer and split_take.py read WAV: keep the .mp3 and add a 44.1 kHz mono .wav beside it
    import subprocess
    for f in state:
        src = os.path.join(out_dir, f)
        if f.endswith(".mp3") and os.path.exists(src) and not os.path.exists(src[:-4] + ".wav"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "44100", "-ac", "1", src[:-4] + ".wav"], check=True)
            print("wav", f[:-4] + ".wav")
