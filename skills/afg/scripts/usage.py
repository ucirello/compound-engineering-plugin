"""Tokens that sessions on this machine spent in some folders since a moment.

Use the OpenCode V2 project statistics API. An explicit AFG_USAGE_DIR still
allows an owner-provided Claude Code transcript directory. Unknown is never zero.
"""
import glob
import json
import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlencode


def parsed(t):
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def spent(folders, since, until=None):
    """Input, cache writes and output; what a cache gives back costs a tenth and is counted so. None when nothing is recorded."""
    start, end = parsed(since), parsed(until) if until else None
    homes = [os.path.realpath(f) for f in folders if f]
    if root := os.environ.get("AFG_USAGE_DIR"):
        return transcript_usage(root, homes, start, end)
    return opencode_usage(homes, start, end)


def api(path, cwd, **params):
    endpoint = path + "?" + urlencode(params)
    result = subprocess.run(["opencode", "api", "get", endpoint], cwd=cwd, capture_output=True, timeout=30, check=True)
    return json.loads(result.stdout)


def opencode_usage(homes, start, end):
    """Charge all measured activity for the verified project IDs once."""
    projects, total = set(), None
    try:
        for home in dict.fromkeys(homes):
            if not os.path.isdir(home):
                continue
            location = api("/api/location", home, **{"location[directory]": home})
            project = location["project"]
            canonical = os.path.realpath(project["canonical"])
            if os.path.realpath(location["directory"]) != home or canonical not in homes or not project["id"]:
                return None
            projects.add(project["id"])
        for project_id in projects:
            params = {"project": project_id, "from": int(start.timestamp() * 1000), "tools": "none"}
            if end is not None:
                params["to"] = int(end.timestamp() * 1000)
            stats = api("/api/experimental/session/stats", next(h for h in homes if os.path.isdir(h)), **params)["data"]
            if stats["range"]["from"] != params["from"] or end is not None and stats["range"]["to"] != params["to"]:
                return None
            if not stats["steps"]:
                continue
            tokens = stats["tokens"]
            counts = (tokens["input"], tokens["output"], tokens["cache"]["write"], tokens["cache"]["read"])
            if any(type(n) not in (int, float) or n < 0 or n != int(n) for n in counts):
                return None
            total = (total or 0) + int(sum(counts[:3]) + counts[3] // 10)
        return total
    except (OSError, subprocess.SubprocessError, TypeError, ValueError, KeyError, OverflowError):
        return None


def transcript_usage(root, homes, start, end):
    seen, total = {}, None
    for path in glob.glob(os.path.join(glob.escape(root), "**", "*.jsonl"), recursive=True):
        try:
            if datetime.fromtimestamp(os.path.getmtime(path), timezone.utc) < start:
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"usage"' not in line:
                        continue
                    try:
                        r = json.loads(line)
                        u, at = r["message"]["usage"], parsed(r["timestamp"])
                        here = os.path.realpath(r["cwd"])
                        n = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("output_tokens", 0) + u.get("cache_read_input_tokens", 0) // 10
                        key = r["message"].get("id") or (path, r["timestamp"])
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
                    if at >= start and (end is None or at < end) and any(here == h or here.startswith(h + os.sep) for h in homes):
                        # A streamed message is written several times; the last is whole.
                        seen[key] = max(n, seen.get(key, 0))
                        total = 0
        except OSError:
            continue
    return None if total is None else sum(seen.values())
