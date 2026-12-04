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


def jj(*args: str, snapshot: bool = False) -> subprocess.CompletedProcess[str]:
    working_copy = ['--config=snapshot.auto-track="none()"'] if snapshot else ["--ignore-working-copy"]
    return subprocess.run(
        ["jj", "--no-pager", "--color=never", *working_copy, *args],
        cwd=repo_root(),
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def single_commit(revset: str, *, snapshot: bool = False) -> str | None:
    if not revset:
        return None
    result = jj("log", "--no-graph", "-r", revset, "-T", 'commit_id ++ "\n"', snapshot=snapshot)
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
    """Resolve the workspace before issuing commands that return repo-relative paths."""
    result = subprocess.run(
        ["jj", "--ignore-working-copy", "workspace", "root"],
        cwd=Path.cwd().resolve(), capture_output=True, check=False,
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
# Parse-only mode does no pack transport or cache work, so this bound only guards against a
# wedged interpreter; the helper is meant to be cheap and must never hang scope.
PACKS_RESOLVER_TIMEOUT = 30.0


def declared_packs() -> tuple[bool | None, int]:
    """Whether the local config declares Compound Packs, from the config alone.

    Runs the sibling resolver in `--declared-only` mode, which parses the
    `packs:` list from both config layers and shape-checks each entry with no
    transport or cache work. Its `declared` is true when any entry parsed or the block
    is malformed -- a broken declaration is still one the learnings pass must
    surface in Coverage. ``None`` means the helper could not tell (resolver
    missing, crashed, timed out, or answered without `declared`); the caller
    then falls closed to reading the config's `packs:` key itself. The second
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


ATTR_LINE = re.compile(r'^\s*("(?:[^"\\]|\\.)*"|[^ \t]+)[ \t]+(.*)$')
ATTR_MARKS = {
    "linguist-generated": True,
    "-linguist-generated": False,
    "!linguist-generated": False,
}
ATTR_ESCAPE = re.compile(rb"\\([0-7]{3}|.)")
ATTR_ESCAPED_BYTES = dict(zip(
    b"abfnrtv", (b"\a", b"\b", b"\f", b"\n", b"\r", b"\t", b"\v"),
))
WILDMATCH_TOKEN = re.compile(r"\\.|/\*{2,}$|\*{2,}/|\*+|\?|\[!?]?(?:\[:[a-z]+:\]|[^]\[])+\]|.")
POSIX_CLASSES = {
    "alnum": "A-Za-z0-9", "alpha": "A-Za-z", "blank": " \t", "cntrl": r"\x00-\x1f\x7f",
    "digit": "0-9", "graph": r"\x21-\x7e", "lower": "a-z", "print": r"\x20-\x7e",
    "punct": r"\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e", "space": r"\s",
    "upper": "A-Z", "xdigit": "A-Fa-f0-9",
}


def attr_pattern(pattern: str) -> re.Pattern[str] | None:
    """Translate repository attribute wildmatch (no recursive directory matches)."""
    if pattern.startswith('"'):
        raw = pattern[1:-1].encode("utf-8", "surrogateescape")
        try:
            pattern = ATTR_ESCAPE.sub(
                lambda m: bytes([int(m[1], 8)]) if len(m[1]) == 3
                else ATTR_ESCAPED_BYTES.get(m[1][0], m[1]), raw,
            ).decode("utf-8", "surrogateescape")
        except ValueError:
            return None
    if not pattern or pattern.startswith(("!", "#")) or pattern.endswith("/"):
        return None
    regex = [] if "/" in pattern else ["(?:.*/)?"]
    pattern = pattern.removeprefix("/")
    for token in WILDMATCH_TOKEN.finditer(pattern):
        text = token[0]
        boundary = token.start() == 0 or pattern[token.start() - 1] == "/"
        if text.endswith("/") and text.startswith("**") and boundary:
            regex.append("(?:.*/)?")
        elif text.startswith("/**"):
            regex.append("/.*")
        elif text.startswith("*"):
            regex.append(".*" if len(text) > 1 and boundary and token.end() == len(pattern) else
                         "[^/]*" + ("/" if text.endswith("/") else ""))
        elif text == "?":
            regex.append("[^/]")
        elif len(text) > 1 and text.startswith("["):
            chars = text[1:-1]
            if chars.startswith("!"):
                chars = "^" + chars[1:]
            chars = re.sub(r"\[:([a-z]+):\]", lambda m: POSIX_CLASSES.get(m[1], ""), chars)
            regex.append(f"(?!/)[{chars}]")
        else:
            regex.append(re.escape(text.removeprefix("\\") if len(text) > 1 else text))
    try:
        return re.compile("".join(regex), re.DOTALL | re.ASCII)
    except re.error:
        return None  # Invalid wildmatch cannot mark a path.


def file_literal(path: str) -> str:
    return f'file:{json.dumps(path, ensure_ascii=False)}'


def generated_paths(base: str, files: list[str]) -> list[str]:
    """Apply only the root and ancestor attributes stored in the comparison base."""
    if not files:
        return []
    dirs = {parent.as_posix() for file in files for parent in Path(file).parents}
    listing = jj("file", "list", "-r", base, "-T",
                 'json({"path" => path, "type" => file_type}) ++ "\n"', 'glob:"**/.gitattributes"')
    if listing.returncode:
        raise ValueError("cannot list base .gitattributes")
    macros: dict[str, bool] = {}
    rules: dict[str, list[tuple[re.Pattern[str], bool]]] = {}
    entries = sorted((json.loads(line) for line in listing.stdout.split("\n") if line),
                     key=lambda entry: (entry["path"].count("/"), entry["path"]))
    for entry in entries:
        path = Path(entry["path"])
        directory = path.parent.as_posix()
        if directory not in dirs or entry["type"] == "symlink":
            continue  # Git does not follow attribute symlinks.
        if entry["type"] != "file":
            raise ValueError(f"cannot read base {path} ({entry['type']})")
        content = jj("file", "show", "-r", base, "--", file_literal(path.as_posix()))
        if content.returncode:
            raise ValueError(f"cannot read base {path}")
        parsed = [m.groups() for line in content.stdout.removeprefix("\ufeff").split("\n")
                  if not line.lstrip().startswith("#") and (m := ATTR_LINE.fullmatch(line))]
        if directory == ".":
            # Only the root can declare attribute macros; declarations are visible
            # throughout the file and inherited by nested attribute files.
            for pattern, attrs in parsed:
                if pattern.startswith("[attr]"):
                    name = pattern.removeprefix("[attr]")
                    mark = generated_mark(attrs, {})
                    if mark is None:
                        macros.pop(name, None)
                    else:
                        macros[name] = mark
        rules[directory] = [(compiled, mark) for pattern, attrs in parsed
                            if not pattern.startswith("[attr]")
                            and (mark := generated_mark(attrs, macros)) is not None
                            and (compiled := attr_pattern(pattern)) is not None]
    generated = []
    for file in files:
        path = Path(file)
        marked = False
        for parent in reversed(path.parents):
            relative = path.relative_to(parent).as_posix()
            for pattern, mark in rules.get(parent.as_posix(), ()):
                if pattern.fullmatch(relative):
                    marked = mark
        if marked:
            generated.append(file)
    return sorted(generated)


def generated_mark(attrs: str, macros: dict[str, bool]) -> bool | None:
    mark = None
    for token in attrs.split():
        if token.startswith("linguist-generated="):
            mark = token.split("=", 1)[1] != "false"
        elif token in ATTR_MARKS:
            mark = ATTR_MARKS[token]
        elif token in macros:
            mark = macros[token]
    return mark


DIFF_ENTRY = '''json({
    "path" => path, "status" => status, "old_type" => source.file_type(),
    "new_type" => target.file_type(), "old_exec" => source.executable(),
    "new_exec" => target.executable()
}) ++ "\\n"'''
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def range_entries(base: str, head: str) -> list[tuple[dict, int | None]]:
    """Use structured paths/types and zero-context hunk counts for the same JJ tree diff."""
    args = ("diff", "--from", base, "--to", head)
    facts = jj(*args, "-T", DIFF_ENTRY)
    patch = jj(*args, "--git", "--context", "0")
    if facts.returncode or patch.returncode:
        raise ValueError("JJ range diff failed")
    entries = [json.loads(line) for line in facts.stdout.split("\n") if line]
    totals: list[int | None] = []
    for line in patch.stdout.split("\n"):
        if line.startswith("diff --git "):
            totals.append(0)
        elif line.startswith("Binary files ") and totals:
            totals[-1] = None
        elif (hunk := HUNK.match(line)) and totals and totals[-1] is not None:
            totals[-1] += sum(int(count) if count is not None else 1 for count in hunk.groups())
    if len(entries) != len(totals):
        raise ValueError("JJ diff metadata and patch disagree")
    return list(zip(entries, totals))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local-head", action="store_true",
                        help="the explicit head is a captured local working copy")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.head is None or args.local_head)
    # Snapshot local scope before resolving any revset involving the working copy.
    head = single_commit(args.head if args.head is not None else "@", snapshot=args.head is None)
    if head is None:
        print(json.dumps(fail_closed("invalid head endpoint", repo), sort_keys=True))
        return 0
    base = single_commit(args.base)
    if base is None:
        print(json.dumps(fail_closed("invalid base endpoint", repo), sort_keys=True))
        return 0

    try:
        entries = range_entries(base, head)
        files = sorted(entry["path"] for entry, _ in entries)
        generated_files = generated_paths(base, files)
    except (OSError, ValueError) as exc:
        print(json.dumps(fail_closed(str(exc), repo), sort_keys=True))
        return 0

    generated = set(generated_files)
    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for entry, total in entries:
        path = entry["path"]
        deleted = entry["status"] == "removed"
        if deleted:
            deleted_files.append(path)
        if path in generated:
            continue
        if total == 0 and entry["new_type"] == "file":
            # A mode-only change or exact rename has no patch body even for binaries.
            file = jj("file", "show", "-r", head, "--", file_literal(path))
            if file.returncode or b"\0" in file.stdout.encode("utf-8", "surrogateescape")[:8000]:
                total = None
        if total is None or "conflict" in (entry["old_type"], entry["new_type"]):
            uncounted += 1
            continue
        ext = Path(path).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or entry["old_exec" if deleted else "new_exec"]
        is_test = bool(TEST_PATTERN.search(path))
        changed_lines += total
        if deleted:
            if is_exec and not is_test:
                deleted_exec_nontest_lines += total
        elif is_exec:
            executable_lines += total
            if not is_test:
                executable_nontest_lines += total
        elif not is_test:
            unclassified_lines[ext] = unclassified_lines.get(ext, 0) + total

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
        "generated_files": generated_files,
        "signals": signals,
        "hard_block_classes": hard_block_classes,
        "hard_block_full": bool(hard_block_classes) or band != "small",
        "silent_pass_classes": silent_pass_classes,
        "size_band": band,
        "deleted_files": deleted_files,
        "deleted_exec_nontest_lines": deleted_exec_nontest_lines,
        "deleted_band": deleted_band_for([path for path in deleted_files if path not in generated],
                                        deleted_exec_nontest_lines),
        "test_files_changed": any(TEST_PATTERN.search(file) for file in files),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in files),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
