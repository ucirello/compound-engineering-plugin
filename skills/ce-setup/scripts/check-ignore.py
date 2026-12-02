#!/usr/bin/env python3
"""Ask JJ's ignore matcher in a disposable workspace without snapshotting the project."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid


def jj(cwd, *args):
    return subprocess.check_output(
        ["jj", "--no-pager", *args], cwd=cwd, text=True, timeout=10, stderr=subprocess.PIPE,
    ).strip()


def main(raw_path):
    try:
        workspace = Path(jj(None, "root")).resolve()
        path = Path(raw_path)
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise ValueError("expected a workspace-relative path")
        if jj(workspace, "--ignore-working-copy", "file", "list", "-T", r'path ++ "\n"', "--", str(path)):
            return 1
        scratch = workspace / ".tmp" / "rocketclaw"
        if scratch.resolve() != scratch:
            raise ValueError("workspace scratch path contains a symlink")
        scratch.mkdir(mode=0o700, parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix="ignore-check-", dir=scratch) as directory:
            probe = Path(directory)
            jj(probe, "git", "init", "--no-colocate")
            try:
                source_git = Path(jj(workspace, "git", "root"))
            except subprocess.CalledProcessError:
                source_git = None
            if source_git:
                exclude = source_git / "info" / "exclude"
                if exclude.is_file():
                    destination = Path(jj(probe, "git", "root")) / "info" / "exclude"
                    destination.parent.mkdir(exist_ok=True)
                    shutil.copyfile(exclude, destination)
            for parent in reversed(path.parents):
                (probe / parent).mkdir(exist_ok=True)
                ignore = workspace / parent / ".gitignore"
                if ignore.is_file() and not ignore.is_symlink():
                    shutil.copyfile(ignore, probe / parent / ".gitignore")
            marker = path
            if raw_path.endswith("/"):
                # JJ skips an ignored directory before reading its .gitignore.
                # A marker-specific negation prevents child-only rules from
                # looking like the directory itself was ignored.
                marker = path / f"ignore-check-{uuid.uuid4().hex}"
                (probe / path).mkdir()
                (probe / path / ".gitignore").write_text(f"!/{marker.name}\n", encoding="utf-8")
            (probe / marker).touch()
            found = jj(probe, "--config", 'snapshot.auto-track="all()"',
                       "file", "list", "-T", r'path ++ "\n"', "--", str(marker))
            return 1 if found else 0
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(f"Cannot check ignore rules: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
