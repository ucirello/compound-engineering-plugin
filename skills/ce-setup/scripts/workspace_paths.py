"""Workspace-local paths shared by setup's mechanical helpers."""

import configparser
import fnmatch
import os
from pathlib import Path
import re
import subprocess
import sys


def workspace_root():
    return next((str(path) for path in (Path.cwd(), *Path.cwd().parents)
                 if (path / ".jj").is_dir()), None)


def scratch_directory(repo, path):
    path = Path(path)
    scratch = Path(repo).resolve() / ".tmp"
    if (not path.is_absolute() or not path.is_relative_to(scratch)
            or not path.resolve().is_relative_to(scratch) or scratch.is_symlink()):
        raise ValueError(f"Scratch path must stay inside {scratch}: {path}")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return str(path)


def _segment_regex(pattern):
    pieces = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            i += 1
            if i == len(pattern):
                raise ValueError("incomplete ignore escape")
            pieces.append(re.escape(pattern[i]))
        elif ch == "*":
            pieces.append("[^/]*")
        elif ch == "?":
            pieces.append("[^/]")
        elif ch == "[":
            if "[:" in pattern[i + 1:]:
                raise ValueError("unsupported ignore character class")
            start = i + 1
            if pattern[start:start + 1] in ("!", "^"):
                start += 1
            end = pattern.find("]", start + int(pattern[start:start + 1] == "]"))
            if end == -1:
                raise ValueError("unclosed ignore character class")
            token = pattern[i:end + 1]
            if "\\" in token:
                raise ValueError("unsupported escape in ignore character class")
            if token.startswith("[^"):
                token = "[!" + token[2:]
            pieces.append("(?!/)" + fnmatch.translate(token).removesuffix(r"\Z").removesuffix(r"\z"))
            i = end
        else:
            pieces.append(re.escape(ch))
        i += 1
    return "".join(pieces)


def _glob(pattern):
    parts = pattern.split("/")
    result = ""
    for i, part in enumerate(parts):
        if part == "**" and i < len(parts) - 1:
            result += "(?:[^/]+/)*"
        elif part == "**" and i > 0:
            result += ".+"
        else:
            result += _segment_regex(part)
            if i < len(parts) - 1:
                result += "/"
    return re.compile(result)


def _rules(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return []
    rules = []
    for line in text.split("\n"):
        line = line.removesuffix("\r")
        while line.endswith(" "):
            before = line[:-1]
            if (len(before) - len(before.rstrip("\\"))) % 2:
                break
            line = before
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        if negated:
            line = line[1:]
        directories_only = line.endswith("/")
        if directories_only:
            line = line[:-1]
        if not line:
            continue
        anchored = "/" in line
        rules.append((_glob(line.removeprefix("/")), anchored, directories_only, negated))
    return rules


def _exclude_files(repo, git_root):
    home = Path.home()
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    config = configparser.ConfigParser(strict=False, interpolation=None, allow_no_value=True)
    global_config = os.environ.get("GIT_CONFIG_GLOBAL")
    common_file = git_root / "commondir"
    common = (git_root / common_file.read_text().strip()).resolve() if common_file.exists() else git_root
    config_paths = []
    if os.environ.get("GIT_CONFIG_NOSYSTEM", "").lower() in ("", "0", "false", "no", "off"):
        config_paths.append(Path(os.environ.get("GIT_CONFIG_SYSTEM", "/etc/gitconfig")))
    config_paths.extend([Path(global_config)] if global_config else [xdg / "git/config", home / ".gitconfig"])
    config_paths.extend((common / "config", git_root / "config.worktree"))
    for candidate in config_paths:
        try:
            with candidate.open(encoding="utf-8-sig") as fh:
                config.read_file(fh)
        except FileNotFoundError:
            continue
    if any(section.lower().startswith("include") for section in config.sections()):
        raise ValueError("ignore settings in Git config includes were not resolved")
    if os.environ.get("GIT_CONFIG_COUNT", "0") != "0" or os.environ.get("GIT_CONFIG_PARAMETERS"):
        raise ValueError("ignore settings in Git configuration overrides were not resolved")
    core = next((section for section in config.sections() if section.lower() == "core"), "core")
    custom = config.get(core, "excludesfile", fallback="").strip()
    if custom.startswith('"') and custom.endswith('"'):
        custom = custom[1:-1]
    if "\\" in custom or custom.startswith("%("):
        raise ValueError("unsupported configured excludes path")
    yield (repo / Path(custom).expanduser()) if custom else xdg / "git/ignore"
    if (repo / ".git").exists():
        yield common / "info/exclude"


def ignore_status(repo, path):
    """Apply ignore precedence without creating probe files or changing JJ state."""
    repo = Path(repo)
    directory = path.endswith("/")
    components = path.rstrip("/").split("/")
    if any(part in ("", ".", "..") for part in components):
        raise ValueError("ignore path must be relative to the workspace")

    def jj(*args):
        return subprocess.run(["jj", "--ignore-working-copy", *args], cwd=repo,
                              capture_output=True, text=True, check=True, timeout=10).stdout.strip()

    if jj("file", "list", "-T", 'path ++ "\n"', "--", path.rstrip("/")):
        return 3
    backend = jj("git", "root")
    if not backend:
        raise ValueError("JJ did not report a Git backend")
    git_root = (repo / backend).resolve()
    filters = [(0, _rules(base)) for base in _exclude_files(repo, git_root)]
    for index, _ in enumerate(components):
        parent = repo.joinpath(*components[:index])
        if parent.is_symlink():
            raise ValueError("ignore path crosses a symlink")
        ignore_file = parent / ".gitignore"
        if not ignore_file.is_symlink():
            filters.append((index, _rules(ignore_file)))
        is_directory = directory or index < len(components) - 1
        excluded = False
        for start, rules in filters:
            relative = "/".join(components[start:index + 1])
            for glob, anchored, directories_only, negated in rules:
                match = relative if anchored else components[index]
                if (not directories_only or is_directory) and glob.fullmatch(match):
                    excluded = not negated
        if excluded:
            # Ignore files inside an excluded directory cannot re-include children.
            return 0
    return 1


if __name__ == "__main__":
    root = workspace_root()
    if not root:
        sys.exit(2)
    if not sys.argv[1:]:
        print(root)
    elif sys.argv[1] == "ignored":
        try:
            sys.exit(ignore_status(root, sys.argv[2]))
        except (configparser.Error, OSError, subprocess.SubprocessError, ValueError):
            sys.exit(2)
