#!/usr/bin/env python3
"""Read an OpenCode V2 export or messages response; print evidence-only JSONL."""

import argparse
import json
import sys


def reduce_messages(payload, source_id):
    messages = payload.get("messages")
    if messages is not None:
        if payload.get("info", {}).get("id") != source_id:
            raise ValueError("export does not belong to the requested session")
    else:
        # `opencode api get` may wrap the HTTP response with its location.
        response = payload.get("data")
        if isinstance(response, dict):
            payload = response
        messages = payload.get("data")
        if any((payload.get("cursor") or {}).values()):
            raise ValueError("messages response is paginated; use the full session export")
    if not isinstance(messages, list):
        raise ValueError("expected OpenCode V2 session messages")

    for message in messages:
        kind = message.get("type")
        if kind == "user" and message.get("text"):
            yield {"role": "user", "text": message["text"]}
        if kind != "assistant":
            continue
        for part in message.get("content", []):
            if part.get("type") == "text" and part.get("text"):
                yield {"role": "assistant", "text": part["text"]}
            if part.get("type") != "tool":
                continue
            state = part.get("state", {})
            results = (item["text"] for item in state.get("content", []) if item.get("type") == "text")
            error = state.get("error") or {}
            result = " ".join([error.get("message", ""), *results]).strip()
            yield {
                "tool": part["name"],
                "status": state.get("status"),
                "result": result[:400] + ("…" if len(result) > 400 else ""),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_id")
    args = parser.parse_args()
    try:
        found_text = False
        for item in reduce_messages(json.load(sys.stdin), args.source_id):
            found_text |= "text" in item
            print(json.dumps(item, ensure_ascii=False))
        if not found_text:
            raise ValueError("no user or assistant text found")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        sys.exit(f"OpenCode session reduction failed: {exc}")


if __name__ == "__main__":
    main()
