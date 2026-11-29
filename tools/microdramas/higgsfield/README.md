# Higgsfield tools for the microdramas

Batch generation through the Higgsfield MCP server, using the signed-in Higgsfield CLI's token.
Each drama project folder (e.g. `microdramas/new stories/exodus`) keeps its own `elements.json`,
`prompts/` and `jobs/`. The `jobs/*-jobs.json` files hold every job id, which later steps need
(a still's job id is its clip's start frame), so keep them.

**Always quote the credit cost and get the user's OK before a run without `--dry`.**

| Step | Command (from the repo root) |
| --- | --- |
| Still requests | `python tools/microdramas/higgsfield/build_image_requests.py "<project>" 1` |
| Make the stills | `python tools/microdramas/higgsfield/submit.py images "<project>/jobs/ep01-images.json" "<project>/images"` |
| Clip requests | `python tools/microdramas/higgsfield/build_clip_requests.py "<project>" 1 [--priority A] [--plain 2,22]` |
| Make the clips | `python tools/microdramas/higgsfield/submit.py videos "<project>/jobs/ep01-clips.json" "<project>/clips" [--only 1] [--skip 1]` |
| Character voice lines | `python tools/microdramas/higgsfield/build_voice_requests.py "<project>" 1` then `submit.py audio "<project>/jobs/ep01-voices.json" "<project>/audio/wav"` (adds a .wav beside each .mp3) |
| Lip-sync clips (Wan 2.7) | `python tools/microdramas/higgsfield/build_lipsync_requests.py "<project>" 1 [--keep-camera 15]` then `submit.py videos "<project>/jobs/ep01-lipsync.json" "<project>/clips"` |
| Wait for loose jobs | `python tools/microdramas/higgsfield/submit.py wait "<out_dir>" file.mp4=<job_id>` |

- Add `--dry` to see what would be submitted.
- To redo one file, move the old file aside (e.g. `-rejected.png`) and delete its entry from the `-jobs.json` file.
- Multi-still shots are expanded from `<project>/prompts/multi-stills.json`.
- Costs (2026-11-29): Nano Banana Pro 2K about 2 credits an image; Kling 3.0 pro (1080p) 1.75 credits a second. Failed jobs are refunded.
- If Kling fails twice on a shot, rebuild with `--plain <shot>`, which writes that shot's Elements as plain words (`"plain"` in elements.json).
- Order per episode: stills → Kling clips (non-speaking) → voice lines (cast in voices.md §4 first) → Wan lip-sync clips → the user's narration take, split with `split_take.py --parts` → render.
- Wan lip-sync: 2.5 credits a second. Its camera is locked by default, because Wan knows only the start frame and a push-in invents a new face and a 3D background; use `--keep-camera` only when the still is already close on the face. The clip's audio is our recording at offset 0.
- Speech: 0.3 credits a line (ElevenLabs). Seed Audio's filter blocks Exodus lines; don't use it.
