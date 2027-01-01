#!/usr/bin/env python3
"""Reduce ordered OpenCode V2 /api/session/<id>/message pages to evidence."""

import json
import sys


def short_result(text):
    limit = 480
    if len(text) <= limit:
        return text
    return f"{text[:240]}\n[… result shortened …]\n{text[-240:]}"


def evidence(message):
    kind = message["type"]
    if kind == "user":
        if message["text"]:
            yield {"role": "user", "text": message["text"]}
    elif kind == "assistant":
        for part in message["content"]:
            if part["type"] == "text" and part["text"]:
                yield {"role": "assistant", "text": part["text"]}
            elif part["type"] == "tool":
                state = part["state"]
                text = "\n".join(item["text"] for item in state.get("content", [])
                                 if item["type"] == "text")
                if not text and isinstance(state.get("error"), dict):
                    text = state["error"].get("message", "")
                yield {"tool": part["name"], "status": state["status"],
                       "result": short_result(text)}
    elif kind == "shell":
        output = message.get("output") or {}
        yield {"tool": "shell", "status": message["status"],
               "result": short_result(output.get("output", ""))}


def main(paths):
    if not paths:
        raise ValueError("provide one or more ordered message pages")
    for path in paths:
        with open(path, encoding="utf-8") as source:
            page = json.load(source)
        if not isinstance(page.get("data"), list) or not isinstance(page.get("cursor"), dict):
            raise ValueError(f"unexpected OpenCode message page: {path}")
        for message in page["data"]:
            for record in evidence(message):
                print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
