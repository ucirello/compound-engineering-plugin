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
import fnmatch
import functools
import json
import os
import re
import subprocess
import sys
import shlex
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


def jj(*args: str) -> str:
    return subprocess.run(
        ["jj", "--ignore-working-copy", "--no-pager", "--color=never", *args],
        cwd=repo_root(), capture_output=True, encoding="utf-8",
        errors="surrogateescape", check=True,
    ).stdout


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
    """Locate the workspace before issuing repository-scoped commands."""
    for parent in (Path.cwd(), *Path.cwd().parents):
        if (parent / ".jj").is_dir():
            return parent.resolve()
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


def attribute_pattern(pattern: str) -> re.Pattern[str]:
    """Translate a .gitattributes glob relative to its containing directory."""
    if pattern.startswith("!") or pattern.endswith("/"):
        return re.compile(r"(?!)")
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    regex = "" if anchored else r"(?:.*/)?"
    for token in re.findall(r"\\.|(?:^|(?<=/))\*\*/|\*\*$|\[[^]]+\]|\*+|.", pattern):
        if token == "**/":
            regex += r"(?:.*/)?"
        elif token == "**" and regex.endswith("/"):
            regex += ".*"
        elif token.startswith("*"):
            regex += "[^/]*"
        elif token == "?":
            regex += "[^/]"
        elif token.startswith("[") and len(token) > 1:
            regex += "(?!/)" + fnmatch.translate(token)[4:-3]
        elif token.startswith("\\") and len(token) == 2:
            regex += re.escape(token[1])
        else:
            regex += re.escape(token)
    return re.compile(regex, re.S)


def generated_rules(base: str, changed_paths: set[str]) -> list[tuple[str, re.Pattern[str], bool]]:
    template = 'json(self.path()) ++ "\\t" ++ json(self.file_type()) ++ "\\n"'
    listing = jj("file", "list", "-r", base, "-T", template,
                 "--", 'root-file:.gitattributes | glob:"**/.gitattributes"')
    directories = {str(parent) for path in changed_paths for parent in Path(path).parents}
    rules = []
    attributes = [tuple(map(json.loads, line.split("\t"))) for line in listing.split("\n") if line]
    for path, file_type in sorted(attributes, key=lambda entry: entry[0].count("/")):
        directory = str(Path(path).parent)
        if directory not in directories:
            continue
        # Attribute symlinks are not followed. A conflict is unknown policy.
        if file_type == "symlink":
            continue
        if file_type != "file":
            raise ValueError(f"base {path} is not a resolved regular file")
        prefix = "" if directory == "." else directory + "/"
        for line in jj("file", "show", "-r", base, "--", f"root-file:{path}").split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            fields = shlex.split(line) if line.startswith('"') else line.split()
            for attribute in fields[1:]:
                name, _, value = attribute.partition("=")
                if name.lstrip("-!") == "linguist-generated":
                    enabled = name == "linguist-generated" and value in ("", "true")
                    rules.append((prefix, attribute_pattern(fields[0]), enabled))
    return rules


def is_generated(path: str, rules: list[tuple[str, re.Pattern[str], bool]]) -> bool:
    return next((
        enabled for prefix, pattern, enabled in reversed(rules)
        if path.startswith(prefix) and pattern.fullmatch(path[len(prefix):])
    ), False)


ENTRY_TEMPLATE = ' ++ "\\t" ++ '.join(f'json(self.{field})' for field in (
    "status()", "source().path()", "target().path()", "source().executable()",
    "target().executable()", "source().file_type()", "target().file_type()",
)) + ' ++ "\\n"'


def scope_diff(base: str, head: str):
    for endpoint in (base, head):
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", endpoint):
            raise ValueError("expected captured base and head commit IDs")
        if jj("log", "--no-graph", "-r", endpoint, "-T", "commit_id").strip() != endpoint:
            raise ValueError("invalid base or head endpoint")
    args = ("--from", base, "--to", head)
    entries = [
        tuple(map(json.loads, line.split("\t")))
        for line in jj("diff", *args, "-T", ENTRY_TEMPLATE).split("\n") if line
    ]
    patches = re.split(r"(?m)^diff --git ", jj("diff", *args, "--git", "--context", "0"))[1:]
    if len(entries) != len(patches):
        raise ValueError("JJ diff metadata and patch disagree")
    changed_paths = {old if status == "removed" else new for status, old, new, *_ in entries}
    return zip(entries, patches), generated_rules(base, changed_paths)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--remote", action="store_true")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()
    repo = repo_signals(args.docs_root, local_scope=not args.remote)
    try:
        diff, rules = scope_diff(args.base, args.head)
    except (OSError, subprocess.CalledProcessError, ValueError, re.error) as exc:
        reason = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        print(json.dumps(fail_closed(reason, repo), sort_keys=True))
        return 0

    files: list[str] = []
    classified_paths: set[str] = set()
    generated_files: list[str] = []
    executable_lines = executable_nontest_lines = changed_lines = uncounted = 0
    unclassified_lines: dict[str, int] = {}
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for (status, old, new, old_exec, new_exec, old_type, new_type), patch in diff:
        path = old if status == "removed" else new
        files.append(path)
        classified_paths.add(path)
        if status == "renamed":
            classified_paths.add(old)
        if is_generated(path, rules):
            generated_files.append(path)
            continue
        if status == "removed":
            deleted_files.append(path)
        header, marker, hunks = patch.partition("\n@@")
        if "conflict" in (old_type, new_type) or re.search(r"(?m)^Binary files .* differ$", header):
            uncounted += 1
            continue
        if status == "copied" or (not marker and new_type == "file"):
            # Copies do not remove source lines. Pure renames and mode changes
            # can omit a content hunk even when the underlying file is binary.
            try:
                content = jj("file", "show", "-r", args.head, "--", f"root-file:{new}")
            except (OSError, subprocess.CalledProcessError):
                uncounted += 1
                continue
            if "\0" in content:
                uncounted += 1
                continue
            added = 0
            if status == "copied":
                added = content.count("\n") + int(bool(content) and not content.endswith("\n"))
            removed = 0
        else:
            added = sum(line.startswith("+") for line in hunks.split("\n"))
            removed = sum(line.startswith("-") for line in hunks.split("\n"))
        changed_lines += added + removed
        for name, executable, count in ((new, new_exec, added), (old, old_exec, removed)):
            if not count:
                continue
            extension = Path(name).suffix.lower()
            is_exec = executable or extension in CODE_EXTENSIONS
            is_test = bool(TEST_PATTERN.search(name))
            if status == "removed":
                if is_exec and not is_test:
                    deleted_exec_nontest_lines += count
            elif is_exec:
                executable_lines += count
                if not is_test:
                    executable_nontest_lines += count
            elif not is_test:
                unclassified_lines[extension] = unclassified_lines.get(extension, 0) + count

    files.sort()
    deleted_files.sort()
    review_paths = sorted(classified_paths)
    signals = matching_classes(review_paths, SIGNAL_PATTERNS)
    hard_block_classes = matching_classes(review_paths, HARD_BLOCK_PATTERNS)
    silent_pass_classes = matching_classes(review_paths, SILENT_PASS_PATTERNS)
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
        "test_files_changed": any(TEST_PATTERN.search(file) for file in review_paths),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in review_paths),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
