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
import ast
import functools
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath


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
    options = ['--config=snapshot.auto-track="none()"'] if snapshot else ["--ignore-working-copy"]
    result = subprocess.run(
        ["jj", "--color=never", "--no-pager", *options, *args],
        cwd=repo_root(),
        capture_output=True,
        check=False,
    )
    # Preserve lone carriage returns in patch data. Text-mode subprocess I/O
    # would turn them into line breaks and could manufacture patch headers.
    return subprocess.CompletedProcess(
        result.args, result.returncode,
        result.stdout.decode("utf-8", "surrogateescape"),
        result.stderr.decode("utf-8", "surrogateescape"),
    )


def resolve_commit(revset: str, *, snapshot: bool = False) -> str | None:
    if not revset:
        return None
    result = jj("log", "--no-graph", "-r", revset, "-T", 'commit_id ++ "\\n"',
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
    """Discover the absolute workspace root before addressing revisions or paths."""
    result = subprocess.run(
        ["jj", "--ignore-working-copy", "workspace", "root"],
        cwd=Path.cwd(), capture_output=True, check=False
    )
    toplevel = os.fsdecode(result.stdout.rstrip(b"\r\n"))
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


DIFF_ENTRY = (
    'json(path) ++ "\\t" ++ status ++ "\\t" ++ '
    'if(status == "removed", source.executable(), target.executable()) ++ "\\t" ++ '
    'if(source.conflict() || target.conflict(), "true", "false") ++ "\\n"'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
ATTRIBUTE_PATTERN = re.compile(r'^("(?:\\.|[^"\\])*"|(?:\\.|[^ \t])+)[ \t]+(.*)$')


def attribute_glob(pattern: str) -> re.Pattern[str]:
    """Translate a gitattributes wildmatch pattern without crossing slash on `*`."""
    anchored = "/" in pattern.lstrip("/")
    if pattern.startswith("/"):
        anchored = True
        pattern = pattern[1:]
    pieces = [] if anchored else [r"(?:.*/)?"]
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "\\" and index + 1 < len(pattern):
            index += 1
            pieces.append(re.escape(pattern[index]))
        elif char == "*":
            start = index
            while index + 1 < len(pattern) and pattern[index + 1] == "*":
                index += 1
            if index > start and (start == 0 or pattern[start - 1] == "/"):
                if pattern[index + 1:index + 2] == "/":
                    pieces.append(r"(?:.*/)?")
                    index += 1
                elif index == len(pattern) - 1:
                    pieces.append(".*")
                else:
                    pieces.append("[^/]*")
            else:
                pieces.append("[^/]*")
        elif char == "?":
            pieces.append("[^/]")
        elif char == "[":
            end = pattern.find("]", index + 2)
            if end < 0:
                pieces.append(r"\[")
            else:
                characters = pattern[index + 1:end]
                if characters.startswith("!"):
                    characters = "^" + characters[1:]
                elif characters.startswith("^"):
                    characters = "\\" + characters
                pieces.append(r"(?!/)[" + characters + "]")
                index = end
        else:
            pieces.append(re.escape(char))
        index += 1
    return re.compile("".join(pieces), re.DOTALL)


def generated_attributes(base: str, changed_paths: list[str]) -> dict[str, list[tuple[re.Pattern[str], bool]]]:
    """Read only the versioned attribute rules from the exact comparison base."""
    listing = jj("file", "list", "-r", base, "-T",
                 'json(path) ++ "\\t" ++ file_type ++ "\\n"',
                 'glob:"**/.gitattributes"')
    listing.check_returncode()
    ancestors = {directory.as_posix() for path in changed_paths for directory in PurePosixPath(path).parents}
    directories: dict[str, list[tuple[re.Pattern[str], list[str]]]] = {}
    macros: dict[str, list[str]] = {}
    for entry in listing.stdout.split("\n")[:-1]:
        encoded_path, file_type = entry.split("\t")
        path = json.loads(encoded_path)
        if PurePosixPath(path).parent.as_posix() not in ancestors:
            continue
        if file_type == "conflict":
            raise ValueError(f"comparison base has conflicting attributes at {path}")
        if file_type != "file":
            continue
        content = jj("file", "show", "-r", base, "file:" + json.dumps(path, ensure_ascii=False))
        content.check_returncode()
        rules = directories.setdefault(path.rpartition("/")[0], [])
        for line in content.stdout.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = ATTRIBUTE_PATTERN.fullmatch(line)
            if match is None:
                continue
            pattern, fields = match.groups()
            if pattern.startswith('"'):
                try:
                    pattern = ast.literal_eval("b" + pattern).decode("utf-8", "surrogateescape")
                except (ValueError, SyntaxError):
                    pattern = json.loads(pattern)
            attributes = fields.split()
            if pattern.startswith("[attr]"):
                if path == ".gitattributes":
                    macros[pattern[6:]] = attributes
                continue
            if pattern.startswith("!") or pattern.endswith("/"):
                continue
            rules.append((attribute_glob(pattern), attributes))

    def value(attributes: list[str], visited: frozenset[str] = frozenset()) -> bool | None:
        for attribute in reversed(attributes):
            if attribute in {"-linguist-generated", "!linguist-generated", "linguist-generated=false"}:
                return False
            if attribute == "linguist-generated" or attribute.startswith("linguist-generated="):
                return True
            if attribute in macros and attribute not in visited:
                expanded = value(macros[attribute], visited | {attribute})
                if expanded is not None:
                    return expanded
        return None

    return {
        directory: [(pattern, marked) for pattern, attrs in rules
                    if (marked := value(attrs)) is not None]
        for directory, rules in directories.items()
    }


def is_generated(path: str, directories: dict[str, list[tuple[re.Pattern[str], bool]]]) -> bool:
    parts = path.split("/")
    # Nearest attribute file wins, then last matching rule in that file.
    for depth in range(len(parts) - 1, -1, -1):
        relative_path = "/".join(parts[depth:])
        for pattern, marked in reversed(directories.get("/".join(parts[:depth]), [])):
            if pattern.fullmatch(relative_path):
                return marked
    return False


def line_counts(patch: str) -> list[int | None]:
    """Count added plus removed lines in each zero-context JJ patch entry."""
    counts = []
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            counts.append(0)
        elif line.startswith("Binary files "):
            counts[-1] = None
        elif line.startswith("@@ "):
            match = HUNK.match(line)
            if match is None:
                raise ValueError("invalid zero-context hunk header")
            if counts[-1] is not None:
                counts[-1] += sum(int(length or "1") for length in match.groups())
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true",
                        help="use local pack configuration with an explicitly captured head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.local or args.head is None)

    if args.head is None:
        head = resolve_commit("@", snapshot=True)
    else:
        head = resolve_commit(args.head)
    base = resolve_commit(args.base)
    if base is None:
        print(json.dumps(fail_closed("invalid base endpoint", repo), sort_keys=True))
        return 0
    if head is None:
        print(json.dumps(fail_closed("invalid head endpoint", repo), sort_keys=True))
        return 0

    diff_args = ("--from", base, "--to", head)
    try:
        entries = jj("diff", *diff_args, "-T", DIFF_ENTRY)
        entries.check_returncode()
        patch = jj("diff", *diff_args, "--git", "--context", "0")
        patch.check_returncode()
        counts = line_counts(patch.stdout)
        metadata = [
            (json.loads(name), status, executable, conflict)
            for name, status, executable, conflict in
            (line.split("\t") for line in entries.stdout.split("\n")[:-1])
        ]
        if len(metadata) != len(counts):
            raise ValueError("diff metadata and patch entries disagree")
        attributes = generated_attributes(base, [name for name, *_ in metadata])
    except (subprocess.CalledProcessError, ValueError, IndexError, re.error) as exc:
        print(json.dumps(fail_closed(f"cannot determine JJ scope: {exc}", repo), sort_keys=True))
        return 0

    files: list[str] = []
    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    generated_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for (resolved_name, status, executable, conflict), total in zip(metadata, counts, strict=True):
        files.append(resolved_name)
        if status == "removed":
            deleted_files.append(resolved_name)
        if is_generated(resolved_name, attributes):
            generated_files.append(resolved_name)
            continue
        ext = PurePosixPath(resolved_name).suffix.lower()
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
    generated_files.sort()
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
        "generated_files": generated_files,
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
