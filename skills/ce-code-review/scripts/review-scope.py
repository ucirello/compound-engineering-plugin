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


def jj(*args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["jj", "--color=never", "--no-pager", *args],
        cwd=repo_root(), capture_output=True, check=False,
    )
    # Decode without universal newline conversion: patch data can contain CR.
    return subprocess.CompletedProcess(
        result.args, result.returncode,
        result.stdout.decode("utf-8", "surrogateescape"),
        result.stderr.decode("utf-8", "surrogateescape"),
    )


def resolve_commit(ref: str) -> str | None:
    if not ref:
        return None
    result = jj("log", "--no-graph", f"--revisions={ref}", "-T", 'commit_id ++ "\\n"')
    commits = result.stdout.splitlines()
    if result.returncode == 0 and len(commits) == 1 and re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", commits[0]):
        return commits[0]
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
    """Locate the workspace before running any path-producing command."""
    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".jj").is_dir():
            result = subprocess.run(
                ["jj", "workspace", "root"], cwd=candidate, capture_output=True, check=False,
            )
            if result.returncode == 0 and result.stdout:
                return Path(os.fsdecode(result.stdout.rstrip(b"\r\n"))).resolve()
            break
    return current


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


WILDMATCH_TOKEN = re.compile(r"\\.|(?:\[[!^]?\]?(?:\[:[a-z]+:\]|[^]])*\])|\*+|.")
POSIX_CLASSES = {
    "alnum": "0-9A-Za-z", "alpha": "A-Za-z", "blank": r" \t",
    "cntrl": r"\x00-\x1f\x7f", "digit": "0-9", "graph": "!-~",
    "lower": "a-z", "print": " -~", "punct": r"!-/:-@\[-`{-~",
    "space": r" \t\r\n\v\f", "upper": "A-Z", "xdigit": "0-9A-Fa-f",
}


# Attribute patterns are directory-relative. Slashless patterns match a
# basename anywhere beneath that directory. Wildcards operate on path bytes.
def attribute_pattern(pattern: str) -> re.Pattern[str]:
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    tokens = WILDMATCH_TOKEN.findall(pattern.encode("utf-8", "surrogateescape").decode("latin-1"))
    parts = []
    for index, token in enumerate(tokens):
        if token.startswith("\\"):
            parts.append(re.escape(token[1:]))
        elif token.startswith("*"):
            boundary = index == 0 or tokens[index - 1] == "/"
            following = tokens[index + 1:index + 2]
            if token == "**" and boundary and following == ["/"]:
                parts.append("(?:.*/)?")
            elif token == "**" and boundary and not following:
                parts.append(".*")
            else:
                parts.append("[^/]*")
        elif token == "/" and index and tokens[index - 1] == "**" and (
            index == 1 or tokens[index - 2] == "/"
        ):
            continue
        elif token == "?":
            parts.append("[^/]")
        elif token.startswith("[") and len(token) > 1:
            if token[1] == "^":
                token = "[!" + token[2:]
            if "[:" in token[1:]:
                negated = token[1] == "!"
                charset = token[2:-1] if negated else token[1:-1]
                charset = re.sub(r"\[:([a-z]+):\]", lambda match: POSIX_CLASSES[match[1]], charset)
                parts.append("(?!/)[" + ("^" if negated else "") + charset + "]")
            else:
                parts.append("(?!/)" + fnmatch.translate(token).removesuffix(r"\Z").removesuffix(r"\z"))
        else:
            parts.append(re.escape(token))
    return re.compile(("" if anchored else "(?:.*/)?") + "".join(parts), re.DOTALL)


ATTRIBUTE_TOKEN = re.compile(r'^"((?:\\.|[^"\\])*)"(?:[ \t\r\v\f]|$)')
C_ESCAPE = re.compile(r'\\([0-7]{1,3}|.)')


def attribute_fields(line: str) -> tuple[str, list[str]]:
    quoted = ATTRIBUTE_TOKEN.match(line)
    if quoted:
        escapes = {"a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r"}

        def decode(match: re.Match[str]) -> str:
            token = match[1]
            if token[0] in "01234567":
                return bytes([int(token, 8) & 255]).decode("utf-8", "surrogateescape")
            return escapes.get(token, token)

        pattern = C_ESCAPE.sub(decode, quoted[1])
        pattern = pattern.encode("utf-8", "surrogateescape").decode("utf-8", "surrogateescape")
        return pattern, re.findall(r"[^ \t\r\v\f]+", line[quoted.end():])
    fields = re.findall(r"[^ \t\r\v\f]+", line)
    return fields[0], fields[1:]


def generated_paths(base: str, paths: list[str]) -> set[str]:
    listed = jj("file", "list", "-r", base, "-T", 'json(path) ++ "\\t" ++ file_type ++ "\\n"',
                'root-file:.gitattributes | root-glob:"**/.gitattributes"')
    if listed.returncode:
        raise ValueError("could not list comparison-base attributes")
    files = {}
    for line in listed.stdout.split("\n"):
        if line:
            name, kind = line.split("\t")
            files[json.loads(name)] = kind
    macros: dict[str, list[str]] = {}
    rules: dict[str, list[tuple[re.Pattern[str], list[str]]]] = {}

    def load_rules(directory: str) -> list[tuple[re.Pattern[str], list[str]]]:
        result = []
        name = directory + ".gitattributes"
        if files.get(name) == "conflict":
            raise ValueError(f"conflicted comparison-base attributes: {name}")
        if files.get(name) != "file":
            return result
        shown = jj("file", "show", "-r", base, "--", "root-file:" + json.dumps(name, ensure_ascii=False))
        if shown.returncode:
            raise ValueError(f"could not read comparison-base attributes: {name}")
        for line in shown.stdout.split("\n"):
            line = line.lstrip("\ufeff \t")
            if not line.strip() or line.startswith("#"):
                continue
            pattern, attributes = attribute_fields(line)
            if pattern.startswith("[attr]"):
                if not directory:
                    macros[pattern[6:]] = attributes
            elif pattern and not pattern.startswith("!") and not pattern.endswith("/"):
                result.append((attribute_pattern(pattern), attributes))
        return result

    def generated(attributes: list[str], assigned: bool, seen: frozenset[str] = frozenset()) -> bool:
        for value in attributes:
            if value in {"-linguist-generated", "!linguist-generated", "linguist-generated=false"}:
                assigned = False
            elif value == "linguist-generated" or value.startswith("linguist-generated="):
                assigned = True
            elif value in macros and value not in seen:
                assigned = generated(macros[value], assigned, seen | {value})
        return assigned

    result = set()
    for path in paths:
        assigned = False
        components = path.split("/")
        for index in range(len(components)):
            directory = "/".join(components[:index]) + ("/" if index else "")
            if directory not in rules:
                rules[directory] = load_rules(directory)
            relative = path[len(directory):].encode("utf-8", "surrogateescape").decode("latin-1")
            for pattern, attributes in rules[directory]:
                if pattern.fullmatch(relative):
                    assigned = generated(attributes, assigned)
        if assigned:
            result.add(path)
    return result


DIFF_TEMPLATE = (
    'concat(json(path), "\\t", status, "\\t", '
    'if(status == "removed", source.executable(), target.executable()), "\\t", '
    'source.conflict() || target.conflict(), "\\n")'
)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", re.M)


def diff_facts(base: str, head: str) -> list[tuple[str, bool, bool, int | None]]:
    endpoints = ("--from", base, "--to", head)
    entries = jj("diff", *endpoints, "-T", DIFF_TEMPLATE)
    patch = jj("diff", *endpoints, "--git", "--context", "0")
    if entries.returncode or patch.returncode:
        raise ValueError("jj diff failed")
    records = entries.stdout.rstrip("\n").split("\n") if entries.stdout else []
    # JJ emits both formats in tree-diff order. Keep names, modes, conflicts,
    # and rename destinations from the native template, never from patch headers.
    sections = re.split(r"^diff --git ", patch.stdout, flags=re.M)[1:]
    if len(sections) != len(records):
        raise ValueError("JJ diff metadata and patch disagree")
    facts = []
    for record, section in zip(records, sections):
        name, status, executable, conflicted = record.split("\t")
        hunks = list(HUNK.finditer(section))
        header = section[:hunks[0].start()] if hunks else section
        binary = any(line.startswith("Binary files ") for line in header.split("\n"))
        total = None if binary or conflicted == "true" else sum(
            int(hunk[1] or "1") + int(hunk[2] or "1") for hunk in hunks
        )
        facts.append((json.loads(name), status == "removed", executable == "true", total))
    return facts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true", help="evaluate local pack config with a captured head")
    parser.add_argument("--docs-root", default="docs")
    args = parser.parse_args()

    # Remote scope (pr-remote / branch-remote) always passes --head, even when a
    # best-effort fetch left it empty; the local config is not that tree's config.
    repo = repo_signals(args.docs_root, local_scope=args.local or args.head is None)

    try:
        base = resolve_commit(args.base)
        if base is None:
            raise ValueError("invalid base endpoint")
        head = resolve_commit(args.head if args.head is not None else "@")
        if head is None:
            raise ValueError("invalid head endpoint")
        facts = diff_facts(base, head)
        generated = generated_paths(base, [fact[0] for fact in facts])
    except (OSError, ValueError, KeyError, re.error) as error:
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
    for path, removed, executable, total in facts:
        files.append(path)
        if removed:
            deleted_files.append(path)
        if path in generated:
            continue
        if total is None:
            uncounted += 1
            continue
        ext = Path(path).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable
        is_test = bool(TEST_PATTERN.search(path))
        if removed:
            changed_lines += total
            if is_exec and not is_test:
                deleted_exec_nontest_lines += total
            continue
        changed_lines += total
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
