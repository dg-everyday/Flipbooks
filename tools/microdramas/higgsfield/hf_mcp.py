"""Shared Higgsfield MCP access for the microdrama tools.

Talks JSON-RPC to the Higgsfield MCP server with the Higgsfield CLI's own access token (never printed
or stored). Needs the CLI installed and signed in: `higgsfield auth login`.

On this PC `hf` on PATH is the Hugging Face CLI and `higgsfield` is a PowerShell wrapper, so the
binary inside the npm package is called directly.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

URL = "https://mcp.higgsfield.ai/mcp"
HF_EXE = os.path.expandvars(r"%APPDATA%\npm\node_modules\@higgsfield\cli\vendor\hf.exe")
FAILED = ("failed", "nsfw", "ip_detected", "canceled", "cancelled")


class Session:
    def __init__(self, client="dailygrace-microdramas"):
        self.token = subprocess.run([HF_EXE, "auth", "token"], capture_output=True, text=True).stdout.strip()
        if not self.token:
            raise SystemExit("No Higgsfield token: run `higgsfield auth login` first.")
        self.session = None
        self.rid = 0
        self._post({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                               "clientInfo": {"name": client, "version": "1"}}})
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            pass

    def _post(self, payload):
        req = urllib.request.Request(URL, data=json.dumps(payload).encode(), method="POST")
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json, text/event-stream")
        if self.session:
            req.add_header("Mcp-Session-Id", self.session)
        # urlopen raises URLError only while connecting and sending (the TCP connect, the TLS
        # handshake, the request bytes), before any response; an error while waiting for the
        # response is raised bare. So a URLError means the request never fully reached the server,
        # and retrying it cannot submit a job twice. (Some networks drop about half of new
        # connections to Cloudflare, Higgsfield's front end: 2026-12-07.)
        for attempt in range(8):
            try:
                r = urllib.request.urlopen(req, timeout=120)
                break
            except urllib.error.HTTPError:
                raise
            except urllib.error.URLError:
                if attempt == 7:
                    raise
                time.sleep(2 + 2 * attempt)
        with r:
            self.session = r.headers.get("Mcp-Session-Id") or self.session
            raw = r.read().decode()
        data = raw
        for line in raw.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
        return json.loads(data) if data.strip() else {}

    def call(self, tool, args):
        """Call one MCP tool and return its structured result."""
        self.rid += 1
        res = self._post({"jsonrpc": "2.0", "id": self.rid, "method": "tools/call",
                          "params": {"name": tool, "arguments": args}})
        result = res.get("result", res)
        sc = result.get("structuredContent")
        if sc is None:
            try:
                sc = json.loads(result["content"][0]["text"])
            except Exception:
                sc = result
        return sc


def load_state(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {}


def save_state(path, state):
    json.dump(state, open(path, "w", encoding="utf-8"), indent=1)


def state_path_for(requests_path):
    return os.path.splitext(requests_path)[0] + "-jobs.json"


def result_urls(job):
    urls = job.get("result_urls") or ([job["result_url"]] if job.get("result_url") else [])
    if not urls:
        urls = [r.get("url") for r in job.get("results", []) if isinstance(r, dict) and r.get("url")]
    return urls


def submit(hf, tool, context, todo, state, state_path):
    """Submit request dicts ({index, file, params}) in groups of 12; record each job id in state."""
    for i in range(0, len(todo), 12):
        group = todo[i:i + 12]
        res = hf.call(tool, {"context": context,
                             "requests": [{"index": q["index"], "params": q["params"]} for q in group]})
        jobs = res.get("jobs") or res.get("results") or []
        got = 0
        for j in jobs:
            q = next((q for q in group if q["index"] == j.get("index")), None)
            jid = j.get("job_id") or j.get("id")
            if q and jid:
                state[q["file"]] = {"index": q["index"], "job_id": jid}
                got += 1
            else:
                print("NOT SUBMITTED:", json.dumps(j)[:300], flush=True)
        save_state(state_path, state)
        print("batch", i // 12 + 1, "submitted", got, "of", len(group), flush=True)


def wait_and_download(hf, state, out_dir, state_path, minutes=50):
    """Wait for every job in state that has no file yet; download results; mark ok or failed."""
    pending = {f: s for f, s in state.items()
               if not os.path.exists(os.path.join(out_dir, f)) and s.get("status") is None}
    deadline = time.time() + minutes * 60
    while pending and time.time() < deadline:
        items = list(pending.items())
        for k in range(0, len(items), 12):
            grp = items[k:k + 12]
            res = hf.call("jobs_wait", {"jobs": [{"index": s["index"], "job_id": s["job_id"]} for _, s in grp],
                                        "timeout_seconds": 15})
            for j in res.get("jobs", []):
                f = next((f for f, s in grp if s["job_id"] == j.get("job_id")), None)
                if not f:
                    continue
                st = j.get("status")
                urls = result_urls(j)
                if st == "completed" and urls:
                    urllib.request.urlretrieve(urls[0], os.path.join(out_dir, f))
                    state[f]["status"] = "ok"
                    pending.pop(f, None)
                    print("ok", f, flush=True)
                elif st in FAILED:
                    state[f]["status"] = st
                    state[f]["error"] = j.get("error")
                    pending.pop(f, None)
                    print(st.upper(), f, j.get("error"), flush=True)
        save_state(state_path, state)
        if pending:
            time.sleep(10)
    ok = sum(1 for s in state.values() if s.get("status") == "ok")
    print("done:", ok, "ok | still pending:", sorted(pending), flush=True)
