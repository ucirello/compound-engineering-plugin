"""Tokens that sessions on this machine spent in some folders since a moment.

Read OpenCode session exports from an explicitly configured directory.
Unknown usage is never zero.
"""
import glob
import json
import os
from datetime import datetime, timezone


def parsed(t):
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def spent(folders, since, until=None):
    """Input, cache writes and output; what a cache gives back costs a tenth and is counted so. None when nothing is recorded."""
    root = os.environ.get("AFG_USAGE_DIR")
    if not root:
        return None
    start, end = parsed(since), parsed(until) if until else None
    homes = [os.path.realpath(f) for f in folders if f]
    seen = {}
    for path in glob.glob(os.path.join(glob.escape(root), "**", "*.json"), recursive=True):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                export = json.load(f)
            here = os.path.realpath(export["info"]["directory"])
            if not any(here == home or here.startswith(home + os.sep) for home in homes):
                continue
            for message in export["messages"]:
                try:
                    info = message["info"]
                    if info["role"] != "assistant":
                        continue
                    at = datetime.fromtimestamp(info["time"]["created"] / 1000, timezone.utc)
                    if at < start or end is not None and at >= end:
                        continue
                    tokens = info["tokens"]
                    cache = tokens.get("cache") or {}
                    amount = (tokens["input"] + tokens["output"] + cache.get("write", 0)
                              + cache.get("read", 0) // 10)
                    key = info["id"]
                    seen[key] = max(seen.get(key, 0), amount)
                except (KeyError, ValueError, TypeError, OverflowError, OSError):
                    continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sum(seen.values()) if seen else None
