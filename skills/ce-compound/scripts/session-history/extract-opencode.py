#!/usr/bin/env python3
"""Reduce a supported OpenCode export or message-list JSON response."""

import json
import sys


def main():
    expected_id = sys.argv[1]
    data = json.load(sys.stdin)
    session_id = None
    if isinstance(data, dict):
        session = data.get("info") or data.get("session") or {}
        session_id = session.get("id")
        if session_id and session_id != expected_id:
            raise ValueError("export describes a different session")
        data = data.get("messages")
    if not isinstance(data, list) or not data:
        raise ValueError("no OpenCode messages in response")
    for message in data:
        info = message.get("info") or {}
        if (info.get("sessionID") or session_id) != expected_id:
            raise ValueError("message session ID is missing or does not match")
        role = info.get("role")
        if role not in {"user", "assistant"}:
            continue
        for part in message.get("parts", []):
            kind = part.get("type")
            if kind == "text":
                print(f"{role}: {part.get('text', '')}")
            elif kind == "tool":
                state = part.get("state") or {}
                result = state.get("output") or state.get("error") or ""
                excerpt = " ".join(str(result).split())
                suffix = "…" if len(excerpt) > 400 else ""
                print(f"tool {part.get('tool', '?')} [{state.get('status', '?')}]: "
                      f"{excerpt[:400]}{suffix}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError, AttributeError) as error:
        sys.exit(f"extract-opencode: {error}")
