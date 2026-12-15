"""Jujutsu and GitHub reads shared by AFG's command-line helpers."""
from datetime import date
import difflib
import json
import os
import re
import subprocess
import tempfile


class Failure(OSError):
    pass


def process(args, cwd, env=None, timeout=180):
    try:
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Failure(f"{args[0]} could not run: {exc}") from exc
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    return result


def clean_env():
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def root(cwd=None, check=True):
    result = process(["jj", "--ignore-working-copy", "workspace", "root"],
                     os.path.realpath(cwd or os.getcwd()), clean_env())
    if not result.returncode:
        return os.path.realpath(result.stdout.rstrip("\n"))
    if check:
        raise Failure(result.stderr.strip())
    return None


def jj(*args, cwd=None, check=True, snapshot=False):
    flags = ["--no-pager", "--color=never"]
    if not snapshot:
        flags.append("--ignore-working-copy")
    result = process(["jj", *flags, *args], root(cwd), clean_env())
    if check and result.returncode:
        raise Failure(f"jj {' '.join(args[:3])}: {result.stderr.strip()}")
    return result


def records(result):
    return [json.loads(line) for line in result.stdout.split("\n") if line]


def workspaces(cwd=None):
    template = 'json(name) ++ "\\t" ++ if(root, json(root), "null") ++ "\\t" ++ json(target) ++ "\\n"'
    return [(json.loads(name), json.loads(path), json.loads(target))
            for name, path, target in (line.split("\t") for line in jj("workspace", "list", "-T", template, cwd=cwd).stdout.split("\n") if line)]


def main_workspace(cwd=None):
    current = root(cwd)
    paths = {name: path for name, path, _ in workspaces(current)}
    # An explicitly named primary workspace may not be called "default".
    if paths.get("default"):
        return paths["default"]
    backend = git_root(current)
    for path in paths.values():
        if path and backend in (os.path.join(path, ".git"), os.path.join(path, ".jj", "repo", "store", "git")):
            return path
    if len(paths) == 1:
        return current
    raise Failure("cannot identify the primary JJ workspace")


def git_root(cwd=None):
    return jj("git", "root", cwd=cwd).stdout.rstrip("\n")


def remotes(cwd=None):
    return dict(line.split(" ", 1) for line in jj("git", "remote", "list", cwd=cwd).stdout.splitlines() if " " in line)


def exact(value):
    return "exact:" + json.dumps(value, ensure_ascii=False)


def remote_ref(branch, remote="origin"):
    return f"{json.dumps(branch, ensure_ascii=False)}@{json.dumps(remote, ensure_ascii=False)}"


def commit(rev, cwd=None, check=True):
    result = jj("log", "--no-graph", "-r", rev, "-T", 'commit_id ++ "\\n"', cwd=cwd, check=check)
    values = result.stdout.splitlines()
    if not result.returncode and len(values) == 1:
        return values[0]
    if check:
        raise Failure(f"{rev}: expected a single commit, found {len(values)}")
    return None


def log(revs, cwd=None):
    return records(jj("log", "--no-graph", "-r", revs, "-T", 'json(self) ++ "\\n"', cwd=cwd))


def range_of(base, head, exclude=()):
    return f"({base}..{head})" + "".join(f" ~ ::{sha}" for sha in exclude)


def description(base, head, exclude=()):
    return "\n".join(row["description"] for row in log(range_of(base, head, exclude)))


def ancestor(base, head):
    return bool(log(f"{base} & ::{head}"))


def merge_base(base, head):
    return commit(f"fork_point({base} | {head})")


def parents(rev, cwd=None):
    rows = log(rev, cwd)
    if len(rows) != 1:
        raise Failure(f"{rev}: expected exactly one commit")
    return rows[0]["parents"]


def fileset(path, exact_path=True):
    return ("root-file:" if exact_path else "root:") + json.dumps(path, ensure_ascii=False)


def entries(rev, *paths, cwd=None):
    template = 'json(path) ++ "\\t" ++ file_type ++ "\\t" ++ if(executable, "x", "") ++ "\\n"'
    rows = jj("file", "list", "-r", rev, "-T", template,
              *(fileset(path, False) for path in paths), cwd=cwd).stdout
    return {json.loads(path): mode(kind, executable)
            for path, kind, executable in (line.split("\t") for line in rows.split("\n") if line)}


def mode(kind, executable):
    return {"file": "100755" if executable else "100644", "symlink": "120000",
            "git-submodule": "160000"}.get(kind, "conflict" if kind == "conflict" else "000000")


def show(rev, path, cwd=None, missing=""):
    listed = entries(rev, path, cwd=cwd)
    if not listed:
        return missing
    if listed.get(path) not in ("100644", "100755"):
        raise Failure(f"{rev}:{path} is not a regular file")
    return jj("file", "show", "-r", rev, fileset(path), cwd=cwd).stdout


def diff_entries(base, head, cwd=None):
    return tree_diff("--from", base, "--to", head, cwd=cwd)


def tree_diff(*revisions, cwd=None):
    def entry(side):
        return (f'json({side}.path()) ++ "\\t" ++ {side}.file_type() ++ "\\t" ++ '
                f'if({side}.executable(), "x", "") ++ "\\t" ++ '
                f'if({side}.normal_value(), {side}.normal_value(), "")')
    template = f'status_char ++ "\\t" ++ {entry("source")} ++ "\\t" ++ {entry("target")} ++ "\\n"'
    raw = jj("diff", *revisions, "-T", template, cwd=cwd).stdout
    for line in filter(None, raw.split("\n")):
        status, src, old_kind, old_x, old_id, dst, new_kind, new_x, new_id = line.split("\t")
        yield status, json.loads(src), json.loads(dst), mode(old_kind, old_x), mode(new_kind, new_x), old_id, new_id


def diff_paths(base, head, cwd=None):
    return {path for _, src, dst, *_ in diff_entries(base, head, cwd) for path in (src, dst)}


def raw_diff(base, head):
    """Canonical raw entries used by existing review receipts, without rename detection."""
    zero = "0" * len(base)
    rows = {}
    for status, src, dst, old, new, old_id, new_id in diff_entries(base, head):
        if "conflict" in (old, new):
            raise Failure(f"cannot fingerprint conflicted path {dst}")
        if status == "R":
            rows[src] = f":{old} 000000 {old_id} {zero} D"
        if status in ("R", "C"):
            old, old_id, status = "000000", "", "A"
        elif status == "M" and old[:3] != new[:3]:
            status = "T"
        rows[dst] = f":{old} {new} {old_id or zero} {new_id or zero} {status}"
    return "".join(f"{rows[path]}\0{path}\0" for path in sorted(rows))


def merged_delta(live, proposed):
    """Compare a native auto-merge of both ranges with the live tree."""
    base = merge_base(live, proposed)

    def targets(diff):
        out = {}
        for status, src, dst, _, mode, _, oid in diff:
            if status == "R":
                out[src] = ("000000", "")
            out[dst] = (mode, oid)
        return out

    landed = targets(diff_entries(base, live))
    merged = targets(tree_diff("-r", f"{base}..{live} | {base}..{proposed}"))
    return ({name for name in landed.keys() | merged.keys() if landed.get(name) != merged.get(name)},
            any(mode == "conflict" for mode, _ in merged.values()))


def patch_lines(base, head, path=None):
    paths = [] if path is None else [fileset(path)]
    return jj("diff", "--git", "--context", "0", "--from", base, "--to", head, *paths).stdout.split("\n")


def symlink_target(rev, path):
    lines = patch_lines("root()", rev, path)
    start = next((i for i, line in enumerate(lines) if line.startswith("@@ ")), None)
    if start is None:
        raise Failure(f"cannot read symlink {path} at {rev}")
    body = lines[start + 1:]
    target = "\n".join(line[1:] for line in body if line.startswith("+"))
    return target if r"\ No newline at end of file" in body else target + "\n"


def untracked(path, cwd):
    """Probe one existing path using JJ's ignore and untracked-file handling."""
    if jj("sparse", "list", cwd=cwd).stdout.strip() != ".":
        raise Failure(f"cannot verify ignores for {path} in a sparse workspace")
    result = jj("--config", 'snapshot.auto-track="none()"', "status", fileset(path),
                cwd=cwd, snapshot=True)
    return "Untracked paths:" in result.stdout or "Untracked paths:" in result.stderr


def fetch(branch, remote="origin", cwd=None):
    jj("--config", "git.abandon-unreachable-commits=false", "git", "fetch",
       "--remote", exact(remote), "--branch", exact(branch), cwd=cwd)
    return commit(remote_ref(branch, remote), cwd=cwd)


def diff_stats(base, head):
    """Count each old and new pathname separately, even for renames."""
    for path, edits in text_deltas(base, head).items():
        if edits is None:
            yield None, None, path
        else:
            yield sum(sign == "+" for sign, _ in edits), sum(sign == "-" for sign, _ in edits), path


def text_deltas(base, head, changes=None):
    """Read the actual old and new text at each path, without copy/rename folding."""
    modes = {}
    for status, source, target, old, new, *_ in (diff_entries(base, head) if changes is None else changes):
        if status == "R":
            modes[source] = (old, "000000")
        modes[target] = ("000000" if status in ("R", "C") else old, new)

    def contents(rev, path, file_mode):
        return jj("file", "show", "-r", rev, fileset(path)).stdout if file_mode != "000000" else ""

    def lines(text):
        parts = text.split("\n")
        return [line + "\n" for line in parts[:-1]] + ([parts[-1]] if parts[-1] else [])

    result = {}
    for path, (old, new) in sorted(modes.items()):
        if any(m not in ("000000", "100644", "100755") for m in (old, new)):
            result[path] = None
            continue
        before, after = contents(base, path, old), contents(head, path, new)
        if "\0" in before or "\0" in after:
            result[path] = None
            continue
        old_lines, new_lines = lines(before), lines(after)
        edits = []
        for tag, a, b, c, d in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes():
            if tag != "equal":
                edits.extend(("-", line.removesuffix("\n")) for line in old_lines[a:b])
                edits.extend(("+", line.removesuffix("\n")) for line in new_lines[c:d])
        result[path] = edits
    return result


def source_remote(url, name):
    known = remotes()
    if known.get(name) == url:
        return name
    if name in known:
        raise Failure(f"remote {name} already names another repository")
    jj("git", "remote", "add", name, url)
    return name


def bookmarks(cwd=None, at=None):
    template = 'if(!remote, json(name) ++ "\\t" ++ if(normal_target, normal_target.commit_id(), "") ++ "\\n")'
    flags = ["--at-operation", at] if at else []
    rows = jj(*flags, "bookmark", "list", "-T", template, cwd=cwd).stdout
    return {json.loads(name): sha for name, sha in (line.split("\t") for line in rows.split("\n") if line)}


def push_default(branch, base, head):
    """Advance only a compatible local bookmark, using JJ's remote lease."""
    local = bookmarks().get(branch)
    if not ancestor(base, head) or commit(remote_ref(branch)) != base or local not in (None, base, head):
        raise Failure(f"bookmark {branch} or its expected origin tip moved")
    sign = jj("config", "get", "revsets.git-sign-on-push").stdout.strip()
    if log(f"({range_of(base, head)}) & ({sign})"):
        raise Failure("sign the commit before adoption so the pushed revision matches its receipts")
    jj("bookmark", "track", branch, "--remote", "origin")
    jj("bookmark", "set", branch, "-r", head)
    operation = jj("op", "log", "--no-graph", "-n", "1", "-T", "id").stdout.strip()
    pinned = jj("--at-operation", operation, "log", "--no-graph", "-r", remote_ref(branch), "-T", "commit_id")
    if bookmarks(at=operation).get(branch) != head or pinned.stdout != base:
        raise Failure(f"bookmark {branch} or its expected origin tip moved before push")
    jj("--at-operation", operation, "--config", 'revsets.git-sign-on-push="none()"',
       "git", "push", "--remote", "origin", "--bookmark", exact(branch))


def temp_root(cwd=None):
    return ensure_temp_root(root(cwd))


def verified_temp_root(cwd=None):
    workspace = root(cwd)
    directory = ensure_temp_root(workspace)
    if entries("@", ".tmp", cwd=workspace):
        raise Failure(f"temporary directory contains tracked files: {directory}")
    fd, marker = tempfile.mkstemp(prefix="afg-ignore-", dir=directory)
    os.close(fd)
    try:
        if untracked(os.path.relpath(marker, workspace), workspace):
            raise Failure(f"temporary directory is not ignored by JJ: {directory}")
    finally:
        os.unlink(marker)
    return directory


def local_temp_root():
    workspace = root(check=False)
    return temp_root(workspace) if workspace else ensure_temp_root(os.path.realpath(os.getcwd()))


def ensure_temp_root(directory):
    path = os.path.join(directory, ".tmp")
    if os.path.islink(path):
        raise Failure(f"temporary root is a symlink: {path}")
    os.makedirs(path, mode=0o700, exist_ok=True)
    return path


def add_workspace(survivor, directory, slug, *revisions):
    stamp = date.today().strftime("%Y%m%d")
    stem = f"{stamp}-{slug}"
    names = {name for name, _, _ in workspaces(survivor)}
    name, number = stem, 1
    while name in names or os.path.lexists(os.path.join(directory, name)):
        number += 1
        name = f"{stem}-{number}"
    dest = os.path.join(directory, name)
    resolved = [commit(revision, cwd=survivor) for revision in revisions]
    jj("--config", 'snapshot.auto-track="none()"', "workspace", "add", "--colocate",
       "--sparse-patterns=full", "--name", name,
       *(arg for revision in resolved for arg in ("--revision", revision)), dest,
       cwd=survivor, snapshot=True)
    status = jj("git", "colocation", "status", cwd=dest)
    if "is currently colocated with Git." not in status.stdout + status.stderr:
        raise Failure(f"workspace colocation could not be verified: {name} at {dest}")
    if parents("@", cwd=dest) != resolved:
        raise Failure(f"workspace {name} at {dest} has unexpected parents")
    return dest


def workspace_extras(tree, tracked):
    """Include ignored files and directories; never follow a directory symlink."""
    directories = {parent for name in tracked for parent in prefixes(name)}
    extra = set()
    def cannot_walk(error):
        raise Failure(str(error))

    for here, dirs, files in os.walk(tree, followlinks=False, onerror=cannot_walk):
        for name in [*dirs, *files]:
            path = os.path.relpath(os.path.join(here, name), tree)
            if path in (".git", ".jj"):
                continue
            if path not in tracked and path not in directories:
                extra.add(path)
        if here == tree:
            dirs[:] = [name for name in dirs if name not in (".git", ".jj")]
    return sorted(extra)


def text_patch(text, tree):
    """Accept only Git-format text hunks against regular workspace paths."""
    path = None
    headers = set()
    remaining = [0, 0]
    seen_hunk = False
    for line in text.split("\n"):
        if any(remaining):
            if line == r"\ No newline at end of file":
                continue
            sign = line[:1]
            if sign not in (" ", "-", "+"):
                return False
            remaining[0] -= sign != "+"
            remaining[1] -= sign != "-"
            if min(remaining) < 0:
                return False
            continue
        if line == r"\ No newline at end of file" or line == "":
            continue
        if line.startswith("diff --git "):
            match = re.fullmatch(r"diff --git a/([^\x00-\x1f\x7f\\]+) b/\1", line)
            if not match:
                return False
            path = match[1]
            if any(part.lower() in ("", ".", "..", ".jj", ".git") for part in path.split("/")):
                return False
            if any(os.path.islink(os.path.join(tree, part)) for part in [path, *prefixes(path)]):
                return False
            headers.clear()
        elif path and line.startswith(("--- ", "+++ ")):
            sign, name = line[:3], line[4:]
            if name not in ("/dev/null", ("a/" if sign == "---" else "b/") + path) or sign in headers:
                return False
            headers.add(sign)
        elif path and re.fullmatch(r"(?:new file mode|deleted file mode) 100644|index [0-9a-f]+\.\.[0-9a-f]+(?: 100(?:644|755))?", line):
            continue
        elif len(headers) == 2 and (match := re.fullmatch(r"@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@.*", line)):
            remaining = [int(match[i]) if match[i] is not None else 1 for i in (1, 2)]
            seen_hunk = True
        else:
            return False
    return seen_hunk and not any(remaining)


def prefixes(path):
    parent = os.path.dirname(path)
    while parent:
        yield parent
        parent = os.path.dirname(parent)


def snapshot(tree, auto_track="none()"):
    jj("--config", f"snapshot.auto-track={json.dumps(auto_track)}", "util", "snapshot",
       cwd=tree, snapshot=True)
    return commit("@", cwd=tree)


def remove_workspace(survivor, tree, expected=None):
    """Remove an owned workspace only after verifying both registration and contents."""
    registered = [(name, target) for name, path, target in workspaces(survivor) if path == tree]
    if not registered or tree == survivor:
        raise Failure(f"cannot verify workspace ownership at {tree}")
    [(name, target)] = registered
    live = snapshot(tree)
    tracked = entries(live, cwd=tree)
    extras = workspace_extras(tree, tracked)
    if extras or "conflict" in tracked.values() or live != target["commit_id"] or (expected and live != expected):
        raise Failure(f"retained workspace {name} at {tree}: changed or extra files: {extras[:10]}")
    jj("--config", 'snapshot.auto-track="none()"', "workspace", "remove", name,
       cwd=survivor, snapshot=True)
    if os.path.lexists(tree) or any(n == name for n, _, _ in workspaces(survivor)):
        raise Failure(f"incomplete removal of workspace {name} at {tree}")


def gh(args, cwd=None, timeout=180):
    cwd = root(cwd)
    env = clean_env()
    for key in ("GH_REPO", "GH_FORCE_TTY", "CLICOLOR_FORCE", "FORCE_COLOR"):
        env.pop(key, None)
    env.update(GIT_DIR=git_root(cwd), NO_COLOR="1", GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1")
    return process(["gh", *args], cwd, env, timeout)
