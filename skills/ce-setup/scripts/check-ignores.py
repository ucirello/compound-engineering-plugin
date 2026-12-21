#!/usr/bin/env python3
"""Check setup's fixed paths without creating files or snapshotting the workspace."""

import fnmatch
import os
from pathlib import Path
import re
import subprocess
import sys


def patterns_match(pattern, parts):
    if not pattern:
        return not parts
    head, *tail = pattern
    if head == "**":
        return any(patterns_match(tail, parts[index:])
                   for index in range(len(parts) + (1 if tail else 0)))
    return bool(parts and fnmatch.fnmatchcase(parts[0], head)
                and patterns_match(tail, parts[1:]))


def read_rules(file):
    if file.is_symlink():
        return ()
    try:
        return file.read_text(encoding="utf-8", errors="surrogateescape").splitlines()
    except FileNotFoundError:
        return ()


def ignored(path, is_dir, rules):
    parts = path.split("/")
    result = False
    for raw in rules:
        line = re.sub(r"(?<!\\) +$", "", raw)
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        pattern = line[1:] if negated else line
        if pattern.endswith("/") and not is_dir:
            continue
        pattern = pattern.rstrip("/")
        anchored = "/" in pattern
        pattern = re.sub(r"\\([*?\[])", r"[\1]", pattern)
        pattern = re.sub(r"\\(.)", r"\1", pattern)
        candidate = parts if anchored else parts[-1:]
        if patterns_match(pattern.lstrip("/").split("/"), candidate):
            result = not negated
    return result


def main(root):
    # JJ evaluates the root ignore rules after the user and repository excludes.
    git_root = subprocess.run(["jj", "git", "root"], cwd=root, text=True,
                              capture_output=True, timeout=10)
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    rules = list(read_rules(config_home / "git" / "ignore"))
    if git_root.returncode == 0:
        rules.extend(read_rules(Path(git_root.stdout.rstrip("\n")) / "info" / "exclude"))
    rules.extend(read_rules(root / ".gitignore"))

    local_path = ".rocketclaw/config.local.yaml"
    tracked = subprocess.run(
        ["jj", "--ignore-working-copy", "file", "list", "-r", "@", "-T", "path",
         f'file:"{local_path}"'], cwd=root, text=True, capture_output=True,
        timeout=10, check=True,
    ).stdout.strip()
    if ignored(".rocketclaw", True, rules):
        local_ignored = True
    else:
        local_ignored = ignored(local_path, False, rules)
        nested = read_rules(root / ".rocketclaw" / ".gitignore")
        # A later negation in the nested file can override the root file.
        baseline = ["config.local.yaml"] if local_ignored else []
        local_ignored = ignored("config.local.yaml", False, [*baseline, *nested])
    print("ok" if local_ignored and not tracked else "missing",
          "ok" if ignored(".context", True, rules) else "missing",
          "ok" if ignored(".tmp", True, rules) else "missing")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
