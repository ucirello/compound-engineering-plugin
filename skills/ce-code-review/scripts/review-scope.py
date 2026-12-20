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


def jj(
    *args: str, cwd: Path | None = None, snapshot: bool = False
) -> subprocess.CompletedProcess[str]:
    command = ["jj", "--no-pager", "--color=never"]
    if not snapshot:
        command.append("--ignore-working-copy")
    result = subprocess.run(
        [*command, *args],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    # A carriage return inside a hunk belongs to the changed line. Decode
    # without subprocess text mode's universal-newline translation.
    return subprocess.CompletedProcess(
        result.args, result.returncode,
        result.stdout.decode("utf-8", "surrogateescape"),
        result.stderr.decode("utf-8", "surrogateescape"),
    )


def resolve_commit(ref: str, *, snapshot: bool = False) -> str | None:
    if not ref:
        return None
    result = jj(
        "log", "--no-graph", "-r", ref, "-T", 'commit_id ++ "\\n"',
        cwd=repo_root(), snapshot=snapshot,
    )
    ids = result.stdout.splitlines()
    return ids[0] if result.returncode == 0 and len(ids) == 1 else None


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
    result = jj("root")
    if result.returncode:
        raise ValueError("JJ workspace root unavailable")
    return Path(result.stdout.rstrip("\n")).resolve()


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
# Parse-only mode does no git or cache work, so this bound only guards against a
# wedged interpreter; the helper is meant to be cheap and must never hang scope.
PACKS_RESOLVER_TIMEOUT = 30.0


def declared_packs() -> tuple[bool | None, int]:
    """Whether the local `compound.yaml` declares Compound Packs, from that file alone.

    Runs the sibling resolver in `--declared-only` mode, which parses the
    `uses:` list from the root `compound.yaml` and shape-checks each entry with no
    git or cache work. Its `declared` is true when any entry parsed or the block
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


DIFF_TEMPLATE = (
    'separate("\\0", status, source.path(), target.path(), '
    'if(source.executable(), "1", "0"), if(target.executable(), "1", "0"), '
    'if(source.conflict() || target.conflict(), "1", "0"), '
    'if(target.normal_value(), target.file_type(), "-")) ++ "\\0"'
)


def attribute_pattern(pattern: str) -> re.Pattern[str] | None:
    """Translate a gitattributes glob (directory patterns are not recursive)."""
    if pattern.startswith("!") or pattern.endswith("/"):
        return None
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    tokens = re.compile(r"\\.|(?:^|(?<=/))\*\*/|(?<=/)\*\*$|\*+|\?|\[[^]]+\]|.", re.DOTALL)
    pieces = []
    for match in tokens.finditer(pattern):
        token = match[0]
        if token == "**/":
            pieces.append("(?:.*/)?")
        elif token == "**" and match.end() == len(pattern) and pattern[match.start()-1:match.start()] == "/":
            pieces.append(".*")
        elif token.startswith("*"):
            pieces.append("[^/]*")
        elif token == "?":
            pieces.append("[^/]")
        elif token.startswith("[") and len(token) > 1:
            pieces.append("(?!/)[" + ("^" + token[2:] if token[1] == "!" else token[1:]))
        else:
            pieces.append(re.escape(token.removeprefix("\\") if len(token) > 1 else token))
    return re.compile(("" if anchored else "(?:.*/)?") + "".join(pieces), re.DOTALL)


def generated_paths(base: str, paths: set[str]) -> set[str]:
    listing = jj(
        "file", "list", "-r", base, "-T",
        'if(conflict, "C" ++ path ++ "\\0", if(file_type == "file", "F" ++ path ++ "\\0"))',
        'glob:"**/.gitattributes" | file:".gitattributes"', cwd=repo_root(),
    )
    if listing.returncode:
        raise ValueError("could not list base attributes")
    generated: set[str] = set()
    for entry in sorted(filter(None, listing.stdout.split("\0")), key=lambda p: p.count("/")):
        kind, attrs_path = entry[0], entry[1:]
        directory, _, _ = attrs_path.rpartition("/")
        prefix = directory + "/" if directory else ""
        candidates = {path for path in paths if path.startswith(prefix)}
        if not candidates:
            continue
        if kind == "C":
            raise ValueError(f"base attributes are conflicted: {attrs_path}")
        shown = jj(
            "file", "show", "-r", base, "file:" + json.dumps(attrs_path, ensure_ascii=False),
            cwd=repo_root(),
        )
        if shown.returncode:
            raise ValueError(f"could not read base attributes: {attrs_path}")
        for line in shown.stdout.split("\n"):
            line = line.lstrip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r'("(?:\\.|[^"\\])*"|(?:\\.|[^\s\\])+)\s+(.*)', line)
            if not match:
                continue
            raw_pattern, attrs = match.groups()
            if raw_pattern.startswith('"'):
                # Git uses C-style quoting, including octal escapes.
                raw_pattern = re.sub(
                    r"\\([0-7]{3}|.)",
                    lambda m: bytes([int(m[1], 8) & 255]).decode("utf-8", "surrogateescape") if len(m[1]) == 3 else {
                        "n": "\n", "t": "\t", "r": "\r", "\\": "\\\\",
                    }.get(m[1], m[1]),
                    raw_pattern[1:-1],
                ).encode("utf-8", "surrogateescape").decode("utf-8", "surrogateescape")
            try:
                pattern = attribute_pattern(raw_pattern)
            except re.error:
                continue
            if pattern is None:
                continue
            for attr in attrs.split():
                name, assigned, value = attr.partition("=")
                if name.lstrip("-!") != "linguist-generated":
                    continue
                for path in candidates:
                    if pattern.fullmatch(path[len(prefix):]):
                        if name == "linguist-generated" and (not assigned or value.lower() == "true"):
                            generated.add(path)
                        else:
                            generated.discard(path)
    return generated


def diff_entries(
    base: str, head: str
) -> list[tuple[str, str, str, bool, str, int | None]]:
    """Pair JJ's structured file metadata with the hunks in its patch order."""
    args = ("diff", "--from", base, "--to", head)
    metadata = jj(*args, "-T", DIFF_TEMPLATE, cwd=repo_root())
    patch = jj(*args, "--git", "--context", "0", cwd=repo_root())
    if metadata.returncode or patch.returncode:
        raise ValueError("jj diff failed")
    fields = metadata.stdout.split("\0")[:-1]
    sections = re.split(r"(?m)^diff --git ", patch.stdout)[1:]
    width = 7
    if len(fields) != len(sections) * width:
        raise ValueError("JJ file metadata and patch disagree")

    entries = []
    for index, section in enumerate(sections):
        start = index * width
        status, source, target, old_exec, new_exec, conflict, kind = fields[start:start + width]
        header, _, hunks = section.partition("\n@@")
        count = sum(line.startswith(("+", "-")) for line in hunks.split("\n"))
        if conflict == "1" or re.search(r"(?m)^(Binary files |GIT binary patch)", header):
            count = None
        executable = old_exec if status == "removed" else new_exec
        entries.append((status, source, target, executable == "1", kind, count))
    return entries


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true", help="a supplied head is the local reviewed snapshot")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope always passes --head, even with an empty endpoint. An
    # explicit --local keeps local config signals when the caller pins @.
    repo = {"has_learnings_corpus": False, "declared_packs": None, "pack_roots": 0}
    try:
        repo = repo_signals(args.docs_root, local_scope=args.head is None or args.local)
        head = resolve_commit(args.head if args.head is not None else "@", snapshot=args.head is None)
        base = resolve_commit(args.base)
        if base is None or head is None:
            raise ValueError("invalid base endpoint" if base is None else "invalid head endpoint")
        entries = diff_entries(base, head)
        paths = {source if status == "removed" else target for status, source, target, _, _, _ in entries}
        generated = generated_paths(base, paths)
    except (OSError, ValueError) as exc:
        print(json.dumps(fail_closed(str(exc), repo), sort_keys=True))
        return 0

    files: list[str] = []
    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for status, source, target, executable, kind, total in entries:
        resolved_name = source if status == "removed" else target
        files.append(resolved_name)
        if status == "removed":
            deleted_files.append(resolved_name)
        if resolved_name in generated:
            continue
        if total == 0 and kind == "file":
            # An unchanged rename or a mode-only patch may have no binary
            # header even if the file is binary.
            body = jj(
                "file", "show", "-r", head, "file:" + json.dumps(target, ensure_ascii=False),
                cwd=repo_root(),
            )
            if body.returncode or "\0" in body.stdout:
                total = None
        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable
        is_test = bool(TEST_PATTERN.search(resolved_name))
        if total is None:
            uncounted += 1
            continue
        changed_lines += total
        if status == "removed":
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
        "generated_files": sorted(generated),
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
