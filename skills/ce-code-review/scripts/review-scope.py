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


def jj(*args: str) -> subprocess.CompletedProcess[str]:
    # surrogateescape keeps paths holding non-UTF-8 bytes (Latin-1 filesystems) from crashing the decode.
    return subprocess.run(
        ["jj", "--no-pager", "--color=never", *args],
        cwd=repo_root(),
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def resolve_commit(ref: str | None, *, snapshot: bool = False) -> str | None:
    if not ref:
        return None
    flags = () if snapshot else ("--ignore-working-copy",)
    result = jj(*flags, "log", "--no-graph", "-r", ref, "-T", 'commit_id ++ "\n"')
    commits = result.stdout.splitlines()
    return commits[0] if result.returncode == 0 and len(commits) == 1 else None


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
    """Find the enclosing workspace before invoking JJ from its absolute root."""
    cwd = Path.cwd().resolve()
    return next((p for p in (cwd, *cwd.parents) if (p / ".jj").is_dir()), cwd)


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
    'json({"path" => path, "status" => status, '
    '"conflict" => source.conflict() || target.conflict(), '
    '"target_file" => target.file_type() == "file", '
    '"executable" => if(status == "removed", source.executable(), target.executable())}) ++ "\\n"'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
ATTR_LINE = re.compile(r'^("(?:\\.|[^"\\])*"|(?:\\.|[^\s\\])+)\s+(.+)$')
POSIX_CLASSES = {
    "alnum": r"A-Za-z0-9",
    "alpha": r"A-Za-z",
    "blank": r" \t",
    "cntrl": r"\x00-\x1f\x7f",
    "digit": r"0-9",
    "graph": r"\x21-\x7e",
    "lower": r"a-z",
    "print": r"\x20-\x7e",
    "punct": r"\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e",
    "space": r" \t-\r",
    "upper": r"A-Z",
    "xdigit": r"A-Fa-f0-9",
}
POSIX_CLASS = re.compile(r"\\(.)|\[:([a-z]+):\]")
WILDMATCH_TOKEN = re.compile(
    r"\\.|(?<![^/])\*\*/|(?<=/)\*\*$|\*+|\?|"
    r"\[(?:!|\^)?\]?(?:\\.|\[:[a-z]+:\]|[^\]])+\]|.",
)


def class_member(match: re.Match[str]) -> str:
    if match[1] is not None:
        return re.escape(match[1])
    if match[2] not in POSIX_CLASSES:
        raise ValueError(f"unknown POSIX wildcard class: {match[2]}")
    return POSIX_CLASSES[match[2]]


def attribute_pattern(pattern: str) -> re.Pattern[str] | None:
    """Translate an attributes wildcard; bare names match at any depth."""
    if pattern.startswith("!") or pattern.endswith("/"):
        return None
    prefix = r"(?:.*/)?" if "/" not in pattern else ""
    parts = [prefix]
    for token in WILDMATCH_TOKEN.findall(pattern.lstrip("/")):
        if token == "**/":
            parts.append(r"(?:.*/)?")
        elif token == "**":
            parts.append(r".*" if pattern.endswith("/**") else r"[^/]*")
        elif token.startswith("*"):
            parts.append(r"[^/]*")
        elif token == "?":
            parts.append(r"[^/]")
        elif token.startswith("[") and len(token) > 1:
            chars = token[1:-1]
            if chars.startswith("!"):
                chars = "^" + chars[1:]
            parts.append(r"(?!/)[" + POSIX_CLASS.sub(class_member, chars) + "]")
        else:
            parts.append(re.escape(token.removeprefix("\\") or token))
    return re.compile("".join(parts), re.DOTALL)


def generated_paths(base: str, paths: list[str]) -> set[str]:
    """Read committed attributes root-to-leaf; later assignments win."""
    manifest = jj("--ignore-working-copy", "file", "list", "-r", base, "-T",
                  'json({"path" => path, "type" => file_type}) ++ "\\n"',
                  'root-glob:"**/.gitattributes"')
    if manifest.returncode != 0:
        raise ValueError("cannot list base attributes")
    available = {entry["path"]: entry["type"] for line in manifest.stdout.splitlines()
                 for entry in [json.loads(line)]}
    macros: dict[str, list[str]] = {}

    def generation_values(attrs: list[str], expanding: frozenset[str] = frozenset()):
        for attr in attrs:
            if attr == "linguist-generated" or attr.startswith("linguist-generated="):
                yield attr != "linguist-generated=false"
            elif attr in ("-linguist-generated", "!linguist-generated"):
                yield False
            elif attr in macros and attr not in expanding:
                yield from generation_values(macros[attr], expanding | {attr})

    @functools.lru_cache(maxsize=None)
    def rules(directory: str) -> list[tuple[re.Pattern[str], bool]]:
        attr = f"{directory}/.gitattributes" if directory else ".gitattributes"
        if available.get(attr) == "conflict":
            raise ValueError(f"base attributes are conflicted: {attr}")
        if available.get(attr) != "file":
            return []
        result = jj("--ignore-working-copy", "file", "show", "-r", base,
                    f"root-file:{json.dumps(attr, ensure_ascii=False)}")
        if result.returncode != 0:
            raise ValueError(f"cannot read base attributes: {attr}")
        patterns = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if line.startswith("#") or not (match := ATTR_LINE.fullmatch(line)):
                continue
            pattern, attrs = match.groups()
            if pattern.startswith('"'):
                # gitattributes uses C-style quoting, including octal bytes.
                escapes = {"a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v",
                           "f": "\f", "r": "\r", '"': '"', "\\": "\\"}
                pattern = re.sub(
                    r"\\([0-7]{1,3}|.)",
                    lambda m: chr(int(m[1], 8)) if m[1][0] in "01234567" else escapes.get(m[1], m[0]),
                    pattern[1:-1].encode("utf-8", "surrogateescape").decode("latin-1"),
                ).encode("latin-1").decode("utf-8", "surrogateescape")
            if pattern.startswith("[attr]"):
                if not directory:
                    macros[pattern.removeprefix("[attr]")] = attrs.split()
                continue
            compiled = attribute_pattern(pattern)
            if compiled is not None:
                patterns.append((compiled, attrs.split()))
        return [(pattern, value) for pattern, attrs in patterns for value in generation_values(attrs)]

    generated = set()
    for path in paths:
        components = path.split("/")
        marked = False
        for depth in range(len(components)):
            remaining = "/".join(components[depth:])
            for pattern, value in rules("/".join(components[:depth])):
                if pattern.fullmatch(remaining):
                    marked = value
        if marked:
            generated.add(path)
    return generated


def patch_counts(patch: str) -> list[tuple[int, bool]]:
    """Count zero-context hunks in JJ diff order, keeping binary status."""
    counts: list[tuple[int, bool]] = []
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            counts.append((0, False))
        elif line.startswith(("Binary files ", "GIT binary patch")):
            counts[-1] = (0, True)
        elif match := HUNK.match(line):
            total, binary = counts[-1]
            counts[-1] = (total + sum(int(n or 1) for n in match.groups()), binary)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true", help="inspect local pack declarations even with a pinned --head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.head is None or args.local)
    try:
        head = resolve_commit("@" if args.head is None else args.head,
                              snapshot=args.head is None)
        base = resolve_commit(args.base)
        if base is None:
            raise ValueError("invalid base endpoint")
        if head is None:
            raise ValueError("invalid head endpoint")
        diff_args = ("--ignore-working-copy", "diff", "--from", base, "--to", head)
        metadata = jj(*diff_args, "-T", DIFF_ENTRY)
        patch = jj(*diff_args, "--git", "--context", "0")
        if metadata.returncode != 0 or patch.returncode != 0:
            raise ValueError("jj diff failed")
        entries = [json.loads(line) for line in metadata.stdout.splitlines()]
        counts = patch_counts(patch.stdout)
        if len(entries) != len(counts):
            raise ValueError("JJ patch and path metadata disagree")
        generated = generated_paths(base, [entry["path"] for entry in entries])
    except (OSError, ValueError, IndexError, re.error) as exc:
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
    for entry, (total, binary) in zip(entries, counts):
        name = entry["path"]
        files.append(name)
        deleted = entry["status"] == "removed"
        if deleted:
            deleted_files.append(name)
        if name in generated:
            continue
        if binary or entry["conflict"]:
            uncounted += 1
            continue
        if total == 0 and entry["target_file"]:
            # JJ emits no binary marker when the bytes are unchanged, even
            # though the rename or executable-bit change is still in scope.
            value = jj("--ignore-working-copy", "file", "show", "-r", head,
                       f"root-file:{json.dumps(name, ensure_ascii=False)}")
            if value.returncode != 0 or "\0" in value.stdout:
                uncounted += 1
                continue
        ext = Path(name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or entry["executable"]
        is_test = bool(TEST_PATTERN.search(name))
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
