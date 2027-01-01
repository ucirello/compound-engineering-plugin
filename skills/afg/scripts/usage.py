"""Read OpenCode's recorded usage for the exact grant window and workspace directories."""
import json
import re
import subprocess
import urllib.parse
from datetime import datetime, timezone


def parsed(t):
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def pages(path, params, cwd):
    seen = set()
    while True:
        query = urllib.parse.urlencode(params)
        result = subprocess.run(["opencode", "api", "get", f"{path}?{query}"], cwd=cwd,
                                capture_output=True, text=True, timeout=20, check=True)
        reply = json.loads(result.stdout)
        if not isinstance(reply["data"], list):
            raise ValueError("OpenCode did not return a page of usage data")
        yield from reply["data"]
        cursor = reply["cursor"].get("next")
        if not cursor:
            return
        if cursor in seen:
            raise ValueError("OpenCode repeated a usage page")
        seen.add(cursor)
        params = {**params, "cursor": cursor}


def spent(folders, since, until=None):
    """Input, output, reasoning and cache writes; cache reads count one tenth. Unknown is never zero."""
    homes = list(dict.fromkeys(folder for folder in folders if folder))
    if not homes:
        return None
    start = parsed(since).timestamp() * 1000
    end = (parsed(until) if until else datetime.now(timezone.utc)).timestamp() * 1000
    sessions, seen = set(), {}
    try:
        for directory in homes:
            for row in pages("/api/session", {"directory": directory}, homes[0]):
                session = row["id"]
                if not isinstance(session, str) or not re.fullmatch(r"ses_[A-Za-z0-9_-]+", session):
                    raise ValueError("OpenCode returned an invalid session ID")
                sessions.add(session)
        for session in sessions:
            for row in pages(f"/api/session/{session}/message", {"type": "assistant"}, homes[0]):
                # Completion timestamps include the usage of tool turns that started before a grant boundary.
                at = row["time"].get("completed", row["time"]["created"])
                if not start <= at < end:
                    continue
                usage = row.get("tokens")
                if usage is None:
                    if row.get("finish") not in (None, "error", "unknown"):
                        return None
                    continue
                cache = usage["cache"]
                amounts = (usage["input"], usage["output"], usage["reasoning"], cache["write"], cache["read"])
                if any(isinstance(n, bool) or not isinstance(n, (int, float)) or n < 0 for n in amounts):
                    return None
                seen[session, row["id"]] = sum(amounts[:4]) + amounts[4] // 10
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return int(sum(seen.values())) if seen else None
