"""Exact revision, workspace, and transport operations shared by AFG's commands."""
import json
import os
import re
import subprocess
from pathlib import Path


def root(cwd=None):
    here = Path(cwd or os.getcwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / ".jj").is_dir():
            return str(folder)
    raise OSError("no JJ workspace here")


def call(*args, cwd=None, check=True, timeout=180, snapshot=False):
    flags = [] if snapshot else ["--ignore-working-copy"]
    result = subprocess.run(["jj", "--no-pager", "--color=never", *flags, *args],
                            cwd=root(cwd), capture_output=True, timeout=timeout)
    result.stdout, result.stderr = (data.decode("utf-8", "surrogateescape")
                                    for data in (result.stdout, result.stderr))
    if check and result.returncode:
        raise OSError(f"jj {' '.join(args[:3])}: {result.stderr.strip()}")
    return result


def gh_env(cwd=None):
    p = call("git", "root", cwd=cwd)
    return {"GIT_DIR": p.stdout.rstrip("\r\n")}


def literal(path):
    return "file:" + json.dumps(path, ensure_ascii=False)


def log(revs, template="commit_id ++ \"\\n\"", *, limit=None, cwd=None, check=True, operation=None):
    count = [] if limit is None else ["-n", str(limit)]
    at = [] if operation is None else ["--at-operation", operation]
    return call(*at, "log", "--no-graph", "-r", revs, "-T", template, *count, cwd=cwd, check=check).stdout


def revision(rev, *, cwd=None, check=True, operation=None):
    ids = log(rev, cwd=cwd, check=check, operation=operation).splitlines()
    if len(ids) != 1:
        if check:
            raise OSError(f"{rev!r} does not identify a single JJ revision")
        return ""
    return ids[0]


def parents(rev, *, cwd=None):
    return log(rev, 'parents.map(|p| p.commit_id()).join(" ")', cwd=cwd).split()


def ancestor(base, head, *, cwd=None):
    return bool(log(f"({base}) & ::({head})", cwd=cwd))


def merge_base(base, head):
    return revision(f"heads(::({base}) & ::({head}))")


def show(rev, path, *, cwd=None, check=True):
    result = call("file", "show", "-r", rev, "--", literal(path), cwd=cwd, check=check)
    if result.stderr and check:
        raise OSError(f"cannot read {path} at {rev}: {result.stderr.strip()}")
    return result.stdout


def link_target(rev, path):
    # JJ's file-show command only reads regular files. A Git-format diff from
    # the empty root presents the stored symlink target without following it.
    patch = diff("root()", rev, "--git", "--context", "0", "--", literal(path))
    lines = patch_lines(patch)
    if not lines or any(sign != "+" for sign, _ in lines):
        raise OSError(f"cannot read symlink {path} at {rev}")
    return "\n".join(text for _, text in lines)


def scratch(location):
    directory = os.path.join(location, ".tmp")
    if os.path.islink(directory):
        raise OSError(f"scratch path is a symlink: {directory}")
    os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def scratch_near(destination):
    folder = os.path.dirname(os.path.abspath(destination))
    try:
        location = root(folder)
    except OSError:
        location = folder
    return scratch(location)


def explicitly_ignored(top, path):
    """Prove a literal exclude for private data without letting JJ snapshot it.

    If a relevant ignore file contains syntax this check cannot prove safe,
    the caller treats the file as loose and can keep it outside a workspace.
    """
    parts = path.split("/")
    components = [(top, 0)]
    components.extend((os.path.join(top, *parts[:i]), i) for i in range(1, len(parts)))
    ignore_files = [(os.path.join(directory, ".gitignore"), index) for directory, index in components]
    git_dir = call("git", "root", cwd=top, check=False)
    if not git_dir.returncode:
        ignore_files.insert(0, (os.path.join(git_dir.stdout.strip(), "info", "exclude"), 0))
    proved = False
    for source, index in ignore_files:
        try:
            with open(source, encoding="utf-8") as stream:
                patterns = stream.read().splitlines()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError):
            return False
        for pattern in patterns:
            line = pattern.rstrip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("!"):
                # An unknown exception can override an earlier literal exclude.
                proved = False
                continue
            name = line.strip("/")
            if not name or any(char in name for char in "*?[]\\"):
                continue
            suffix = parts[index:]
            candidates = (["/".join(suffix[:end]) for end in range(1, len(suffix) + 1)]
                          if "/" in name or line.startswith("/") else suffix)
            if line.endswith("/"):
                candidates = candidates[:-1]
            proved |= name in candidates
    return proved


def files(rev, paths=(), *, cwd=None):
    template = 'path ++ "\\0" ++ file_type ++ "\\0" ++ executable ++ "\\0"'
    fields = call("file", "list", "-r", rev, "-T", template, "--",
                  *(literal(p) for p in paths), cwd=cwd).stdout.split("\0")
    return [tuple(fields[i:i + 3]) for i in range(0, len(fields) - 1, 3)]


def mode(kind, executable):
    if kind == "file":
        return "100755" if executable == "true" else "100644"
    return {"symlink": "120000", "git-submodule": "160000", "absent": "000000", "": "000000"}.get(kind, "unknown")


def diff(base, head, *args, cwd=None):
    return call("diff", "--from", base, "--to", head, *args, cwd=cwd).stdout


def entries(base, head, *, cwd=None):
    template = ('status ++ "\\0" ++ source.path() ++ "\\0" ++ target.path() ++ "\\0"'
                ' ++ source.file_type() ++ "\\0" ++ source.executable() ++ "\\0"'
                ' ++ target.file_type() ++ "\\0" ++ target.executable() ++ "\\0"')
    fields = diff(base, head, "-T", template, cwd=cwd).split("\0")
    return [(status, old, new, mode(old_type, old_exec), mode(new_type, new_exec))
            for status, old, new, old_type, old_exec, new_type, new_exec
            in (fields[i:i + 7] for i in range(0, len(fields) - 1, 7))]


def names(base, head, *, deleted=False, cwd=None):
    return sorted({path for status, old, new, _, _ in entries(base, head, cwd=cwd)
                   for path in ((old,) if deleted else (new,) if status == "copied" else (old, new)) if path
                   and (not deleted or status in ("removed", "renamed"))})


def path_patches(base, head, only=None):
    """Render no-rename effects, including both sides of a moved file."""
    after = {}
    before = {}
    for status, old, new, _, _ in entries(base, head):
        if status == "renamed":
            before[old] = base
            after[new] = head
        elif status == "copied":
            after[new] = head
    paths = names(base, head) if only is None else [only]
    for path in paths:
        if path in before or path in after:
            old = before.get(path, "root()")
            new = after.get(path, "root()")
        else:
            old, new = base, head
        yield path, diff(old, new, "--git", "--context", "0", "--", literal(path))


def changed_lines(base, head, path=None):
    return [line for _, patch in path_patches(base, head, path) for line in patch_lines(patch)]


def patch_lines(patch):
    out, in_hunk = [], False
    for line in patch.split("\n"):
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line[:1] in ("+", "-"):
            out.append((line[0], line[1:]))
    return out


def numstat(base, head):
    # Count actual hunk lines from the selected two-revision range, never per-commit totals.
    result = []
    for path, patch in path_patches(base, head):
        binary = any(line.startswith("Binary files ") for line in patch.split("\n"))
        lines = patch_lines(patch)
        result.append((path, None if binary else sum(sign == "+" for sign, _ in lines),
                       None if binary else sum(sign == "-" for sign, _ in lines)))
    return result


def workspaces(cwd=None):
    template = ('name ++ "\\0" ++ root ++ "\\0" ++ target.commit_id() ++ "\\0"'
                ' ++ target.parents().map(|p| p.commit_id()).join(" ") ++ "\\0" ++ target.empty() ++ "\\0"')
    fields = call("workspace", "list", "-T", template, cwd=cwd).stdout.split("\0")
    return [tuple(fields[i:i + 5]) for i in range(0, len(fields) - 1, 5)]


def main_root(cwd=None):
    # The main workspace owns the repo store; linked workspaces contain a pointer instead.
    candidates = [path for _, path, *_ in workspaces(cwd) if os.path.isdir(os.path.join(path, ".jj", "repo", "store"))]
    if len(candidates) != 1:
        raise OSError("cannot identify the main JJ workspace")
    return candidates[0]


def origin(cwd=None):
    return remotes(cwd).get("origin", "")


def remotes(cwd=None):
    return dict(line.split(" ", 1) for line in call("git", "remote", "list", cwd=cwd).stdout.splitlines())


def remote_revision(branch, remote="origin", *, cwd=None, check=True, operation=None):
    return revision(f"remote_bookmarks(exact:{json.dumps(branch)}, remote=exact:{json.dumps(remote)})",
                    cwd=cwd, check=check, operation=operation)


def fetch(branch, remote="origin", *, url=None, cwd=None):
    if url is not None:
        existing = remotes(cwd).get(remote)
        if existing is None:
            call("git", "remote", "add", remote, url, cwd=cwd)
        elif existing != url:
            raise OSError(f"remote {remote} already points somewhere else")
    call("git", "fetch", "--remote", "exact:" + remote, "--branch", "exact:" + branch,
         "--config", "git.abandon-unreachable-commits=false", cwd=cwd)
    return remote_revision(branch, remote, cwd=cwd)


def add_workspace(source, destination, rev):
    name = os.path.basename(destination)
    call("workspace", "add", "--colocate", "--name", name, "--revision", rev, destination,
         cwd=source, snapshot=True)
    verify_colocation(destination)


def verify_colocation(destination):
    result = call("git", "colocation", "status", cwd=destination)
    status = result.stdout + result.stderr
    if not re.search(r"\bcolocated\b", status, re.I) or re.search(r"\bnot\b", status, re.I):
        raise OSError(f"cannot verify colocation of {destination}: {status.strip()}")


def remove_workspace(source, destination, identity):
    """Only remove the exact registration this process previously verified."""
    name = os.path.basename(destination)
    workspace = next((row for row in workspaces(source) if row[0] == name), None)
    if not workspace or workspace[1] != destination or root(source) == destination:
        raise OSError(f"cannot verify owned workspace {name} at {destination}")
    current = os.stat(destination, follow_symlinks=False)
    if (current.st_dev, current.st_ino) != identity or os.path.islink(destination):
        raise OSError(f"workspace directory identity changed: {destination}")
    call("workspace", "remove", name, cwd=source, snapshot=True)
    if os.path.lexists(destination) or any(row[0] == name for row in workspaces(source)):
        raise OSError(f"workspace removal incomplete: {destination}")
