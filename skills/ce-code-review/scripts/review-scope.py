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
import codecs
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


def jj(*args: str, snapshot: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["jj", "--no-pager", "--color=never",
         *([] if snapshot else ["--ignore-working-copy"]), *args],
        cwd=repo_root(),
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def commit_id(ref: str, snapshot: bool = False) -> str | None:
    if not ref:
        return None
    result = jj("log", "--no-graph", f"-r={ref}", "-T", r'commit_id ++ "\n"',
                snapshot=snapshot)
    candidates = result.stdout.splitlines()
    if result.returncode == 0 and len(candidates) == 1:
        return candidates[0]
    return None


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
    """Find the enclosing JJ workspace from a root or a subdirectory."""
    cwd = Path.cwd()
    return next((path for path in (cwd, *cwd.parents) if (path / ".jj").is_dir()), cwd)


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


DIFF_ENTRIES = (
    r'json(path) ++ "\t" ++ status ++ "\t" ++ '
    r'if(status == "removed", source.executable(), target.executable()) ++ "\t" ++ '
    r'(source.conflict() || target.conflict()) ++ "\n"'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def patch_counts(patch: str) -> list[int | None]:
    """Count context-free native hunks; keep binary entries explicitly unknown."""
    counts: list[int | None] = []
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            counts.append(0)
        elif line.startswith("Binary files ") and counts:
            counts[-1] = None
        elif line.startswith("@@ ") and counts:
            match = HUNK.match(line)
            if not match or counts[-1] is None:
                raise ValueError("unrecognized patch hunk")
            counts[-1] += sum(int(length or "1") for length in match.groups())
    return counts


def attribute_pattern(pattern: str) -> re.Pattern[str] | None:
    """Translate a gitattributes path pattern (not directory-recursive)."""
    if not pattern or pattern.startswith("!") or pattern.endswith("/"):
        return None
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    tokens = re.finditer(r"\\.|(?:^|(?<=/))\*\*/|(?<=/)\*\*$|\*+|\?|\[[^]]+\]|.", pattern)
    regex = []
    for token in tokens:
        value = token.group()
        if value == "**/":
            regex.append("(?:[^/]+/)*")
        elif value == "**" and token.end() == len(pattern) and pattern.endswith("/**"):
            regex.append(".*")
        elif value.startswith("*"):
            regex.append("[^/]*")
        elif value == "?":
            regex.append("[^/]")
        elif value.startswith("[") and len(value) > 1:
            body = value[1:-1]
            body = "^" + body[1:] if body.startswith(("!", "^")) else body
            regex.append(r"(?!/)[" + body + "]")
        else:
            regex.append(re.escape(value.removeprefix("\\") if len(value) == 2 else value))
    return re.compile(("" if anchored else "(?:.*/)?") + "".join(regex), re.DOTALL)


GENERATED_STATES = {
    "linguist-generated": True, "linguist-generated=true": True,
    "-linguist-generated": False, "!linguist-generated": False,
    "linguist-generated=false": False,
}


def generated_state(values: list[str], macros: dict[str, list[str]],
                    seen: set[str]) -> bool | None:
    """Find the rightmost assignment, expanding macros only when set bare."""
    for value in reversed(values):
        if value in GENERATED_STATES:
            return GENERATED_STATES[value]
        name = value.lstrip("-!").split("=", 1)[0]
        if name not in macros or name in seen:
            continue
        seen.add(name)
        if value == name:
            state = generated_state(macros[name], macros, seen)
            if state is not None:
                return state
    return None


def generated_paths(base: str, paths: list[str]) -> set[str]:
    """Apply base-tree attributes root first, then more-specific directories."""
    if not paths:
        return set()
    listing = jj("file", "list", "-r", base, "-T", r'file_type ++ "\t" ++ json(path) ++ "\n"',
                 'glob:"**/.gitattributes"')
    if listing.returncode:
        raise ValueError("could not list base attributes")
    entries = [line.split("\t", 1) for line in listing.stdout.split("\n") if line]
    attributes = sorted(
        ((kind, json.loads(name)) for kind, name in entries),
        key=lambda entry: entry[1].count("/"),
    )
    macros: dict[str, list[str]] = {}
    matching_rules: dict[str, list[list[str]]] = {path: [] for path in paths}
    for kind, attr in attributes:
        directory = attr.removesuffix(".gitattributes")
        applicable = [path for path in paths if path.startswith(directory)]
        if not applicable or kind == "symlink":
            continue
        if kind != "file":
            raise ValueError(f"invalid base attributes: {attr}")
        content = jj("file", "show", "-r", base, "--",
                     f"file:{json.dumps(attr, ensure_ascii=False)}")
        if content.returncode:
            raise ValueError(f"could not read base attributes: {attr}")
        rules = []
        for line in content.stdout.removeprefix("\ufeff").splitlines():
            fields = re.fullmatch(r'\s*("(?:\\.|[^"\\])*"|(?:\\.|[^\s])+)(?:\s+(.*))?', line)
            if fields and not fields[1].startswith("#"):
                pattern, values = fields[1], (fields[2] or "").split()
                if pattern.startswith("[attr]"):
                    # Only root definitions are valid, and the last definition wins
                    # even for rules earlier in this attributes file.
                    if not directory and re.fullmatch(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*", pattern[6:]):
                        macros[pattern[6:]] = values
                else:
                    rules.append((pattern, values))
        for pattern, values in rules:
            if not any(value in GENERATED_STATES or value.lstrip("-!").split("=", 1)[0] in macros
                       for value in values):
                continue
            if pattern.startswith('"'):
                quoted = pattern[1:-1].encode("utf-8", errors="surrogateescape")
                pattern = codecs.escape_decode(quoted)[0].decode("utf-8", errors="surrogateescape")
            regex = attribute_pattern(pattern)
            if regex is None:
                continue
            for path in applicable:
                if regex.fullmatch(path[len(directory):]):
                    matching_rules[path].append(values)
    marked: set[str] = set()
    for path, rules in matching_rules.items():
        seen: set[str] = set()
        for values in reversed(rules):
            state = generated_state(values, macros, seen)
            if state is not None:
                if state:
                    marked.add(path)
                break
    return marked


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true", help="use local config with an explicit head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.head is None or args.local)
    try:
        head = commit_id("@" if args.head is None else args.head, snapshot=args.head is None)
        base = commit_id(args.base)
        if base is None or head is None:
            raise ValueError("invalid base or head endpoint")
        diff_args = ("diff", "--from", base, "--to", head)
        entries = jj(*diff_args, "-T", DIFF_ENTRIES)
        patch = jj(*diff_args, "--git", "--context", "0")
        if entries.returncode or patch.returncode:
            raise ValueError("jj diff failed")
        records = [line.split("\t") for line in entries.stdout.split("\n") if line]
        paths = [json.loads(record[0]) for record in records]
        counts = patch_counts(patch.stdout)
        if len(records) != len(counts) or any(len(record) != 4 for record in records):
            raise ValueError("JJ diff inventory and patch disagree")
        generated = generated_paths(base, paths)
    except (OSError, ValueError, re.error) as error:
        print(json.dumps(fail_closed(str(error), repo), sort_keys=True))
        return 0

    files: list[str] = []
    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for resolved_name, (_, status, executable, conflict), total in zip(paths, records, counts):
        files.append(resolved_name)
        if status == "removed":
            deleted_files.append(resolved_name)
        if resolved_name in generated:
            continue
        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable == "true"
        is_test = bool(TEST_PATTERN.search(resolved_name))
        if total is None or conflict == "true":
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
        "deleted_band": deleted_band_for(
            [path for path in deleted_files if path not in generated], deleted_exec_nontest_lines
        ),
        "test_files_changed": any(TEST_PATTERN.search(file) for file in files),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in files),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
