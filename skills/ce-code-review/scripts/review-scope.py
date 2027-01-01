#!/usr/bin/env python3
"""Compute fail-closed, deterministic scope facts for ce-code-review.

The helper never awards lite. It reports counts, path classes, and floors
the skill's Review depth gate reads. `hard_block_full` forces the full
spine: a path class the script can name, a file it could not count, or a
change whose executable non-test lines reach the full floor. Below that
floor, size is a fact the gate reads, never a decision; the agent judges
consequence.
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path


CODE_EXTENSIONS = {
    ".rb", ".py", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".rs",
    ".java", ".swift", ".kt", ".c", ".cc", ".cpp", ".cs", ".php",
    ".ex", ".exs", ".scala",
    ".sh", ".bash", ".zsh", ".fish", ".ps1", ".pl", ".pm", ".lua", ".dart",
    ".vue", ".svelte",
}

SIGNAL_PATTERNS = {
    "migrations": re.compile(
        r"db/migrate/|schema\.(rb|sql)|/migrations?/|alembic|flyway|liquibase",
        re.I,
    ),
    "frontend": re.compile(
        r"\.(tsx|jsx|vue|svelte|css|scss|html|erb|haml)$|/components?/|stimulus|turbo",
        re.I,
    ),
    "api": re.compile(
        r"/(routes?|controllers?|api|serializers?|graphql)/|\.proto$|openapi|swagger",
        re.I,
    ),
}

# Classes the script can name from paths alone. These force full; they do not
# award lite.
HARD_BLOCK_PATTERNS = {
    "migrations": SIGNAL_PATTERNS["migrations"],
}

# Potential silent-pass guards identified by path. The agent assesses what
# they protect; these signals do not force a depth or select a reviewer.
SILENT_PASS_PATTERNS = {
    "ci": re.compile(
        r"(^|/)\.github/workflows/|(^|/)\.gitlab-ci\.yml$|(^|/)\.gitlab-ci/"
        r"|(^|/)Jenkinsfile$|(^|/)\.circleci/|(^|/)\.buildkite/",
        re.I,
    ),
}

# Executable non-test changed lines at or above this run the full spine; it
# matches the maintainability reviewer's trigger. Below it, consequence decides.
# Whole-file deletions never count toward it; their separate band is an
# inspection cue, not a depth floor.
FULL_EXEC_LINE_MIN = 200

# Conventions recognized: tests?/spec/__tests__ directories; a .test./.spec.
# suffix; a test_*.py / conftest.py Python prefix; and a case-sensitive
# Test/Tests/Spec class-file suffix (Java/C#/Scala/Swift/Kotlin), so that
# Contest.java or Manifest.cs stays production code.
TEST_PATTERN = re.compile(
    r"(^|/)(tests?|spec|__tests__)/"
    r"|(^|/)[^/]+[._-](test|spec)\.[^/]+$"
    r"|(^|/)(test_[^/]+|conftest)\.[^/]+$"
    r"|(?-i:(^|/)[^/]+(Test|Tests|Spec)\.(java|kt|scala|swift|cs)$)",
    re.I,
)
AGENT_SURFACE_PATTERN = re.compile(
    r"(^|/)(skills?|agents?|prompts?|tools?|mcp|commands?)(/|$)|SKILL\.md$|"
    r"(^|/)(AGENTS|CLAUDE|GEMINI)\.md$|\.cursor/|\.codex-plugin/|\.claude-plugin/",
    re.I,
)


def jj(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    # surrogateescape keeps paths holding non-UTF-8 bytes (Latin-1 filesystems) from crashing the decode.
    argv = ["jj", "--color=never", "--no-pager", *args]
    try:
        return subprocess.run(
            argv, cwd=cwd, capture_output=True, encoding="utf-8",
            errors="surrogateescape", check=False,
        )
    except OSError as exc:
        return subprocess.CompletedProcess(argv, 1, "", str(exc))


def resolve_commit(ref: str | None) -> str | None:
    if not ref:
        return None
    options = [] if ref == "@" else ["--ignore-working-copy"]
    result = jj(*options, "log", "--no-graph", "-r", ref, "-T",
                'commit_id ++ "\n"', cwd=repo_root())
    candidates = [line for line in result.stdout.splitlines() if line]
    if result.returncode != 0 or len(candidates) != 1:
        return None
    return candidates[0]


DEFAULT_DOCS_ROOT = "docs"


def normalize_docs_root(docs_root: str | None) -> str:
    """Fall back to the default root for an unset, empty, or unsubstituted value.

    The calling skill substitutes a resolved path for the ``<root>`` placeholder
    before invoking this script. If that substitution is missing — the value is
    empty, or still contains angle brackets (a literal ``<root>``) — treat it as
    unset and use the default ``docs``, which is exactly the block's unset
    behavior. This keeps the common default-config case correct even when the
    caller forgets to substitute.
    """
    if not docs_root or "<" in docs_root or ">" in docs_root:
        return DEFAULT_DOCS_ROOT
    return docs_root


@functools.lru_cache(maxsize=None)
def repo_root() -> Path:
    """Resolve repo-relative paths from the absolute JJ workspace root."""
    result = jj("root", cwd=Path.cwd())
    toplevel = result.stdout.rstrip("\n")
    if result.returncode == 0 and toplevel:
        return Path(toplevel).resolve()
    return Path.cwd().resolve()


def has_learnings_corpus(docs_root: str | None) -> bool:
    """Whether a `<docs_root>/solutions` learnings corpus exists.

    docs_root is the artifact root resolved by the calling skill (default
    ``docs``). Guard it the way the skill-prose rule does: normalize an
    unset/placeholder value to the default, and treat a value that is absolute
    or escapes the repository as absent rather than probing an out-of-repo path.
    """
    docs_root = normalize_docs_root(docs_root)
    if os.path.isabs(docs_root):
        return False
    repo = repo_root()
    candidate = (repo / docs_root / "solutions").resolve()
    if repo not in candidate.parents and candidate != repo:
        return False
    return candidate.is_dir()


PACKS_RESOLVER = Path(__file__).resolve().parent / "packs-resolve.py"
# Parse-only mode does no transport or cache work, so this bound only guards against a
# wedged interpreter; the helper is meant to be cheap and must never hang scope.
PACKS_RESOLVER_TIMEOUT = 30.0


def declared_packs() -> tuple[bool | None, int]:
    """Whether the local `compound.yaml` declares RocketClaw Packs, from that file alone.

    Runs the sibling resolver in `--declared-only` mode, which parses the
    `uses:` list from the root `compound.yaml` and shape-checks each entry with no
    transport or cache work. Its `declared` is true when any entry parsed or the block
    is malformed -- a broken declaration is still one the learnings pass must
    surface in Coverage. ``None`` means the helper could not tell (resolver
    missing, crashed, timed out, or answered without `declared`); the caller
    then falls closed to reading that file's `uses:` key itself. The second
    value keeps the `pack_roots` output slot and is always 0: nothing resolves
    here.
    """
    if not PACKS_RESOLVER.is_file():
        return None, 0
    try:
        proc = subprocess.run(
            [sys.executable, str(PACKS_RESOLVER), "--declared-only"],
            capture_output=True,
            text=True,
            check=False,
            cwd=repo_root(),
            timeout=PACKS_RESOLVER_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, 0
    if proc.returncode != 0:
        return None, 0
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return None, 0
    declared = data.get("declared") if isinstance(data, dict) else None
    if not isinstance(declared, bool):
        return None, 0
    return declared, 0


def repo_signals(docs_root: str | None, local_scope: bool) -> dict[str, object]:
    """Facts about the repo, not the diff: present in every result shape.

    `declared_packs` describes the local checkout's config, which is not the
    reviewed tree's config in remote scope, so it is evaluated only when
    `local_scope` is true and reported as ``None`` otherwise.
    """
    learnings_corpus = has_learnings_corpus(docs_root)
    declared, pack_roots = declared_packs() if local_scope else (None, 0)
    return {
        "has_learnings_corpus": learnings_corpus,
        "declared_packs": declared,
        "pack_roots": pack_roots,
    }


def fail_closed(reason: str, signals: dict[str, object]) -> dict[str, object]:
    return {
        "status": "unknown",
        "reason": reason,
        "exec_lines": None,
        "exec_nontest_lines": None,
        "unclassified_lines": {},
        "changed_lines": None,
        "uncounted_files": 1,
        "changed_files": [],
        "generated_files": [],
        "signals": [],
        "hard_block_classes": ["unknown-scope"],
        "hard_block_full": True,
        "silent_pass_classes": [],
        "size_band": "unknown",
        "deleted_files": [],
        "deleted_exec_nontest_lines": None,
        "deleted_band": "unknown",
        "test_files_changed": False,
        "agent_surface": False,
        **signals,
    }


def size_band_for(exec_nontest_lines: int | None) -> str:
    """Band the executable non-test lines: `large` is a full-spine floor.

    Sources the extension list cannot name are not banded; they are reported
    in `unclassified_lines` for the gate's consequence judgment.
    """
    if exec_nontest_lines is None:
        return "unknown"
    if exec_nontest_lines >= FULL_EXEC_LINE_MIN:
        return "large"
    return "small"


def deleted_band_for(deleted_files: list[str], deleted_exec_nontest_lines: int) -> str:
    if not deleted_files:
        return "none"
    if deleted_exec_nontest_lines >= FULL_EXEC_LINE_MIN:
        return "large"
    return "small"


def matching_classes(
    files: list[str], patterns: dict[str, re.Pattern[str]]
) -> list[str]:
    return [
        name
        for name, pattern in patterns.items()
        if any(pattern.search(file) for file in files)
    ]


ATTR_TOKEN = r"linguist-generated"
WILDCARD = re.compile(r"\*\*/|/\*\*|\*+|\?|\[(?:!|\^)?\]?[^\]]+\]")


def attribute_pattern(pattern: str) -> re.Pattern[str]:
    """Translate the path wildcards used by the base's attributes rules."""
    prefix = "" if "/" in pattern else r"(?:.*/)?"
    pattern = pattern.lstrip("/")
    pieces = [prefix]
    start = 0
    for match in WILDCARD.finditer(pattern):
        pieces.append(re.escape(pattern[start:match.start()]))
        wildcard = match[0]
        if wildcard == "**/" and (match.start() == 0 or pattern[match.start() - 1] == "/"):
            pieces.append(r"(?:.*/)?")
        elif wildcard == "/**" and (match.end() == len(pattern) or pattern[match.end()] == "/"):
            if match.end() == len(pattern):
                pieces.append(r"/.*")
            else:
                pieces.append(r"(?:/[^/]+)*")
        elif wildcard == "?":
            pieces.append(r"[^/]")
        elif wildcard.startswith("["):
            members = wildcard[1:-1]
            if members.startswith("!"):
                members = "^" + members[1:]
            pieces.append(r"(?!/)[" + members + "]")
        else:
            pieces.append(r"[^/]*")
        start = match.end()
    pieces.append(re.escape(pattern[start:]))
    return re.compile("".join(pieces))


def generated_rules(
    base: str, changed_paths: list[str]
) -> dict[str, list[tuple[re.Pattern[str], bool]]]:
    applicable = {""}
    for path in changed_paths:
        directory = path.rpartition("/")[0]
        while directory and directory not in applicable:
            applicable.add(directory)
            directory = directory.rpartition("/")[0]
    files = jj("--ignore-working-copy", "file", "list", "-r", base,
               "-T", 'json(path) ++ "\\t" ++ file_type ++ "\\n"',
               'file:".gitattributes" | glob:"**/.gitattributes"',
               cwd=repo_root())
    if files.returncode:
        raise ValueError("could not list base .gitattributes files")
    rules_by_directory = {}
    for row in files.stdout.rstrip("\n").split("\n") if files.stdout else []:
        encoded_path, file_type = row.split("\t")
        path = json.loads(encoded_path)
        directory = path.rpartition("/")[0]
        if directory not in applicable:
            continue
        if file_type == "conflict":
            raise ValueError(f"base {path} has an unresolved conflict")
        if file_type != "file":
            continue
        attributes = jj("--ignore-working-copy", "file", "show", "-r", base,
                        "--", f"file:{encoded_path}", cwd=repo_root())
        if attributes.returncode:
            raise ValueError(f"could not read base {path}")
        rules = []
        for line in attributes.stdout.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            pattern, *settings = shlex.split(line, comments=False) or ("",)
            if not pattern or pattern.startswith(("!", "[attr]")) or pattern.endswith("/"):
                continue
            for setting in settings:
                if setting in (ATTR_TOKEN, f"-{ATTR_TOKEN}", f"!{ATTR_TOKEN}") or setting.startswith(f"{ATTR_TOKEN}="):
                    enabled = setting in (ATTR_TOKEN, f"{ATTR_TOKEN}=true")
                    rules.append((attribute_pattern(pattern), enabled))
        rules_by_directory[directory] = rules
    return rules_by_directory


def is_generated(path: str, rules_by_directory: dict[str, list[tuple[re.Pattern[str], bool]]]) -> bool:
    directory, _, relative_path = path.rpartition("/")
    while True:
        for pattern, marked in reversed(rules_by_directory.get(directory, ())):
            if pattern.fullmatch(relative_path):
                return marked
        if not directory:
            return False
        directory, _, component = directory.rpartition("/")
        relative_path = f"{component}/{relative_path}"


DIFF_ENTRY = (
    'json(path) ++ "\\t" ++ status ++ "\\t" ++ json(source.executable()) ++ "\\t" ++ '
    'json(target.executable()) ++ "\\t" ++ json(source.conflict() || target.conflict()) ++ "\\t" ++ '
    'json(source.file_type() == "git-submodule" || target.file_type() == "git-submodule") ++ "\\n"'
)


def changed_entries(base: str, head: str):
    args = ("--ignore-working-copy", "diff", "--from", base, "--to", head)
    entries = jj(*args, "-T", DIFF_ENTRY, cwd=repo_root())
    patch = jj(*args, "--git", "--context", "0", cwd=repo_root())
    if entries.returncode or patch.returncode:
        raise ValueError("JJ diff failed")
    # Both formatters traverse the same diff entries in the same order. Ignore
    # the path headers: template paths handle spaces, tabs and rename destinations.
    sections = re.split(r"(?m)^diff --git ", patch.stdout)[1:]
    rows = entries.stdout.rstrip("\n").split("\n") if entries.stdout else []
    if len(sections) != len(rows):
        raise ValueError("JJ diff metadata and patch disagree")
    for row, section in zip(rows, sections):
        path, status, old_exec, new_exec, conflict, submodule = row.split("\t")
        header, _, hunks = section.partition("\n@@ ")
        binary = bool(re.search(r"(?m)^Binary files ", header))
        count = None if binary or conflict == "true" or submodule == "true" else sum(
            line.startswith(("+", "-")) for line in hunks.split("\n")[1:]
        )
        yield json.loads(path), status, old_exec == "true", new_exec == "true", count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local-head", action="store_true",
                        help="the explicit head is a pinned snapshot of this workspace")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.head is None or args.local_head)

    base = resolve_commit(args.base)
    if not base:
        print(json.dumps(fail_closed("invalid base endpoint", repo), sort_keys=True))
        return 0
    head = resolve_commit("@" if args.head is None else args.head)
    if not head:
        print(json.dumps(fail_closed("invalid head endpoint", repo), sort_keys=True))
        return 0
    try:
        entries = list(changed_entries(base, head))
        rules = generated_rules(base, [entry[0] for entry in entries])
    except (ValueError, re.error) as exc:
        print(json.dumps(fail_closed(str(exc), repo), sort_keys=True))
        return 0

    files: list[str] = []
    generated_files: list[str] = []
    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for path, status, old_exec, new_exec, total in entries:
        if is_generated(path, rules):
            generated_files.append(path)
            continue
        files.append(path)
        removed = status == "removed"
        ext = Path(path).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or (old_exec if removed else new_exec)
        is_test = bool(TEST_PATTERN.search(path))
        if removed:
            deleted_files.append(path)
        if total is None:
            uncounted += 1
            continue
        changed_lines += total
        if removed:
            if is_exec and not is_test:
                deleted_exec_nontest_lines += total
            continue
        if is_exec:
            executable_lines += total
            if not is_test:
                executable_nontest_lines += total
        elif not is_test:
            unclassified_lines[ext] = unclassified_lines.get(ext, 0) + total

    files.sort()
    deleted_files.sort()
    signals = matching_classes(files, SIGNAL_PATTERNS)
    hard_block_classes = matching_classes(files, HARD_BLOCK_PATTERNS)
    silent_pass_classes = matching_classes(files, SILENT_PASS_PATTERNS)
    if uncounted:
        hard_block_classes.append("uncounted")
    band = size_band_for(executable_nontest_lines)

    result = {
        "status": "complete",
        "reason": None,
        "exec_lines": executable_lines,
        "exec_nontest_lines": executable_nontest_lines,
        "unclassified_lines": unclassified_lines,
        "changed_lines": changed_lines,
        "uncounted_files": uncounted,
        "changed_files": files,
        "generated_files": sorted(generated_files),
        "signals": signals,
        "hard_block_classes": hard_block_classes,
        "hard_block_full": bool(hard_block_classes) or band != "small",
        "silent_pass_classes": silent_pass_classes,
        "size_band": band,
        "deleted_files": deleted_files,
        "deleted_exec_nontest_lines": deleted_exec_nontest_lines,
        "deleted_band": deleted_band_for(deleted_files, deleted_exec_nontest_lines),
        "test_files_changed": any(TEST_PATTERN.search(file) for file in files),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in files),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
