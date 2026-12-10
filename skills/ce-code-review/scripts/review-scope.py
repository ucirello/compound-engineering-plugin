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


def jj(*args: str) -> str:
    return subprocess.run(
        ["jj", "--color=never", "--no-pager", *args],
        cwd=repo_root(),
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=True,
    ).stdout


def resolve_commit(ref: str) -> str:
    if ref:
        result = jj("log", "--no-graph", "--revisions", ref, "-T", 'commit_id ++ "\\n"')
        ids = result.splitlines()
        if len(ids) == 1:
            return ids[0]
    raise ValueError("endpoint missing or ambiguous")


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
    """Resolve repository-relative paths even when invoked from a subdirectory."""
    result = subprocess.run(
        ["jj", "workspace", "root"], capture_output=True, check=False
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
    """Whether the local RocketClaw config declares Compound Packs.

    Runs the sibling resolver in `--declared-only` mode, which parses the
    `packs:` list from both config layers and shape-checks each entry with no
    git or cache work. Its `declared` is true when any entry parsed or the block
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
        "generated_files": [],
        "changed_files": [],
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


ATTRIBUTE_LINE = re.compile(r'("(?:\\.|[^"\\])*"|(?:\\.|[^ \t])+)[ \t]+(.+)')
ATTRIBUTE_ESCAPES = dict(zip("abtnvfr", "\a\b\t\n\v\f\r"))
POSIX_CLASSES = {
    "alnum": "a-zA-Z0-9", "alpha": "a-zA-Z", "blank": " \\t",
    "cntrl": r"\x00-\x1f\x7f", "digit": "0-9", "graph": "!-~", "lower": "a-z",
    "print": " -~", "punct": r"!-/:-@\[-`{-~", "space": r"\t-\r ",
    "upper": "A-Z", "xdigit": "0-9a-fA-F",
}
AttributeRule = tuple[re.Pattern[str], bool, bool]


def attribute_pattern(pattern: str) -> re.Pattern[str]:
    """Translate an attributes wildmatch pattern; ordinary stars cannot cross '/'."""
    pieces = []
    while pattern:
        match = re.match(r"^(\\.|\*+|\?|"
                         r"\[[!^]?\]?(?:\[:[a-z]+:\]|\\.|[^\\\]])+\]|.)",
                         pattern, re.S)
        token = match[0]
        pattern = pattern[len(token):]
        if token.startswith("\\"):
            pieces.append(re.escape(token[1:] or token))
        elif token == "**" and pattern.startswith("/") and (not pieces or pieces[-1] == "/"):
            pieces.append("(?:.*/)?")
            pattern = pattern[1:]
        elif token.startswith("*"):
            pieces.append(".*" if len(token) >= 2 and not pattern
                          and pieces and pieces[-1] == "/" else "[^/]*")
        elif token == "?":
            pieces.append("[^/]")
        elif token.startswith("[") and len(token) > 1:
            content = token[1:-1]
            negate = content.startswith(("!", "^"))
            if negate:
                content = content[1:]
            content = re.sub(r"\\(.)|\[:([a-z]+):\]|\[",
                             lambda m: re.escape(m[1]) if m[1] is not None else
                             POSIX_CLASSES.get(m[2], r"\["),
                             content)
            pieces.append("(?!/)[" + ("^" if negate else "") + content + "]")
        else:
            pieces.append(re.escape(token))
    return re.compile("".join(pieces), re.S)


def generated_assignment(attributes: list[str], macros: dict[str, list[str]],
                         active: frozenset[str] = frozenset()) -> bool | None:
    for name in reversed(attributes):
        if name in {"-linguist-generated", "!linguist-generated", "linguist-generated=false"}:
            return False
        if name == "linguist-generated" or name.startswith("linguist-generated="):
            return True
        if name in macros and name not in active:
            assignment = generated_assignment(macros[name], macros, active | {name})
            if assignment is not None:
                return assignment
    return None


def read_attributes(base: str, paths: list[str]) -> dict[str, list[AttributeRule]]:
    candidates = sorted({
        str(directory / ".gitattributes")
        for path in paths for directory in Path(path).parents
    })
    if not candidates:
        return {}
    fileset = " | ".join("root-file:" + json.dumps(path, ensure_ascii=False)
                         for path in candidates)
    existing = jj("--ignore-working-copy", "file", "list", "-r", base,
                  "-T", 'path ++ "\\0" ++ file_type ++ "\\0"', fileset)
    fields = existing.split("\0")[:-1]
    parsed = {}
    macros = {}
    for path, file_type in zip(fields[::2], fields[1::2]):
        if file_type == "symlink":
            continue
        if file_type != "file":
            raise ValueError("comparison-base attributes are unresolved")
        text = jj("--ignore-working-copy", "file", "show", "-r", base,
                  "root-file:" + json.dumps(path, ensure_ascii=False))
        directory = str(Path(path).parent)
        parsed[directory] = []
        for line in text.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = ATTRIBUTE_LINE.fullmatch(line)
            if not match:
                continue
            pattern, attributes = match.groups()
            if pattern.startswith('"'):
                raw = pattern[1:-1].encode("utf-8", "surrogateescape")
                raw = re.sub(
                    rb"\\([0-7]{3}|.)",
                    lambda m: bytes([int(m[1], 8) & 255]) if len(m[1]) == 3
                    else ATTRIBUTE_ESCAPES.get(m[1].decode("ascii", "replace"), "")
                    .encode("ascii") or m[1],
                    raw,
                )
                pattern = raw.decode("utf-8", "surrogateescape")
            if pattern.startswith("[attr]"):
                if directory == ".":
                    macros[pattern.removeprefix("[attr]")] = attributes.split()
                continue
            if pattern.startswith("!") or pattern.endswith("/"):
                continue
            parsed[directory].append((pattern, attributes.split()))
    rules: dict[str, list[AttributeRule]] = {}
    for directory, entries in parsed.items():
        rules[directory] = []
        for pattern, attributes in entries:
            mark = generated_assignment(attributes, macros)
            if mark is not None:
                rules[directory].append((attribute_pattern(pattern.removeprefix("/")),
                                         "/" in pattern, mark))
    return rules


def is_generated(path: str, rules: dict[str, list[AttributeRule]]) -> bool:
    entry = Path(path)
    generated = False
    for directory in reversed(entry.parents):
        relative = str(entry.relative_to(directory))
        for pattern, anchored, mark in rules.get(str(directory), []):
            if pattern.fullmatch(relative if anchored else entry.name):
                generated = mark
    return generated


TREE_DIFF = ('path ++ "\\0" ++ source.path() ++ "\\0" ++ status ++ "\\0" ++ '
             'if(if(status == "removed", source.executable(), target.executable()), "x", "-") ++ '
             'if(source.conflict() || target.conflict(), "c", "-") ++ "\\0"')


def diff_entries(base: str, head: str) -> list[tuple[str, str, str, int | None]]:
    args = ("--ignore-working-copy", "diff", "--from", base, "--to", head)
    metadata = jj(*args, "-T", TREE_DIFF).split("\0")[:-1]
    patch = jj(*args, "--git", "--context", "0", "--config", "diff.git.show-path-prefix=true")
    sections = re.split(r"(?m)^diff --git ", patch)[1:]
    if len(metadata) != len(sections) * 4:
        raise ValueError("JJ patch and tree metadata disagree")
    entries = []
    for i, section in enumerate(sections):
        path, source, status, flags = metadata[i * 4:i * 4 + 4]
        section_header = f"a/{source} b/{path}\n"
        if not section.startswith(section_header):
            raise ValueError("JJ patch path and tree metadata disagree")
        body = section[len(section_header):]
        header = body.partition("\n@@ ")[0]
        if flags.endswith("c") or re.search(r"(?m)^Binary files ", header):
            count = None
        else:
            # At zero context, the hunk's old and new spans are exactly
            # the removed and added lines. An omitted span means one line.
            hunks = re.findall(r"(?m)^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", body)
            count = sum(int(old or 1) + int(new or 1) for old, new in hunks)
        entries.append((path, status, flags, count))
    return entries


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true",
                        help="use local config for an explicitly captured head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.local or args.head is None)

    try:
        base = resolve_commit(args.base)
    except (OSError, subprocess.CalledProcessError, ValueError):
        print(json.dumps(fail_closed("invalid base endpoint", repo), sort_keys=True))
        return 0
    try:
        head = resolve_commit("@" if args.head is None else args.head)
    except (OSError, subprocess.CalledProcessError, ValueError):
        print(json.dumps(fail_closed("invalid head endpoint", repo), sort_keys=True))
        return 0

    try:
        entries = diff_entries(base, head)
        attributes = read_attributes(base, [path for path, *_ in entries])
    except (OSError, subprocess.CalledProcessError, ValueError, re.error):
        print(json.dumps(fail_closed("cannot read exact JJ diff or comparison-base attributes", repo),
                         sort_keys=True))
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
    for resolved_name, status, flags, total in entries:
        files.append(resolved_name)
        generated = is_generated(resolved_name, attributes)
        if generated:
            generated_files.append(resolved_name)
        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or flags.startswith("x")
        is_test = bool(TEST_PATTERN.search(resolved_name))
        if status == "removed":
            deleted_files.append(resolved_name)
        if generated:
            continue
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
        "generated_files": sorted(generated_files),
        "changed_files": files,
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
