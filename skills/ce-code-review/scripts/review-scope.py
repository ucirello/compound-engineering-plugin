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
        r"db/migrate/|schema\.(rb|sql)|(^|/)migrations?/|alembic|flyway|liquibase",
        re.I,
    ),
    "frontend": re.compile(
        r"\.(tsx|jsx|vue|svelte|css|scss|html|erb|haml)$|(^|/)components?/|stimulus|turbo",
        re.I,
    ),
    "api": re.compile(
        r"(^|/)(routes?|controllers?|api|serializers?|graphql)/|\.proto$|openapi|swagger",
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


def run_jj(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["jj", "--color=never", *args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def jj(*args: str) -> str:
    result = run_jj(repo_root(), *args)
    if result.returncode != 0:
        raise ValueError(result.stderr.strip())
    return result.stdout


def resolve_commit(ref: str) -> str:
    if not ref:
        raise ValueError("empty endpoint")
    output = jj("log", "--no-graph", "-r", ref, "-T", 'commit_id ++ "\\n"')
    commits = output.splitlines()
    if len(commits) != 1:
        raise ValueError("endpoint does not resolve to one commit")
    return commits[0]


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
    """Resolve the enclosing workspace before running repository commands."""
    cwd = Path.cwd().resolve()
    try:
        result = run_jj(cwd, "workspace", "root")
    except OSError:
        return cwd
    return Path(result.stdout.rstrip("\n")).resolve() if result.returncode == 0 else cwd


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
        "production_lines_added": None,
        "production_lines_deleted": None,
        "test_lines_added": None,
        "test_lines_deleted": None,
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


TREE_ENTRY = (
    'status ++ "\\0" ++ source.path() ++ "\\0" ++ target.path() ++ "\\0"'
    ' ++ if(if(status == "removed", source.executable(), target.executable()), "1", "0") ++ "\\0"'
    ' ++ if(source.conflict() || target.conflict(), "1", "0") ++ "\\0"'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", re.M)


def attribute_pattern(pattern: str) -> re.Pattern[str]:
    """Match Git attribute globs; ordinary wildcards never cross directories."""
    basename = "/" not in pattern.lstrip("/")
    anchored = pattern.startswith("/")
    pattern = pattern.lstrip("/")
    prefix = r"(?:.*/)?" if basename and not anchored else ""
    tokens = re.findall(r"\\.|/\*\*/|^\*\*/|/\*\*$|\[[^]]+\]|\*\*|.", pattern)
    regex = {
        "/**/": r"/(?:.*/)?", "**/": r"(?:.*/)?", "/**": r"/.*",
        "*": r"[^/]*", "**": r"[^/]*", "?": r"[^/]",
    }
    parts = []
    for token in tokens:
        if token.startswith("[") and len(token) > 2:
            group = token[1:-1]
            if group.startswith("!"):
                group = "^" + group[1:]
            parts.append(f"(?!/)[{group}]")
        else:
            parts.append(regex.get(token, re.escape(token.removeprefix("\\"))))
    return re.compile(prefix + "".join(parts))


def base_attributes(base: str) -> list[tuple[str, re.Pattern[str], bool]]:
    attrs = jj("file", "list", "-r", base, "-T", 'path ++ "\\0"',
               'glob:".gitattributes" | glob:"**/.gitattributes"')
    paths = sorted(filter(None, attrs.split("\0")), key=lambda path: (path.count("/"), path))
    rules = []
    for path in paths:
        directory = path.removesuffix(".gitattributes")
        for line in jj("file", "show", "-r", base, "--", "file:" + path).splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            fields = shlex.split(line) if line.lstrip().startswith('"') else line.split()
            if not fields:
                continue
            pattern, *attributes = fields
            if pattern.startswith(("!", "[attr]")) or pattern.endswith("/"):
                continue
            for attribute in attributes:
                if attribute in {"linguist-generated", "-linguist-generated", "!linguist-generated"} or attribute.startswith("linguist-generated="):
                    rules.append((directory, attribute_pattern(pattern), attribute in {
                        "linguist-generated", "linguist-generated=true",
                    }))
    return rules


def is_generated(path: str, rules: list[tuple[str, re.Pattern[str], bool]]) -> bool:
    for directory, pattern, marked in reversed(rules):
        if path.startswith(directory) and pattern.fullmatch(path[len(directory):]):
            return marked
    return False


def exact_diff(base: str, head: str):
    endpoints = ("--ignore-working-copy", "diff", "--from", base, "--to", head)
    fields = jj(*endpoints, "-T", TREE_ENTRY).split("\0")
    patch = jj(*endpoints, "--git", "--context", "0")
    sections = re.split(r"^diff --git ", patch, flags=re.M)
    if fields[-1] or sections[0] or len(fields) - 1 != 5 * (len(sections) - 1):
        raise ValueError("patch and tree entries do not correspond")
    return zip(
        zip(fields[0:-1:5], fields[1::5], fields[2::5], fields[3::5], fields[4::5]),
        sections[1:],
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.head is None)

    try:
        base = resolve_commit(args.base)
    except (ValueError, OSError):
        print(json.dumps(fail_closed("invalid base endpoint", repo), sort_keys=True))
        return 0
    try:
        head = resolve_commit(args.head if args.head is not None else "@")
    except (ValueError, OSError):
        print(json.dumps(fail_closed("invalid head endpoint", repo), sort_keys=True))
        return 0

    try:
        rules = base_attributes(base)
        entries = exact_diff(base, head)
    except (ValueError, OSError, re.error) as err:
        print(json.dumps(fail_closed(f"JJ scope unavailable: {err}", repo), sort_keys=True))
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
    production_added = production_deleted = test_added = test_deleted = 0
    counted_deletions = []
    for (status, source, target, executable, conflict), patch in entries:
        resolved_name = source if status == "removed" else target
        files.append(resolved_name)
        if status == "removed":
            deleted_files.append(resolved_name)
        if is_generated(resolved_name, rules):
            generated_files.append(resolved_name)
            continue
        if conflict == "1" or re.search(r"^Binary files .* differ$", patch, re.M):
            uncounted += 1
            continue
        added = deleted = 0
        for removed_count, added_count in HUNK.findall(patch):
            added += int(added_count or "1")
            deleted += int(removed_count or "1")

        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable == "1"
        is_test = bool(TEST_PATTERN.search(resolved_name))
        total = added + deleted
        changed_lines += total
        if is_exec:
            if is_test:
                test_added += added
                test_deleted += deleted
            else:
                production_added += added
                production_deleted += deleted
        if status == "removed":
            counted_deletions.append(resolved_name)
            if is_exec and not is_test:
                deleted_exec_nontest_lines += deleted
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
        "production_lines_added": production_added,
        "production_lines_deleted": production_deleted,
        "test_lines_added": test_added,
        "test_lines_deleted": test_deleted,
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
        "deleted_band": deleted_band_for(counted_deletions, deleted_exec_nontest_lines),
        "test_files_changed": any(TEST_PATTERN.search(file) for file in files),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in files),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
