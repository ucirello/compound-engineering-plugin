#!/usr/bin/env python3
"""Check setup's prospective scratch directory or local config for ignore coverage."""

import os
from pathlib import Path
import re
import subprocess
import sys


def component_pattern(pattern):
    """Translate gitignore wildcards without allowing ordinary * or ? across /."""
    tokens = re.finditer(r"\\.|(?:^|/)\*{2,}/|\*+|\?|\[!?]?[^\]]+\]|.", pattern)
    for token in tokens:
        text = token.group()
        if text.startswith("\\") and len(text) > 1:
            yield re.escape(text[1:])
        elif text.endswith("**/"):
            yield ("/" if text[0] == "/" else "") + "(?:[^/]+/)*"
        elif text.startswith("*"):
            yield ".*" if token.start() and pattern[token.start() - 1] == "/" and (
                len(text) > 1 and token.end() == len(pattern)
            ) else "[^/]*"
        elif text == "?":
            yield "[^/]"
        elif text.startswith("[") and len(text) > 1:
            body = text[1:-1]
            body = "^" + body[1:] if body.startswith("!") else body
            yield "(?!/)[" + body.replace("\\", "\\\\") + "]"
        else:
            yield re.escape(text)


def read_rules(file):
    try:
        with file.open(encoding="utf-8", errors="surrogateescape") as stream:
            for line in stream:
                line = re.sub(r"(?<!\\) +$", "", line.rstrip("\r\n"))
                if not line or line.startswith("#"):
                    continue
                negative = line.startswith("!")
                pattern = line[1:] if negative else line
                directory = pattern.endswith("/")
                pattern = pattern[:-1] if directory else pattern
                if not pattern:
                    continue
                anchored = "/" in pattern
                try:
                    regex = re.compile("".join(component_pattern(pattern.removeprefix("/"))))
                except re.error:
                    continue
                yield regex, anchored, directory, negative
    except FileNotFoundError:
        pass


def run_jj(*args):
    return subprocess.run(["jj", *args], cwd=Path.cwd(), text=True, capture_output=True)


def global_excludes(git_root):
    """Resolve the last core.excludesFile in the standard config layers."""
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    configured = xdg / "git" / "ignore"
    layers = [xdg / "git" / "config", Path.home() / ".gitconfig"]
    if git_root is not None:
        layers.append(git_root / "config")
    for file in layers:
        section = ""
        try:
            for line in file.read_text(encoding="utf-8").splitlines():
                text = line.strip()
                if text.startswith("["):
                    section = text.partition("]")[0][1:].lower()
                elif section == "core":
                    name, sep, value = text.partition("=")
                    if sep and name.strip().lower() == "excludesfile" and value.strip():
                        configured = Path(value.strip().strip('"')).expanduser()
        except FileNotFoundError:
            pass
    return configured


def is_ignored(path):
    target = path.rstrip("/")
    parts = target.split("/")
    tracked = run_jj("file", "list", "--ignore-working-copy", "-T", 'path ++ "\\n"', "--", target)
    if tracked.returncode:
        raise RuntimeError(tracked.stderr.strip())
    if tracked.stdout.strip():
        return False

    git_result = run_jj("git", "root")
    git_root = Path(git_result.stdout.strip()) if git_result.returncode == 0 else None
    if git_root is not None and (git_root / "commondir").is_file():
        git_root = (git_root / (git_root / "commondir").read_text().strip()).resolve()
    rules = [(0, rule) for rule in read_rules(global_excludes(git_root))]
    if git_root is not None:
        rules.extend((0, rule) for rule in read_rules(git_root / "info" / "exclude"))

    for index, part in enumerate(parts):
        directory = index < len(parts) - 1 or path.endswith("/")
        ignore_file = Path(*parts[:index]) / ".gitignore"
        if not ignore_file.is_symlink():
            rules.extend((index, rule) for rule in read_rules(ignore_file))
        ignored = False
        for base, (regex, anchored, needs_directory, negative) in rules:
            relative = "/".join(parts[base:index + 1]) if anchored else part
            if (directory or not needs_directory) and regex.fullmatch(relative):
                ignored = not negative
        if ignored:
            return True
    return False


if __name__ == "__main__":
    try:
        sys.exit(0 if is_ignored(sys.argv[1]) else 1)
    except (OSError, RuntimeError) as exc:
        print(f"Ignore coverage unavailable: {exc}", file=sys.stderr)
        sys.exit(2)
