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


def jj(*args: str, snapshot: bool = False) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["jj", "--no-pager", "--color=never",
         *([] if snapshot else ["--ignore-working-copy"]), *args],
        cwd=repo_root(),
        capture_output=True,
        check=False,
    )


def resolve_commit(ref: str | None, *, snapshot: bool = False) -> str | None:
    if not ref:
        return None
    result = jj("log", "--no-graph", "-r", ref, "-T", 'commit_id ++ "\\n"',
                snapshot=snapshot)
    commits = result.stdout.splitlines()
    if result.returncode == 0 and len(commits) == 1:
        return commits[0].decode("ascii")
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
    """Discover the workspace root even when invoked from a subdirectory."""
    result = subprocess.run(
        ["jj", "workspace", "root"], cwd=Path.cwd().resolve(), capture_output=True,
        check=True,
    )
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
# Parse-only mode does no transport or cache work, so this bound only guards against a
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


DIFF_ENTRY = """json(path) ++ "\\t" ++ status ++ "\\t" ++
    source.file_type() ++ "\\t" ++ target.file_type() ++ "\\t" ++
    source.executable() ++ "\\t" ++ target.executable() ++ "\\n" """
HUNK = re.compile(rb"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
ATTR_PATTERN = re.compile(r'"(?:\\.|[^"\\])*"|[^ \t]+')
WILDMATCH_TOKEN = re.compile(
    r"\\.|/|\*+|\?|\[[!^]?\]?(?:\[:[a-z]+:\]|\\.|[^\\\]])+\]|.", re.S
)
POSIX_CLASS = {
    "alnum": "a-zA-Z0-9", "alpha": "a-zA-Z", "blank": r" \t",
    "cntrl": r"\x00-\x1f\x7f", "digit": "0-9", "graph": r"\x21-\x7e",
    "lower": "a-z", "print": r"\x20-\x7e", "punct": r"\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e",
    "space": r" \t-\r", "upper": "A-Z", "xdigit": "a-fA-F0-9",
}
CLASS_TOKEN = re.compile(r"\[:([a-z]+):\]|\\(.)|(.)", re.S)


def attribute_class(token: str) -> str:
    body = token[1:-1]
    negative = body.startswith(("!", "^"))
    parts = ["^"] if negative else []
    for name, escaped, literal in CLASS_TOKEN.findall(body[negative:]):
        if name:
            if name not in POSIX_CLASS:
                raise re.error(f"unknown character class: {name}")
            parts.append(POSIX_CLASS[name])
        elif escaped:
            parts.append(re.escape(escaped))
        else:
            parts.append("-" if literal == "-" else re.escape(literal))
    return "(?!/)[" + "".join(parts) + "]"


def attribute_pattern(pattern: str) -> re.Pattern[str]:
    """Compile the pathname portion of a .gitattributes rule."""
    anchored = "/" in pattern
    pattern = pattern.removeprefix("/")
    tokens = WILDMATCH_TOKEN.findall(pattern)
    parts = [] if anchored else [r"(?:.*/)?"]
    for i, token in enumerate(tokens):
        at_component_start = i == 0 or tokens[i - 1] == "/"
        if token == "**" and at_component_start and i + 1 == len(tokens):
            parts.append(".*")
        elif token == "**" and at_component_start and tokens[i + 1] == "/":
            parts.append(r"(?:.*/)?")
        elif token == "/" and i >= 2 and tokens[i - 1] == "**" and tokens[i - 2] == "/":
            continue
        elif token == "/" and i == 1 and tokens[0] == "**":
            continue
        elif token.startswith("*"):
            parts.append("[^/]*")
        elif token == "?":
            parts.append("[^/]")
        elif token.startswith("[") and len(token) > 2:
            parts.append(attribute_class(token))
        else:
            parts.append(re.escape(token.removeprefix("\\") or token))
    return re.compile("".join(parts), re.S)


def attribute_rows(contents: bytes) -> list[tuple[str, list[str]]]:
    rows = []
    for raw in contents.decode("utf-8-sig", errors="surrogateescape").split("\n"):
        line = raw.strip(" \t\r")
        if not line or line.startswith(("#", "!")):
            continue
        match = ATTR_PATTERN.match(line)
        if match is None:
            continue
        pattern = match.group()
        if pattern.startswith('"'):
            try:
                # The quoted field uses C escapes (including octal path bytes).
                pattern = ast.literal_eval("b" + pattern.encode("utf-8", "surrogateescape")
                                           .decode("ascii", "backslashreplace"))
                pattern = pattern.decode("utf-8", "surrogateescape")
            except (SyntaxError, ValueError):
                continue
        if not pattern or pattern.endswith("/"):
            continue
        rows.append((pattern, line[match.end():].split()))
    return rows


def generated_value(
    attrs: list[str], macros: dict[str, list[str]], assigned: set[str]
) -> bool | None:
    for attr in reversed(attrs):
        name = attr.lstrip("-!").partition("=")[0]
        if name in assigned:
            continue
        assigned.add(name)
        if name == "linguist-generated":
            return attr not in {"-linguist-generated", "!linguist-generated", "linguist-generated=false"}
        if attr in macros:
            value = generated_value(macros[attr], macros, assigned)
            if value is not None:
                return value
    return None


def attribute_rules(rows: list[tuple[str, list[str]]]) -> list[tuple[re.Pattern[str], list[str]]]:
    rules = []
    for pattern, attrs in rows:
        if pattern.startswith("[attr]"):
            continue
        try:
            rules.append((attribute_pattern(pattern), attrs))
        except re.error:
            continue  # A malformed character class cannot match a path.
    return rules


def literal_file(path: str) -> str:
    return f"file:{json.dumps(path, ensure_ascii=False)}"


def generated_paths(base: str, files: list[str]) -> list[str]:
    directories = {parent for file in files for parent in PurePosixPath(file).parents}
    rows = {}
    if directories:
        listing = jj("file", "list", "-r", base, "-T",
                     'json(path) ++ "\\t" ++ file_type ++ "\\n"',
                     "--", 'glob:"**/.gitattributes"')
        listing.check_returncode()
        for entry in listing.stdout.decode("utf-8").split("\n")[:-1]:
            name, file_type = entry.split("\t")
            attr_path = json.loads(name)
            parent = PurePosixPath(attr_path).parent
            if parent not in directories:
                continue
            if file_type == "conflict":
                raise ValueError(f"conflicted base attributes: {attr_path}")
            if file_type != "file":
                continue  # Attribute rules are not read through symlinks.
            attrs = jj("file", "show", "-r", base, "--", literal_file(attr_path))
            attrs.check_returncode()
            rows[parent] = attribute_rows(attrs.stdout)
    macros = {
        pattern.removeprefix("[attr]"): attrs
        for pattern, attrs in rows.get(PurePosixPath("."), ())
        if pattern.startswith("[attr]")
    }
    rules = {parent: attribute_rules(entries) for parent, entries in rows.items()}
    generated = []
    for file in sorted(set(files)):
        path = PurePosixPath(file)
        assigned: set[str] = set()
        matching = (
            attrs
            for directory in path.parents
            for pattern, attrs in reversed(rules.get(directory, ()))
            if pattern.fullmatch(path.relative_to(directory).as_posix())
        )
        for attrs in matching:
            value = generated_value(attrs, macros, assigned)
            if value is not None:
                if value:
                    generated.append(file)
                break
    return generated


def diff_facts(base: str, head: str) -> list[tuple[str, bool, bool, int | None]]:
    """Read path/mode facts and hunk counts over the same pinned tree pair."""
    diff = ["diff", "--from", base, "--to", head]
    metadata = jj(*diff, "-T", DIFF_ENTRY)
    patch = jj(*diff, "--git", "--context", "0")
    metadata.check_returncode()
    patch.check_returncode()
    entries = metadata.stdout.decode("utf-8").split("\n")[:-1]
    # Both renderers iterate over the same ordered tree diff. A hunk body line
    # starts with a diff prefix, so it cannot masquerade as a section header.
    sections = re.split(rb"(?m)^diff --git ", patch.stdout)
    if sections[0] or len(entries) != len(sections) - 1:
        raise ValueError("JJ diff metadata and patch disagree")
    facts = []
    for entry, section in zip(entries, sections[1:]):
        name, status, old_type, new_type, old_mode, new_mode = entry.split("\t")
        path = json.loads(name)
        deleted = status == "removed"
        executable = (old_mode if deleted else new_mode) == "true"
        total = 0
        for line in section.split(b"\n"):
            if line.startswith(b"Binary files "):
                total = None
                break
            if line.startswith(b"@@"):
                hunk = HUNK.match(line)
                if not hunk:
                    raise ValueError(f"invalid patch hunk for {path}")
                total += sum(int(count or b"1") for count in hunk.groups())
        if {old_type, new_type} & {"conflict", "git-submodule", "tree"}:
            total = None
        if total == 0 and new_type == "file":
            # Pure renames and mode changes can omit the binary marker.
            blob = jj("file", "show", "-r", head, "--", literal_file(path))
            if blob.returncode or b"\0" in blob.stdout:
                total = None
        facts.append((path, deleted, executable, total))
    return facts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    parser.add_argument("--local", action="store_true", help="the pinned head is the local reviewed tree")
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
        entries = diff_facts(base, head)
        files = sorted({name for name, *_ in entries})
        generated_files = generated_paths(base, files)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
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
    for path, deleted, executable, total in entries:
        if deleted:
            deleted_files.append(path)
        if path in generated:
            continue
        if total is None:
            uncounted += 1
            continue
        ext = PurePosixPath(path).suffix.lower()
        is_exec = ext in CODE_EXTENSIONS or executable
        is_test = bool(TEST_PATTERN.search(path))
        changed_lines += total
        if deleted:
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
