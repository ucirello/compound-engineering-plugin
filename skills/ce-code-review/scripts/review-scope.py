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


def jj(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["jj", "--ignore-working-copy", "--no-pager", "--color=never", *args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def endpoint(ref: str) -> str:
    if not ref:
        raise ValueError("missing captured endpoint")
    result = jj("log", "--no-graph", f"--revisions={ref}", "-T", 'commit_id ++ "\n"', cwd=repo_root())
    ids = result.stdout.splitlines()
    if result.returncode or len(ids) != 1:
        raise ValueError(f"invalid or ambiguous endpoint {ref!r}")
    return ids[0]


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
    result = jj("workspace", "root")
    if result.returncode or not result.stdout:
        raise ValueError("JJ workspace root unavailable")
    return Path(result.stdout.removesuffix("\n")).resolve()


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
        "exec_test_lines": None,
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
    r'json(path) ++ "\t" ++ status ++ "\t"'
    r' ++ if(if(status == "removed", source.executable(), target.executable()), "1", "0")'
    r' ++ "\t" ++ if(source.conflict() || target.conflict(), "1", "0")'
    r' ++ "\t" ++ if(source.file_type() == "git-submodule" || target.file_type() == "git-submodule", "1", "0")'
    r' ++ "\t" ++ target.file_type() ++ "\n"'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def captured_diff(base: str, head: str):
    """Pair native path and mode metadata with JJ's zero-context line counts."""
    args = ("diff", "--from", base, "--to", head)
    entries = jj(*args, "-T", DIFF_ENTRY, cwd=repo_root())
    patch = jj(*args, "--git", "--context", "0", cwd=repo_root())
    if entries.returncode or patch.returncode:
        raise ValueError("JJ diff failed for captured endpoints")
    blocks = re.split(r"(?m)^diff --git ", patch.stdout)[1:]
    rows = entries.stdout.split("\n")[:-1]
    if len(blocks) != len(rows):
        raise ValueError("JJ diff metadata and patch disagree")
    for row, block in zip(rows, blocks):
        path, status, executable, conflict, submodule, target_type = row.split("\t")
        hunks = [match.groups() for line in block.split("\n") if (match := HUNK.match(line))]
        deleted = sum(int(old or "1") for old, _ in hunks)
        added = sum(int(new or "1") for _, new in hunks)
        uncounted = (
            conflict == "1" or submodule == "1"
            or bool(re.search(r"(?m)^Binary files .* differ$|^GIT binary patch$", block))
        )
        yield json.loads(path), status == "removed", executable == "1", uncounted, added + deleted, target_type


def uncounted_unchanged_body(head: str, path: str) -> bool:
    """A chmod or pure rename may have no hunks even for a binary file."""
    command = [
        "jj", "--ignore-working-copy", "--no-pager", "--color=never", "file", "show",
        "-r", head, f"file:{json.dumps(path, ensure_ascii=False)}",
    ]
    try:
        with subprocess.Popen(command, cwd=repo_root(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            sample = proc.stdout.read(8000)
            if len(sample) < 8000:
                return proc.wait() != 0 or b"\0" in sample
            proc.terminate()
            return b"\0" in sample
    except OSError:
        return True


def attribute_pattern(pattern: str) -> re.Pattern[str] | None:
    # Like ignore patterns, except negative patterns aren't allowed and a
    # directory match doesn't apply recursively without a trailing /**.
    if pattern.startswith("!") or pattern.endswith("/"):
        return None
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    rules = []
    for token in re.finditer(r"\\.|(?:(?<=/)|^)\*\*/|\*\*|[*?]|\[[!^]?\]?[^\]]+\]|.", pattern):
        value = token[0]
        if value == "**/":
            rules.append("(?:.*/)?")
        elif value == "**" and token.start() > 0 and pattern[token.start() - 1] == "/" and token.end() == len(pattern):
            rules.append(".*")
        elif value in ("*", "**"):
            rules.append("[^/]*")
        elif value == "?":
            rules.append("[^/]")
        elif value.startswith("[") and len(value) > 1:
            contents = value[1:-1]
            if contents.startswith(("!", "^")):
                contents = "^" + contents[1:]
            rules.append(r"(?!/)[" + contents + "]")
        else:
            rules.append(re.escape(value.removeprefix("\\") or value))
    return re.compile(("" if anchored else "(?:.*/)?") + "".join(rules), re.S)


def generated_paths(base: str, paths: list[str]) -> set[str]:
    wanted = {str(parent / ".gitattributes") for path in paths for parent in Path(path).parents}
    if not wanted:
        return set()
    listing = jj(
        "file", "list", "-r", base, "-T", r'if(file_type == "file", json(path) ++ "\n")',
        'glob:".gitattributes" | glob:"**/.gitattributes"', cwd=repo_root(),
    )
    if listing.returncode:
        raise ValueError("could not enumerate base .gitattributes")
    rules = {}
    for name in map(json.loads, listing.stdout.splitlines()):
        if name not in wanted:
            continue
        data = jj("file", "show", "-r", base, f"file:{json.dumps(name, ensure_ascii=False)}", cwd=repo_root())
        if data.returncode:
            raise ValueError(f"could not read base {name}")
        attributes = []
        for line in data.stdout.splitlines():
            match = re.match(r'\s*("(?:\\.|[^"\\])*"|(?:\\.|[^\s])+)\s+(.+)', line)
            if not match or match[1].startswith("#"):
                continue
            pattern = match[1]
            if pattern.startswith('"'):
                encoded = pattern[1:-1].encode("utf-8", errors="surrogateescape")
                pattern = codecs.escape_decode(encoded)[0].decode("utf-8", errors="surrogateescape")
            compiled = attribute_pattern(pattern)
            if compiled is None:
                continue
            states = [
                attr in ("linguist-generated", "linguist-generated=true")
                for attr in match[2].split()
                if attr in ("linguist-generated", "-linguist-generated", "!linguist-generated")
                or attr.startswith("linguist-generated=")
            ]
            if states:
                attributes.append((compiled, states[-1]))
        rules[Path(name).parent] = attributes
    generated = set()
    for path in paths:
        marked = False
        for parent in reversed(Path(path).parents):
            relative_path = Path(path).relative_to(parent).as_posix()
            for pattern, state in rules.get(parent, ()):
                if pattern.fullmatch(relative_path):
                    marked = state
        if marked:
            generated.add(path)
    return generated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--remote", action="store_true")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    repo = {"has_learnings_corpus": None, "declared_packs": None, "pack_roots": 0}
    try:
        repo = repo_signals(args.docs_root, local_scope=not args.remote)
        base, head = endpoint(args.base), endpoint(args.head)
        entries = list(captured_diff(base, head))
        generated = generated_paths(base, [entry[0] for entry in entries])
        conflicts = jj(
            "log", "--no-graph", "-r", f"({base} | {head}) & conflicts()",
            "-T", "commit_id", cwd=repo_root(),
        )
        if conflicts.returncode:
            raise ValueError("could not determine conflict status of captured endpoints")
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
    for resolved_name, deleted, executable_mode, uncountable, total, target_type in entries:
        files.append(resolved_name)
        if deleted:
            deleted_files.append(resolved_name)
        if resolved_name in generated:
            continue
        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable_mode
        is_test = bool(TEST_PATTERN.search(resolved_name))
        if uncountable or (total == 0 and target_type == "file" and uncounted_unchanged_body(head, resolved_name)):
            uncounted += 1
            continue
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
    if conflicts.stdout:
        hard_block_classes.append("conflict")
    band = size_band_for(executable_nontest_lines)

    result = {
        "status": "complete",
        "reason": None,
        "exec_lines": executable_lines,
        "exec_nontest_lines": executable_nontest_lines,
        "exec_test_lines": executable_lines - executable_nontest_lines,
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
