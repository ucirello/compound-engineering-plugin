#!/usr/bin/env python3
"""Probe JJ ignore rules in a disposable repository without snapshotting the project."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def jj(root, *args):
    return subprocess.run(["jj", "--no-pager", "--color=never", *args], cwd=root,
                          capture_output=True, text=True, check=True, timeout=15).stdout.strip()


def check(root):
    scratch = root / ".tmp"
    if str(root) != jj(root, "workspace", "root") or scratch.is_symlink():
        raise ValueError("expected the absolute JJ workspace root and a real .tmp directory")
    tracked = jj(root, "file", "list", "--ignore-working-copy", "--",
                 ".tmp", ".rocketclaw/config.local.yaml").splitlines()
    scratch_created = not scratch.exists()
    scratch.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="rocketclaw-ignore-", dir=scratch) as tmp:
            probe = Path(tmp)
            jj(probe, "git", "init", "--colocate", ".")
            for path in (".gitignore", ".rocketclaw/.gitignore"):
                source = root / path
                if source.is_file() and not source.is_symlink():
                    target = probe / path
                    target.parent.mkdir(exist_ok=True)
                    shutil.copyfile(source, target)

            git_root = Path(jj(root, "git", "root"))
            common_file = git_root / "commondir"
            if common_file.is_file():
                git_root = (git_root / common_file.read_text().strip()).resolve()
            exclude = git_root / "info" / "exclude"
            if exclude.is_file():
                target = probe / ".git" / "info" / "exclude"
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(exclude, target)

            marker = f".tmp/{probe.name}"
            local = ".rocketclaw/config.local.yaml"
            for path in (marker, local):
                target = probe / path
                target.parent.mkdir(exist_ok=True)
                target.touch()
            visible = jj(probe, "--config", 'snapshot.auto-track="all()"', "file", "list").splitlines()
            tracked_scratch = any(path.startswith(".tmp/") or path == ".tmp" for path in tracked)
            print(".tmp\t" + ("missing" if marker in visible or tracked_scratch else "ok"))
            print(local + "\t" + ("missing" if local in visible or local in tracked else "ok"))
    finally:
        if scratch_created:
            try:
                scratch.rmdir()
            except OSError:
                pass


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]).resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Could not verify JJ ignore coverage: {error}", file=sys.stderr)
        sys.exit(1)
