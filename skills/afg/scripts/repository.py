"""Workspace-scoped repository queries shared by the AFG commands."""

import json
import os
import re
import subprocess
import unicodedata
from datetime import date


def root(cwd=None):
    folder = os.path.realpath(cwd or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(folder, ".jj")):
            result = subprocess.run(["jj", "workspace", "root"], cwd=folder,
                                    capture_output=True, text=True, timeout=60)
            if result.returncode == 0 and result.stdout.strip() == folder:
                return folder
            raise OSError(result.stderr.strip() or f"unverified JJ workspace: {folder}")
        if os.path.lexists(os.path.join(folder, ".git")):
            raise OSError(f"the nearest repository has no JJ workspace: {folder}")
        parent = os.path.dirname(folder)
        if parent == folder:
            raise OSError("no JJ workspace found")
        folder = parent


def jj(*args, cwd=None):
    try:
        return subprocess.run(["jj", "--color=never", *args], cwd=root(cwd),
                              capture_output=True, timeout=60)
    except subprocess.TimeoutExpired as error:
        raise OSError(f"JJ timed out: {' '.join(args[:3])}") from error


def read(*args, cwd=None):
    result = jj("--ignore-working-copy", *args, cwd=cwd)
    if result.returncode:
        raise OSError(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout.decode("utf-8", "surrogateescape")


def scratch(cwd=None):
    directory = root(cwd)
    for part in (".tmp", "rocketclaw", "afg"):
        directory = os.path.join(directory, part)
        if os.path.islink(directory):
            raise OSError(f"scratch directory is a symlink: {directory}")
        os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def atomic_staging(path):
    folder = os.path.dirname(os.path.abspath(path))
    try:
        workspace = root(folder)
    except OSError as error:
        if str(error) != "no JJ workspace found":
            raise
        # Private user state outside any workspace still needs same-filesystem atomic writes.
        directory = os.path.join(folder, ".tmp")
        if os.path.islink(directory):
            raise OSError(f"scratch directory is a symlink: {directory}")
        os.makedirs(directory, mode=0o700, exist_ok=True)
        return directory
    return scratch(workspace)


def workspaces(cwd=None):
    template = r'name ++ "\0" ++ root ++ "\0" ++ target.commit_id() ++ "\0"'
    fields = read("workspace", "list", "-T", template, cwd=cwd).split("\0")[:-1]
    return list(zip(fields[::3], fields[1::3], fields[2::3]))


def main(cwd=None):
    backing = read("git", "root", cwd=cwd).strip()
    for name, path, _ in workspaces(cwd):
        if name == "default" and path and os.path.isdir(path) and read("git", "root", cwd=path).strip() == backing:
            return root(path)
    raise OSError("the repository has no accessible default JJ workspace")


def remotes(cwd=None):
    for line in read("git", "remote", "list", cwd=cwd).splitlines():
        name, _, url = line.partition(" ")
        if name and url:
            yield name, url


def origin(cwd=None):
    return dict(remotes(cwd)).get("origin", "")


def fetch_bookmark(name, remote="origin", cwd=None):
    read("--config", "git.abandon-unreachable-commits=false", "git", "fetch",
         "--remote", f"exact:{remote}", "--branch", f"exact:{name}", cwd=cwd)
    return commit_id(remote_bookmark(name, remote), cwd)


def push_fast_forward(branch, base, head, cwd=None):
    """Push only when the existing local bookmark already names the verified head."""
    local = f"bookmarks(exact:{json.dumps(branch)})"
    if commits(local, cwd=cwd).splitlines() != [head]:
        raise OSError(f"cannot land {head}: the local bookmark {branch} does not point at it")
    if fetch_bookmark(branch, cwd=cwd) != base:
        raise OSError(f"origin/{branch} moved")
    if not commits(f"{base} & ::{head}", cwd=cwd):
        raise OSError(f"{head} is not a fast-forward of origin/{branch}")
    # Pin the view for the push, so a concurrent local move cannot change the payload.
    op = read("op", "log", "-n", "1", "--no-graph", "-T", "id", cwd=cwd)
    view = read(f"--at-op={op}", "log", "--no-graph", "-r", local, "-T", "commit_id", cwd=cwd)
    remote = read(f"--at-op={op}", "log", "--no-graph", "-r", remote_bookmark(branch), "-T", "commit_id", cwd=cwd)
    if view != head or remote != base:
        raise OSError("the push view does not match the verified base and head")
    read(f"--at-op={op}", "git", "push", "--remote", "origin", "--bookmark", f"exact:{branch}", cwd=cwd)


def merge_preview(left, right, cwd=None):
    """Return the files changed by the merge, or None for conflicts."""
    if commits(f"{right} & ::{left}", cwd=cwd):
        return []
    if commits(f"{left} & ::{right}", cwd=cwd):
        return _diff(("--name-only", "--no-renames", "-z", left, right), cwd).split("\0")[:-1]
    before = read("op", "log", "-n", "1", "--no-graph", "-T", "id", cwd=cwd)
    preview = jj(f"--at-op={before}", "--ignore-working-copy", "--no-integrate-operation",
                 "new", "--no-edit", left, right, cwd=cwd)
    details = preview.stderr.decode("utf-8", "replace")
    operation = re.search(r"Operation left uncommitted because --no-integrate-operation was requested: ([0-9a-f]+)",
                          details)
    if preview.returncode or not operation:
        raise OSError(f"cannot preview the parent merge: {details.strip()}")
    revset = f"(children({left}) & children({right})) ~ at_operation({before}, all())"
    template = r'commit_id ++ " " ++ if(conflict, "conflict", "clean") ++ "\n"'
    rows = read(f"--at-op={operation[1]}", "log", "--no-graph", "-r", revset, "-T", template, cwd=cwd).splitlines()
    if len(rows) != 1:
        raise OSError("cannot identify the exact parent merge preview")
    merged, result = rows[0].split()
    if result == "conflict":
        return None
    template = r'if(status_char == "R", source.path() ++ "\0") ++ path ++ "\0"'
    changed = read(f"--at-op={operation[1]}", "diff", "--from", left, "--to", merged, "-T", template, cwd=cwd)
    return changed.split("\0")[:-1]


def gh_scope(cwd=None, env=None):
    workspace = root(cwd)
    backing = read("git", "root", cwd=workspace).rstrip("\n")
    if not os.path.isabs(backing):
        raise OSError("JJ did not report an absolute backing repository path")
    return workspace, {**(os.environ if env is None else env), "GIT_DIR": backing}


def literal_path(path):
    return "file:" + json.dumps(path, ensure_ascii=False)


def remote_bookmark(name, remote="origin"):
    return f"remote_bookmarks(exact:{json.dumps(name)}, remote=exact:{json.dumps(remote)})"


def commits(revisions, template=r'commit_id ++ "\n"', cwd=None):
    return read("log", "--no-graph", "-r", revisions, "-T", template, cwd=cwd)


def file_at(revision, path, cwd=None):
    ids = commits(revision, cwd=cwd).splitlines()
    if len(ids) != 1:
        raise OSError(f"{revision!r} does not identify one commit")
    match = literal_path(path)
    entries = tree_entries(ids[0], (match,), cwd)
    if not entries:
        return None
    if len(entries) != 1 or entries[0][0] != path:
        raise OSError(f"{path!r} is not a single file at {ids[0]}")
    _, kind, _, oid = entries[0]
    if kind == "git-submodule":
        return oid.encode("ascii")
    if kind == "symlink":
        patch = read("diff", "--from", "root()", "--to", ids[0], "--git", "--context", "0", "--", match, cwd=cwd)
        _, marker, hunk = patch.partition("\n@@ ")
        if not marker:
            raise OSError(f"cannot read symlink {path!r} at {ids[0]}")
        lines = hunk.split("\n")[1:]
        content = "\n".join(line[1:] for line in lines if line.startswith("+"))
        if r"\ No newline at end of file" not in lines:
            content += "\n"
        return content.encode("utf-8", "surrogateescape")
    if kind != "file":
        raise OSError(f"{path!r} is not a resolved file at {ids[0]}")
    result = jj("--ignore-working-copy", "file", "show", "-r", ids[0], match, cwd=cwd)
    if result.returncode:
        raise OSError(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout


def commit_id(revision, cwd=None):
    ids = commits(revision, cwd=cwd).splitlines()
    if len(ids) != 1:
        raise OSError(f"{revision!r} does not identify one commit")
    return ids[0]


def tree_entries(revision, paths=(), cwd=None):
    template = (r'path ++ "\0" ++ file_type ++ "\0" ++ if(executable, "x")'
                r' ++ "\0" ++ normal_value ++ "\0"')
    fields = read("file", "list", "-r", revision, "-T", template, *paths, cwd=cwd).split("\0")[:-1]
    return list(zip(fields[::4], fields[1::4], fields[2::4], fields[3::4]))


def entry_mode(kind, executable):
    if not kind:
        return "000000"
    if kind == "file":
        return "100755" if executable else "100644"
    return {"symlink": "120000", "git-submodule": "160000", "tree": "040000", "conflict": "000000"}[kind]


def diff_entries(base, head, paths=(), cwd=None):
    def fields(entry):
        return (f'{entry}.path() ++ "\\0" ++ {entry}.file_type() ++ "\\0"'
                f' ++ if({entry}.executable(), "x") ++ "\\0"'
                f' ++ {entry}.normal_value() ++ "\\0"')

    template = f'status_char ++ "\\0" ++ {fields("source")} ++ {fields("target")}'
    result = read("diff", "--from", base, "--to", head, "-T", template, "--", *paths, cwd=cwd)
    columns = result.split("\0")[:-1]
    for offset in range(0, len(columns), 9):
        status, old, kind, executable, old_id, new, next_kind, next_executable, new_id = columns[offset:offset + 9]
        if "conflict" in (kind, next_kind):
            raise OSError(f"unresolved conflict in {new or old}")
        yield status, old, entry_mode(kind, executable), old_id, new, entry_mode(next_kind, next_executable), new_id


def _revision(value):
    if value.startswith("refs/remotes/origin/"):
        return remote_bookmark(value.removeprefix("refs/remotes/origin/"))
    return value.removesuffix("^{commit}")


def _tree_listing(args, cwd):
    split = args.index("--") if "--" in args else len(args)
    revision = _revision(args[split - 1])
    paths = [literal_path(path.removeprefix(":(top,literal)")) for path in args[split + 1:]]
    separator = "\0" if "-z" in args else "\n"
    rows = []
    for path, kind, executable, oid in tree_entries(revision, paths, cwd):
        if kind == "conflict":
            raise OSError(f"unresolved conflict in {path}")
        mode = entry_mode(kind, executable)
        object_type = {"git-submodule": "commit", "tree": "tree"}.get(kind, "blob")
        rows.append(path if "--name-only" in args else f"{mode} {object_type} {oid}\t{path}")
    return "".join(row + separator for row in rows)


def _diff(args, cwd):
    split = args.index("--") if "--" in args else len(args)
    base, head = args[split - 2:split]
    paths = [literal_path(path.removeprefix(":(top,literal)")) for path in args[split + 1:]]
    if "-U0" in args:
        return read("diff", "--from", base, "--to", head, "--git", "--context", "0", "--", *paths, cwd=cwd)
    separator = "\0" if "-z" in args else "\n"
    rows = []
    for status, old, old_mode, old_id, new, new_mode, new_id in diff_entries(base, head, paths, cwd):
        if status in "RC" and "--no-renames" in args:
            changes = [("A", new, "000000", "", new_mode, new_id)]
            if status == "R":
                changes.insert(0, ("D", old, old_mode, old_id, "000000", ""))
        else:
            name = old if status == "D" else new
            changes = [(status, name, old_mode, old_id, new_mode, new_id)]
        for kind, name, before, before_id, after, after_id in changes:
            if "--diff-filter=D" in args and kind != "D":
                continue
            if "--name-only" in args:
                rows.append(name)
            elif "--raw" in args:
                rows.append(f":{before} {after} {before_id or '0' * 40} {after_id or '0' * 40} {kind}")
                rows.extend((old, new) if kind in "RC" else (name,))
            elif "--numstat" in args:
                # Keep full-file addition/deletion counts for renamed files when copy detection is disabled.
                left = file_at(base, name, cwd) if before_id else b""
                right = file_at(head, name, cwd) if after_id else b""
                if b"\0" in left or b"\0" in right:
                    added = removed = "-"
                else:
                    patch = read("diff", "--from", base, "--to", head, "--git", "--context", "0",
                                 "--", literal_path(name), cwd=cwd)
                    in_hunk = added = removed = 0
                    for line in patch.split("\n"):
                        if line.startswith("diff --git "):
                            in_hunk = False
                        elif line.startswith("@@"):
                            in_hunk = True
                        elif in_hunk:
                            added += line.startswith("+")
                            removed += line.startswith("-")
                    if status == "R" and "--no-renames" in args:
                        added, removed = (0, len(left.splitlines())) if kind == "D" else (len(right.splitlines()), 0)
                rows.append(f"{added}\t{removed}\t{name}")
    return "".join(row + separator for row in rows)


def _log(args, cwd):
    opts = [arg for arg in args if arg.startswith("-")]
    values = [_revision(arg) for arg in args if not arg.startswith(("-", "^"))]
    excluded = [arg[1:] for arg in args if arg.startswith("^")]
    fmt = next((arg.split("=", 1)[1] for arg in opts if arg.startswith("--format=")), "%H")
    selected = " | ".join(f"({v})" for v in values)
    if fmt == "%cI%x00%B%x01":
        selected = f"::({selected})"
    for ref in excluded:
        selected = f"({selected}) ~ ::({ref})"
    templates = {
        "%P": r'parents.map(|p| p.commit_id()).join(" ") ++ "\n"',
        "%B": r'description ++ "\n"',
        "%H %ae %ce": r'commit_id ++ " " ++ author.email() ++ " " ++ committer.email() ++ "\n"',
        "%cI%x00%B%x01": r'committer.timestamp().format("%Y-%m-%dT%H:%M:%S%:z") ++ "\0" ++ description ++ "\x01"',
    }
    if fmt == "" and "--name-only" in args:
        out = []
        for commit in commits(selected, cwd=cwd).splitlines():
            parents = commits(commit, templates["%P"], cwd).split() or ["root()"]
            for parent in parents:
                out.append(_diff(("--name-only", "--no-renames", "-z", parent, commit), cwd))
        return "".join(out)
    if fmt not in templates:
        raise OSError(f"unsupported repository history format: {fmt}")
    text = commits(selected, templates[fmt], cwd)
    if fmt == "%cI%x00%B%x01":
        return "".join(row + "\x01" for row in text.split("\x01")
                       if re.search(r"reverts? (commit |[A-Za-z0-9_./-]*#)", row.partition("\0")[2], re.I))
    return text


def query(args, cwd=None):
    """Read repository facts without shelling out to an alternate VCS."""
    command, *tail = args
    if command == "rev-parse":
        target = tail[-1]
        if target == "--show-toplevel":
            return 0, root(cwd) + "\n"
        if target == "--is-shallow-repository":
            return 0, str(os.path.exists(os.path.join(read("git", "root", cwd=cwd).strip(), "shallow"))).lower()
        try:
            if target.endswith("^{tree}"):
                return 0, json.dumps(tree_entries(_revision(target[:-7]), cwd=cwd))
            return 0, commit_id(_revision(target), cwd) + "\n"
        except OSError as error:
            return 1, str(error)
    if command == "merge-base" and tail[0] != "--is-ancestor":
        left, right = map(_revision, tail)
        return 0, commit_id(f"heads(::{left} & ::{right}) ~ root()", cwd) + "\n"
    if command == "merge-base":
        left, right = map(_revision, tail[1:])
        return (0 if commits(f"({left}) & ::({right})", cwd=cwd) else 1), ""
    if command == "rev-list":
        if tail[0] == "--parents":
            head = _revision(tail[-1])
            return 0, commits(head, r'commit_id ++ " " ++ parents.map(|p| p.commit_id()).join(" ") ++ "\n"', cwd)
        if tail[0] == "--count":
            return 0, str(len(commits(tail[-1], cwd=cwd).splitlines()))
        limit = int(tail[1].split("=")[1])
        history = commits(f"first_ancestors({_revision(tail[-1])}) ~ root()", cwd=cwd).splitlines()
        return 0, "\n".join(history[:limit])
    if command == "show":
        ref, _, path = tail[0].partition(":")
        content = file_at(_revision(ref), path, cwd)
        return (1, f"{path} is absent at {ref}") if content is None else (0, content.decode("utf-8", "surrogateescape"))
    if command == "ls-tree":
        return 0, _tree_listing(tail, cwd)
    if command == "diff":
        return 0, _diff(tail, cwd)
    if command == "log":
        return 0, _log(tail, cwd)
    if command == "cat-file" and tail[0] == "-e":
        return query(("rev-parse", tail[-1]), cwd)
    if command == "cat-file" and tail[0] == "commit":
        try:
            parents = commits(tail[-1], r'parents.map(|p| "parent " ++ p.commit_id() ++ "\n").join("")', cwd)
        except OSError as error:
            return 1, str(error)
        return 0, parents + "\n"
    if command == "config" and tail == ["user.email"]:
        return 0, read("config", "get", "user.email", cwd=cwd)
    if command == "config" and tail[:2] == ["--local", "--get"] and tail[-1] == "afg.upstream":
        result = jj("--ignore-working-copy", "config", "get", "afg.upstream", cwd=cwd)
        return result.returncode, (result.stderr if result.returncode else result.stdout).decode()
    if command == "config" and tail[:2] == ["--local", "afg.upstream"]:
        return 0, read("config", "set", "--repo", "afg.upstream", tail[-1], cwd=cwd)
    if command == "ls-files" and tail == ["-s", "-z"]:
        entries = tree_entries("@", cwd=cwd)
        return 0, "".join(f"{entry_mode(kind, executable)} {oid} 0\t{path}\0"
                          for path, kind, executable, oid in entries)
    if command == "for-each-ref":
        template = r'if(!remote, "refs/heads/" ++ name ++ " " ++ normal_target.commit_id() ++ "\n")'
        return 0, read("bookmark", "list", "-T", template, cwd=cwd)
    if command == "fetch":
        remote, refspec = tail[-2:]
        source, _, target = refspec.removeprefix("+").partition(":")
        if remote == "origin" and source.startswith("refs/heads/") and target.startswith("refs/remotes/origin/"):
            branch = source.removeprefix("refs/heads/")
            if target == f"refs/remotes/origin/{branch}":
                try:
                    return 0, fetch_bookmark(branch, remote, cwd)
                except OSError as error:
                    return 1, str(error)
    raise OSError(f"no exact JJ implementation for repository operation {' '.join(args[:3])}")


def add_check_workspace(source, scratch, head, env):
    stem = f"{date.today():%Y%m%d}-{os.path.basename(scratch).split('-')[1]}-{head[:10]}"
    known = {name for name, _, _ in workspaces(source)}
    name, index = stem, 1
    while name in known or os.path.lexists(os.path.join(scratch, name)):
        index += 1
        name = f"{stem}-{index}"
    target = os.path.join(scratch, name)
    result = subprocess.run(["jj", "workspace", "add", "--colocate", "--name", name,
                             "--revision", head, target], cwd=root(source), env=env,
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise OSError(result.stderr.strip())
    status = read("git", "colocation", "status", cwd=target)
    if "is currently colocated with Git." not in status:
        raise OSError(f"colocation could not be verified for {target}: {status.strip()}")
    return target


def remove_check_workspace(source, target, head):
    if not target:
        return
    name = os.path.basename(target)
    registrations = {item: path for item, path, _ in workspaces(source)}
    if not os.path.lexists(target):
        if name in registrations:
            raise OSError(f"workspace {name!r} is still registered at {registrations[name]!r}; "
                          f"expected directory {target!r} is absent")
        return
    if registrations.get(name) != target or root(target) != target or root(source) == target:
        raise OSError(f"unverified checkout ownership; retained {target}")
    checked = jj("log", "--no-graph", "-r", "@", "-T", 'if(conflict, "conflicted", "clean")', cwd=target)
    if checked.returncode or checked.stdout not in (b"clean", b"conflicted"):
        raise OSError(f"could not verify conflicts in checkout; retained {target}")
    if checked.stdout == b"conflicted":
        raise OSError(f"unresolved conflicts in checkout; retained {target}")
    tracked = {path for path, _, _, _ in tree_entries(head, cwd=target)}
    folders = {os.path.dirname(path) for path in tracked}
    checked = jj("diff", "--from", head, "--to", "@", "--name-only", cwd=target)
    if checked.returncode or checked.stdout:
        raise OSError(f"changed checkout retained at {target}")
    for directory, names, files in os.walk(target):
        if directory == target:
            names[:] = [item for item in names if item != ".jj"]
            files = [item for item in files if item != ".git"]
        for item in files + [n for n in names if os.path.islink(os.path.join(directory, n))]:
            if os.path.relpath(os.path.join(directory, item), target) not in tracked:
                raise OSError(f"untracked or ignored files retained at {target}")
        for item in names:
            if not os.path.islink(os.path.join(directory, item)):
                relative = os.path.relpath(os.path.join(directory, item), target)
                if relative not in folders and not any(folder.startswith(relative + os.sep) for folder in folders):
                    raise OSError(f"untracked or ignored directory retained at {target}")
    result = jj("workspace", "remove", name, cwd=source)
    registrations = {item: path for item, path, _ in workspaces(source)}
    residuals = []
    if name in registrations:
        residuals.append(f"workspace {name!r} remains registered at {registrations[name]!r}")
    if os.path.lexists(target):
        residuals.append(f"directory {target!r} remains")
    if result.returncode:
        residuals.append(result.stderr.decode("utf-8", "replace").strip() or f"JJ exited with {result.returncode}")
    if residuals:
        raise OSError(f"incomplete JJ workspace cleanup for {target}: {'; '.join(residuals)}")


def apply_text_probe(workspace, patch, env):
    """Verify the target paths before applying a strict unified text patch."""
    with open(patch, encoding="utf-8", newline="") as handle:
        lines = handle.read().split("\n")
    paths = set()
    for line in lines:
        if line.startswith(("new file mode ", "deleted file mode ", "old mode ", "new mode ")):
            if line not in ("new file mode 100644", "deleted file mode 100644", "deleted file mode 100755"):
                raise OSError("a probe cannot alter executable or non-regular file modes")
        if line.startswith(("GIT binary patch", "rename from ", "rename to ", "copy from ", "copy to ", "Index: ")):
            raise OSError("a probe must be a unified text patch without moves or copies")
        if not line.startswith(("--- ", "+++ ")):
            continue
        prefix = "a/" if line.startswith("--- ") else "b/"
        entry = line[4:]
        if entry == "/dev/null":
            continue
        parts = entry.removeprefix(prefix).split("/")
        reserved = ("", ".", "..", ".git", ".jj", ".tmp")
        if not entry.startswith(prefix) or any(unicodedata.normalize("NFKC", part).casefold() in reserved
                                               or not re.fullmatch(r"[\w.@+-]+", part) for part in parts):
            raise OSError(f"unsupported or unsafe probe path: {entry!r}")
        current = workspace
        for part in parts:
            current = os.path.join(current, part)
            if os.path.islink(current):
                raise OSError(f"probe path follows a symlink: {entry!r}")
        if os.path.exists(current) and not os.path.isfile(current):
            raise OSError(f"probe target is not a regular file: {entry!r}")
        paths.add("/".join(parts))
    if not paths:
        raise OSError("no probe targets found")
    args = ["patch", "--batch", "--forward", "--fuzz=0", "--no-backup-if-mismatch", "-p1", "-i", patch]
    for command in (args + ["--dry-run"], args):
        result = subprocess.run(command, cwd=root(workspace), env=env, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise OSError((result.stderr or result.stdout).strip())
    return paths
