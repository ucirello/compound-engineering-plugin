#!/usr/bin/env python3
"""Reduce an OpenCode session export or message response read from stdin."""

import json
import sys

RESULT_LIMIT = 240


def emit_text(label, value):
    if isinstance(value, str) and value.strip():
        print(f"{label}: {value.strip()}\n")
        return True
    return False


def short_result(state):
    content = state.get("content")
    if isinstance(content, list):
        content = " ".join(
            part["text"] for part in content
            if part.get("type") == "text" and isinstance(part.get("text"), str)
        )
    for value in (content, state.get("output"), state.get("error")):
        if isinstance(value, str) and value.strip():
            line = " ".join(value.split())
            return line[:RESULT_LIMIT] + ("…" if len(line) > RESULT_LIMIT else "")
    return ""


def reduce_messages(messages, session_id):
    has_text = False
    for message in messages:
        info = message.get("info", message)
        if info.get("sessionID", session_id) != session_id:
            raise ValueError("message belongs to a different session")
        role = info.get("role", info.get("type"))
        if role not in ("user", "assistant"):
            continue
        has_text |= emit_text(role, info.get("text"))
        for part in message.get("parts", message.get("content", [])):
            if part.get("type") == "text":
                has_text |= emit_text(role, part.get("text"))
            elif role == "assistant" and part.get("type") == "tool":
                state = part.get("state", {})
                name = part.get("name", part.get("tool", "unknown"))
                status = state.get("status", "unknown")
                result = short_result(state)
                print(f"tool: {name} ({status})" + (f" — {result}" if result else ""))
    if not has_text:
        raise ValueError("no user or assistant text in the exported session")


def main():
    if len(sys.argv) != 2:
        raise ValueError("usage: reduce-opencode.py <session-id> < export.json")
    session_id = sys.argv[1]
    payload = json.load(sys.stdin)
    if isinstance(payload, dict):
        if payload.get("info", {}).get("id", session_id) != session_id:
            raise ValueError("export belongs to a different session")
        payload = payload.get("messages")
    if not isinstance(payload, list):
        raise ValueError("expected OpenCode exported messages or a message array")
    reduce_messages(payload, session_id)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, AttributeError) as error:
        sys.exit(f"Cannot reduce OpenCode session: {error}")
