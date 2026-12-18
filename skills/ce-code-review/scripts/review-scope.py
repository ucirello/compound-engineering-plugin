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
        ["jj", "--no-pager", "--color", "never",
         *([] if snapshot else ["--ignore-working-copy"]), *args],
        cwd=repo_root(),
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )


def resolve_commit(ref: str | None, *, snapshot: bool = False) -> str | None:
    if not ref:
        return None
    result = jj("log", "--no-graph", "--limit", "2", "-r", ref,
                "-T", 'commit_id ++ "\\n"', snapshot=snapshot)
    candidates = result.stdout.splitlines()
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
    result = subprocess.run(["jj", "--ignore-working-copy", "workspace", "root"],
                            capture_output=True, check=True)
    return Path(os.fsdecode(result.stdout.rstrip(b"\r\n"))).resolve()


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
    """Compile a gitattributes wildmatch relative to the attributes directory."""
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    pieces = ["" if anchored else r"(?:.*/)?"]
    tokens = re.finditer(r"\\.|\*\*/|(?<=/)\*\*$|\*+|\?|\[!?\]?[^\]]*\]|.", pattern)
    for match in tokens:
        token = match[0]
        if token == "**/" and (match.start() == 0 or pattern[match.start() - 1] == "/"):
            pieces.append(r"(?:.*/)?")
        elif token == "**" and match.end() == len(pattern) and match.start() > 0 and pattern[match.start() - 1] == "/":
            pieces.append(r".*")
        elif token.startswith("*"):
            pieces.append(r"[^/]*" + ("/" if token.endswith("/") else ""))
        elif token == "?":
            pieces.append(r"[^/]")
        elif token.startswith("[") and len(token) > 1:
            pieces.append(r"(?=[^/])" + fnmatch.translate(token).removesuffix(r"\Z").removesuffix(r"\z"))
        else:
            pieces.append(re.escape(token.removeprefix("\\") or token))
    return re.compile("".join(pieces), re.DOTALL)


def attribute_rules(contents: str) -> list[tuple[re.Pattern[str], bool]]:
    rules = []
    for line in contents.lstrip("\ufeff").split("\n"):
        line = line.lstrip()
        if not line or line.startswith(("#", "!", "[attr]")):
            continue
        if line.startswith('"'):
            quoted = re.match(r'"((?:\\.|[^"\\])*)"\s+(.*)', line)
            if not quoted:
                continue
            escapes = {"a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v",
                       "f": "\f", "r": "\r", "\\": "\\", '"': '"'}

            def unquote(match: re.Match[str]) -> str:
                token = match[1]
                if len(token) == 3:
                    return bytes([int(token, 8)]).decode("utf-8", "surrogateescape")
                return escapes[token]

            pattern = re.sub(r'\\([0-3][0-7]{2}|[abtnvfr\\"])', unquote, quoted[1])
            pattern = pattern.encode("utf-8", "surrogateescape").decode("utf-8", "surrogateescape")
            attrs = quoted[2].split()
        else:
            pattern, *attrs = line.split()
        for attr in reversed(attrs):
            if attr in ("linguist-generated", "linguist-generated=true"):
                rules.append((attribute_pattern(pattern), True))
                break
            if attr in ("-linguist-generated", "!linguist-generated", "linguist-generated=false"):
                rules.append((attribute_pattern(pattern), False))
                break
    return rules


def generated_paths(base: str, paths: list[str]) -> list[str]:
    directories = {parent.as_posix() for path in paths for parent in Path(path).parents}
    listed = jj("file", "list", "-r", base, "-T",
                '"[" ++ json(path) ++ "," ++ json(file_type) ++ "]\\n"',
                'glob:".gitattributes" | glob:"**/.gitattributes"')
    if listed.returncode:
        raise ValueError("could not enumerate base attributes")
    rules = {}
    for line in listed.stdout.split("\n"):
        if not line:
            continue
        path, file_type = json.loads(line)
        directory = Path(path).parent.as_posix()
        if directory not in directories or file_type == "symlink":
            continue
        if file_type != "file":
            raise ValueError(f"invalid base attributes: {path}")
        shown = jj("file", "show", "-r", base, "-T", '""',
                   f"file:{json.dumps(path, ensure_ascii=False)}")
        if shown.returncode:
            raise ValueError(f"could not read base attributes: {path}")
        rules[directory] = attribute_rules(shown.stdout)

    generated = []
    for path in paths:
        file = Path(path)
        for parent in file.parents:
            relative = file.relative_to(parent).as_posix()
            marks = (mark for pattern, mark in reversed(rules.get(parent.as_posix(), ()))
                     if pattern.fullmatch(relative))
            matched = next(marks, None)
            if matched is not None:
                if matched:
                    generated.append(path)
                break
    return sorted(generated)


def patch_counts(patch: str) -> list[int | None]:
    """Read zero-context line totals in native tree-diff order; None means opaque."""
    counts = []
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            counts.append(0)
        elif line.startswith(("Binary files ", "GIT binary patch")):
            counts[-1] = None
        elif line.startswith("@@ "):
            hunk = re.match(r"@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", line)
            if hunk is None or counts[-1] is None:
                raise ValueError("unexpected JJ diff hunk")
            counts[-1] += int(hunk[1] or "1") + int(hunk[2] or "1")
    return counts


def is_binary_without_hunks(head: str, path: str) -> bool:
    """JJ omits the binary marker for mode-only changes and pure renames."""
    with subprocess.Popen(
        ["jj", "--no-pager", "--color", "never", "--ignore-working-copy",
         "file", "show", "-r", head, "-T", '""',
         f"file:{json.dumps(path, ensure_ascii=False)}"],
        cwd=repo_root(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    ) as shown:
        assert shown.stdout is not None
        prefix = shown.stdout.read(8000)
        if len(prefix) == 8000:
            shown.terminate()
        elif shown.wait() != 0:
            raise ValueError(f"could not inspect changed file: {path}")
    return b"\0" in prefix


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--exact-range", action="store_true",
                        help="compare captured endpoints directly instead of finding a fork point")
    parser.add_argument("--local", action="store_true",
                        help="the explicitly pinned head describes the local workspace")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = {"has_learnings_corpus": False, "declared_packs": None, "pack_roots": 0}
    try:
        repo = repo_signals(args.docs_root, local_scope=args.local or args.head is None)
        head = resolve_commit("@" if args.head is None else args.head, snapshot=args.head is None)
        if head is None:
            raise ValueError("invalid head endpoint")
        base = resolve_commit(args.base)
        if base is None:
            raise ValueError("invalid base endpoint")
        if args.head is not None and not args.exact_range:
            base = resolve_commit(f"fork_point({base} | {head}) ~ root()")
            if base is None:
                raise ValueError("merge base unavailable or ambiguous")
        diff_args = ("--from", base, "--to", head)
        raw = jj("diff", *diff_args, "-T",
                 '"[" ++ json(path) ++ "," ++ json(status) ++ "," ++ '
                 'json(if(status == "removed", source.executable(), target.executable())) ++ "," ++ '
                 'json(source.conflict() || target.conflict() || source.file_type() == "git-submodule" '
                 '|| target.file_type() == "git-submodule") ++ "," ++ '
                 'json(target.file_type() == "file") ++ "]\\n"')
        patch = jj("diff", *diff_args, "--git", "--context", "0")
        if raw.returncode or patch.returncode:
            raise ValueError("JJ diff failed")
        entries = [json.loads(line) for line in raw.stdout.split("\n") if line]
        counts = patch_counts(patch.stdout)
        if len(entries) != len(counts):
            raise ValueError("JJ diff metadata and patch disagree")
        files = sorted(entry[0] for entry in entries)
        generated_files = generated_paths(base, files)
        generated = set(generated_files)
        for index, (path, _, _, opaque, regular_target) in enumerate(entries):
            if path not in generated and not opaque and regular_target and counts[index] == 0:
                if is_binary_without_hunks(head, path):
                    counts[index] = None
    except (ValueError, OSError, subprocess.CalledProcessError, IndexError) as error:
        print(json.dumps(fail_closed(str(error), repo), sort_keys=True))
        return 0

    executable_lines = 0
    executable_nontest_lines = 0
    unclassified_lines: dict[str, int] = {}
    changed_lines = 0
    uncounted = 0
    deleted_files: list[str] = []
    deleted_exec_nontest_lines = 0
    for (resolved_name, status, executable_mode, opaque, _), total in zip(entries, counts):
        ext = Path(resolved_name).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable_mode
        is_test = bool(TEST_PATTERN.search(resolved_name))
        if status == "removed":
            deleted_files.append(resolved_name)
        if resolved_name in generated:
            continue
        if opaque or total is None:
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
        "deleted_band": deleted_band_for(deleted_files, deleted_exec_nontest_lines),
        "test_files_changed": any(TEST_PATTERN.search(file) for file in files),
        "agent_surface": any(AGENT_SURFACE_PATTERN.search(file) for file in files),
        **repo,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
