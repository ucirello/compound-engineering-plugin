"""Native repository facts shared by AFG's policy and reporting tools."""
import hashlib
import json
import os
import re
import subprocess
from datetime import date


def root(folder=None):
    path = os.path.realpath(folder or os.getcwd())
    while not os.path.isdir(os.path.join(path, ".jj")):
        parent = os.path.dirname(path)
        if parent == path:
            raise OSError("not inside a Jujutsu workspace")
        path = parent
    return path


def jj(*args, cwd=None, check=True, snapshot=False, env=None, auto_track=True, quiet=True):
    command = ["jj", "--no-pager", "--color=never"]
    if quiet:
        command.append("--quiet")
    if not snapshot:
        command.append("--ignore-working-copy")
    if not auto_track:
        command.extend(("--config", 'snapshot.auto-track="none()"'))
    clean_env = dict(os.environ if env is None else env)
    for key in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        clean_env.pop(key, None)
    try:
        p = subprocess.run([*command, *args], cwd=root(cwd), env=clean_env, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired as e:
        raise OSError(f"jj {' '.join(args[:3])} timed out") from e
    p.stdout, p.stderr = (x.decode("utf-8", "surrogateescape") for x in (p.stdout, p.stderr))
    if check and p.returncode:
        raise OSError(f"jj {' '.join(args[:3])}: {p.stderr.strip()}")
    return p


def gh_env(cwd=None):
    return {"GIT_DIR": jj("git", "root", cwd=cwd).stdout.rstrip("\n")}


def log(revset, template='commit_id ++ "\\n"', **kwargs):
    return jj("log", "--no-graph", "-r", revset, "-T", template, **kwargs).stdout


def rev(revset, **kwargs):
    ids = log(revset, **kwargs).splitlines()
    if len(ids) != 1:
        raise OSError(f"{revset}: expected exactly one revision, found {len(ids)}")
    return ids[0]


def known(sha, **kwargs):
    return bool(re.fullmatch(r"[a-f0-9]{40}", sha)) and log(sha, check=False, **kwargs).strip() == sha


def ancestor(base, head):
    return bool(log(f"{base} & ::{head}").strip())


def merge_base(base, head):
    return rev(f"heads(::{base} & ::{head})")


def merge_preview(left, right):
    if ancestor(left, right):
        return changed_files(left, right)
    if ancestor(right, left):
        return set()
    merges = f"children({left}) & children({right})"
    before = set(log(merges).splitlines())
    preview = jj("new", "--no-edit", "--no-integrate-operation", left, right, quiet=False)
    operation = re.search(r"Operation left uncommitted because --no-integrate-operation was requested: ([0-9a-f]+)",
                          preview.stdout + preview.stderr)
    if not operation:
        raise OSError("cannot identify the isolated merge-preview operation")
    at = "--at-operation=" + operation[1]
    after = set(jj(at, "log", "--no-graph", "-r", merges, "-T", r'commit_id ++ "\n"').stdout.splitlines())
    if len(after - before) != 1:
        raise OSError("cannot identify the isolated merge-preview revision")
    head = (after - before).pop()
    if jj(at, "log", "--no-graph", "-r", f"{head} & conflicts()", "-T", "commit_id").stdout:
        return None
    fields = r'source.path() ++ "\0" ++ target.path() ++ "\0"'
    return set(jj(at, "diff", "--from", left, "--to", head, "-T", fields).stdout.split("\0")) - {""}


def parents(sha, **kwargs):
    return log(sha, 'parents.map(|p| p.commit_id()).join("\\n")', **kwargs).splitlines()


def origin():
    return remote_url("origin")


def remote_url(remote, cwd=None):
    for row in jj("git", "remote", "list", cwd=cwd).stdout.splitlines():
        name, _, url = row.partition(" ")
        if name == remote:
            return url.removesuffix(" (fetch)").strip()
    return ""


def fetch(branch, remote="origin"):
    symbol = json.dumps(branch) + "@" + json.dumps(remote)
    jj("git", "fetch", "--remote", "exact:" + json.dumps(remote), "--branch", "exact:" + json.dumps(branch),
       "--config", "git.abandon-unreachable-commits=false")
    return rev(symbol)


def ensure_remote(url, prefix):
    name = f"{prefix}-{hashlib.sha256(url.encode()).hexdigest()[:16]}"
    existing = remote_url(name)
    if existing and existing != url:
        raise OSError(f"remote {name} points to another repository")
    if not existing:
        jj("git", "remote", "add", name, url)
    return name


def literal(path):
    return "file:" + json.dumps(path)


def file_at(revision, path, **kwargs):
    return jj("file", "show", "-r", revision, "--", literal(path), **kwargs).stdout


def entries(revision, *paths, exact=False, **kwargs):
    fields = r'path ++ "\0" ++ file_type ++ "\0" ++ if(executable, "1", "0") ++ "\0"'
    args = ["file", "list", "-r", revision, "-T", fields]
    matches = [literal(path) if exact else "root:" + json.dumps(path) for path in paths]
    out = jj(*args, "--", *matches, **kwargs).stdout.split("\0")
    return {path: mode(kind, executable) for path, kind, executable in zip(out[::3], out[1::3], out[2::3])}


def mode(kind, executable):
    if kind == "file":
        return "100755" if executable == "1" else "100644"
    return {"symlink": "120000", "git-submodule": "160000", "tree": "040000", "": "000000"}.get(kind, "conflict")


def diff_entries(base, head, *paths, **kwargs):
    fields = r'''source.path() ++ "\0" ++ target.path() ++ "\0" ++ status_char ++ "\0"
        ++ source.file_type() ++ "\0" ++ if(source.executable(), "1", "0") ++ "\0"
        ++ target.file_type() ++ "\0" ++ if(target.executable(), "1", "0") ++ "\0"
        ++ if(source.normal_value(), source.normal_value().object_id()) ++ "\0"
        ++ if(target.normal_value(), target.normal_value().object_id()) ++ "\0"'''
    out = jj("diff", "--from", base, "--to", head, "-T", fields, "--", *map(literal, paths), **kwargs).stdout.split("\0")
    for before, after, status, left, left_x, right, right_x, old, new in zip(*(out[i::9] for i in range(9))):
        yield before, after, status, mode(left, left_x) if old or status != "A" else "000000", \
            mode(right, right_x) if new or status != "D" else "000000", old, new


def tree_diff(base, head, *paths, **kwargs):
    for row in diff_entries(base, head, *paths, **kwargs):
        yield row[:5]


def change_key(base, head):
    """Keep the original no-renames, full-object-ID review receipt fingerprint."""
    rows = []
    zero = "0" * 40
    for before, after, status, left, right, old, new in diff_entries(base, head):
        if left == "conflict" or right == "conflict":
            raise OSError("cannot fingerprint a conflicted change")
        if status == "R":
            rows.append((before, left, "000000", old, zero, "D"))
        if status in ("R", "C", "A"):
            rows.append((after, "000000", right, zero, new, "A"))
        else:
            kind = "T" if status == "M" and left[:3] != right[:3] else status
            rows.append((after, left, right, old or zero, new or zero, kind))
    raw = "".join(f":{left} {right} {old} {new} {status}\0{path}\0"
                  for path, left, right, old, new, status in sorted(rows))
    return hashlib.sha256(raw.encode("utf-8", "surrogateescape")).hexdigest() if raw else None


def changed_files(base, head, **kwargs):
    return {path for before, after, status, _, _ in tree_diff(base, head, **kwargs)
            for path in ((before, after) if status == "R" else (after,))}


def patch(base, head, *paths, **kwargs):
    return jj("diff", "--git", "--context", "0", "--from", base, "--to", head,
              "--", *map(literal, paths), **kwargs).stdout


def line_changes(base, head, path=None):
    """Yield no-renames content changes, matching the paths on each side of the comparison."""
    for before, after, status, left, right in tree_diff(base, head, *([path] if path is not None else [])):
        if path is not None and path not in (before, after):
            continue
        if status in ("R", "C"):
            sides = [(head, after, "+", right)]
            if status == "R":
                sides.insert(0, (base, before, "-", left))
            for revision, name, sign, mode in sides:
                if (path is None or path == name) and mode in ("100644", "100755"):
                    content = file_at(revision, name)
                    if content and "\0" not in content[:8000]:
                        for line in content.removesuffix("\n").split("\n"):
                            yield sign, line
            continue
        in_hunk = False
        for line in patch(base, head, after).split("\n"):
            if line.startswith("diff --git "):
                in_hunk = False
            elif line.startswith("@@ "):
                in_hunk = True
            elif in_hunk and line[:1] in ("+", "-"):
                yield line[0], line[1:]


def stats(base, head):
    for before, path, status, left, right in tree_diff(base, head):
        if left in ("conflict", "120000", "160000") or right in ("conflict", "120000", "160000"):
            yield path, None, None
            continue
        if status in ("R", "C"):
            if status == "R":
                content = file_at(base, before)
                yield before, None if "\0" in content[:8000] else 0, None if "\0" in content[:8000] else line_count(content)
            content = file_at(head, path)
            yield path, None if "\0" in content[:8000] else line_count(content), None if "\0" in content[:8000] else 0
            continue
        diff = patch(base, head, path)
        if any(line.startswith("Binary files ") for line in diff.split("\n")):
            yield path, None, None
            continue
        added = removed = 0
        in_hunk = False
        for line in diff.split("\n"):
            if line.startswith("diff --git "):
                in_hunk = False
            elif line.startswith("@@ "):
                in_hunk = True
            elif in_hunk:
                added += line.startswith("+")
                removed += line.startswith("-")
        yield path, added, removed


def line_count(text):
    return text.count("\n") + bool(text and not text.endswith("\n"))


def workspaces(cwd=None):
    fields = r'''name ++ "\0" ++ root ++ "\0" ++ target.commit_id() ++ "\0"
        ++ target.parents().map(|p| p.commit_id()).join(" ") ++ "\0" ++ if(target.empty(), "1", "0") ++ "\0"'''
    out = jj("workspace", "list", "-T", fields, cwd=cwd).stdout.split("\0")
    for name, path, commit, parent_ids, empty in zip(*(out[i::5] for i in range(5))):
        yield {"name": name, "worktree": path, "HEAD": parent_ids if empty == "1" and len(parent_ids.split()) == 1 else commit}


def bookmarks(cwd=None):
    fields = r'if(!remote, name ++ "\0" ++ if(normal_target, normal_target.commit_id()) ++ "\0")'
    out = jj("bookmark", "list", "-T", fields, cwd=cwd).stdout.split("\0")
    return dict(zip(out[::2], out[1::2]))


def main_workspace(cwd=None):
    here = root(cwd)
    backend = gh_env(here)["GIT_DIR"]
    for marker in (".git", os.path.join(".jj", "repo", "store", "git")):
        suffix = os.sep + marker
        if backend.endswith(suffix):
            home = os.path.realpath(backend[:-len(suffix)])
            if any(w["worktree"] == home for w in workspaces(here)):
                return home
    default = next((w["worktree"] for w in workspaces(here) if w["name"] == "default" and w["worktree"]), None)
    if default:
        return default
    raise OSError("cannot establish the repository's registered main workspace")


def temp_root(cwd=None):
    parent = root(cwd)
    tmp = os.path.join(parent, ".tmp")
    if os.path.islink(tmp) or entries("@", ".tmp", cwd=parent):
        raise OSError("workspace .tmp is a link or holds tracked files")
    if not ignored(parent, tmp, directory=True):
        raise OSError("workspace .tmp is not covered by .gitignore or the backend's local excludes")
    os.makedirs(tmp, exist_ok=True)
    return tmp


def scheduler_home():
    return os.path.abspath(os.path.join(os.environ.get("ROCKETCLAW_HOME") or os.path.expanduser("~/.rocketclaw"), "afg"))


def atomic_temp_dir(path):
    folder = os.path.dirname(os.path.abspath(path))
    try:
        workspace = root(folder)
    except OSError:
        tmp = os.path.join(folder, ".tmp")
        if os.path.islink(tmp):
            raise OSError(f"unsafe scratch directory: {tmp}")
        os.makedirs(tmp, mode=0o700, exist_ok=True)
        return tmp
    return temp_root(workspace)


def ignored(workspace, path, directory=False):
    """File-local ignore rules sufficient to prove a path is ignored without snapshotting it."""
    relative = os.path.relpath(path, workspace)
    if relative == ".." or relative.startswith(".." + os.sep):
        return False
    parts = relative.split(os.sep)
    rules = [(0, os.path.join(gh_env(workspace)["GIT_DIR"], "info", "exclude"))]
    for index in range(len(parts)):
        rules.append((index, os.path.join(workspace, *parts[:index], ".gitignore")))
        ignored_here = False
        for offset, filename in rules:
            try:
                if os.path.islink(filename):
                    continue
                with open(filename, encoding="utf-8", errors="surrogateescape") as stream:
                    lines = stream.read().splitlines()
            except FileNotFoundError:
                continue
            candidate = "/".join(parts[offset:index + 1])
            for line in lines:
                negative = line.startswith("!")
                pattern = line[1:] if negative else line
                if not pattern or pattern.startswith("#"):
                    continue
                # Unsupported patterns may undo proof of an earlier positive match.
                if "\\" in pattern or any(char in pattern for char in "[]") or pattern.endswith(" "):
                    if negative:
                        ignored_here = False
                    continue
                if pattern.endswith("/") and index == len(parts) - 1 and not directory:
                    continue
                pattern = pattern.rstrip("/")
                value = candidate if "/" in pattern else parts[index]
                glob = re.escape(pattern.lstrip("/"))
                glob = glob.replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*")
                glob = glob.replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
                if re.fullmatch(glob, value):
                    ignored_here = not negative
        if ignored_here:
            # An excluded ancestor prevents descent into that directory.
            return True
    return False


def add_workspace(source, parent, slug, base, day=None, env=None):
    stem = f"{day or date.today():%Y%m%d}-{slug}"
    names = {w["name"] for w in workspaces(source)}
    name, counter = stem, 2
    while name in names or os.path.lexists(os.path.join(parent, name)):
        name = f"{stem}-{counter}"
        counter += 1
    tree = os.path.join(parent, name)
    jj("workspace", "add", "--colocate", "--name", name, "--revision", base, tree,
       cwd=source, env=env, snapshot=True, auto_track=False)
    p = jj("git", "colocation", "status", cwd=tree, env=env)
    record = {"name": name, "worktree": tree, "HEAD": base}
    if " is currently colocated with Git." not in p.stdout or record not in workspaces(source):
        raise OSError(f"could not verify colocation, name and base for {tree}; preserved for recovery")
    return name, tree


def extra_paths(tree, tracked):
    extras = []
    for folder, dirs, files in os.walk(tree, followlinks=False):
        if folder == tree:
            dirs[:] = [name for name in dirs if name not in (".jj", ".git")]
            files = [name for name in files if name not in (".jj", ".git")]
        for name in files + dirs:
            path = os.path.join(folder, name)
            relative = os.path.relpath(path, tree)
            if relative in tracked or any(p.startswith(relative + "/") for p in tracked):
                continue
            extras.append(relative)
            if name in dirs:
                dirs.remove(name)
    return extras


def remove_workspace(source, name, tree, *, head, dry_run=False, disposable_outputs=False):
    if tree != os.path.realpath(tree) or source == tree or source.startswith(tree + os.sep):
        raise OSError(f"unsafe workspace removal from {source}: {tree}")
    record = {"name": name, "worktree": tree, "HEAD": head}
    if record not in workspaces(source) or root(tree) != tree:
        raise OSError(f"cannot confirm registration and head for {tree}")
    current = rev("@", cwd=tree, snapshot=not dry_run, auto_track=False)
    changes = list(tree_diff(head, current, cwd=tree))
    tracked = entries(current, cwd=tree)
    extras = extra_paths(tree, tracked)
    if changes or "conflict" in tracked.values() or (extras and not disposable_outputs):
        raise OSError(f"workspace has changes, conflicts, or additional files: {tree}; preserved for recovery")
    if dry_run:
        return
    jj("workspace", "remove", "--", name, cwd=source, snapshot=True, auto_track=False)
    if os.path.lexists(tree) or any(w["name"] == name for w in workspaces(source)):
        raise OSError(f"JJ did not fully remove {tree}; preserved remaining state")
