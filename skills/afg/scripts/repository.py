"""Exact JJ repository facts shared by the AFG policy and receipt helpers."""

import json
import os
import re
import secrets
import stat
import subprocess


class Failure(OSError):
    pass


def invoke(args, cwd, *, check=True, timeout=180, env=None):
    try:
        result = subprocess.run(args, cwd=os.path.realpath(cwd), capture_output=True,
                                timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Failure(f"{args[0]} could not run: {error}") from error
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    if check and result.returncode:
        raise Failure(f"{' '.join(args[:3])}: {result.stderr.strip()}")
    return result


def root(cwd=None):
    path = os.path.realpath(cwd or os.getcwd())
    while not os.path.isdir(os.path.join(path, ".jj")):
        parent = os.path.dirname(path)
        if parent == path:
            raise Failure(f"no JJ workspace contains {cwd or os.getcwd()}")
        path = parent
    return path


def scratch(cwd=None):
    try:
        workspace = root(cwd)
    except Failure:
        workspace = os.path.realpath(cwd or os.getcwd())
    directory = os.path.join(workspace, ".tmp")
    os.makedirs(directory, mode=0o700, exist_ok=True)
    info = os.lstat(directory)
    if not stat.S_ISDIR(info.st_mode) or (hasattr(os, "getuid") and info.st_uid != os.getuid()):
        raise Failure(f"not an owned scratch directory: {directory}")
    return directory


def jj(*args, cwd=None, check=True, snapshot=False, timeout=180, env=None):
    workspace = root(cwd)
    options = ["--no-pager", "--color=never"]
    if not snapshot:
        options.append("--ignore-working-copy")
    variables = dict(os.environ if env is None else env)
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        variables.pop(name, None)
    variables["GIT_TERMINAL_PROMPT"] = "0"
    return invoke(["jj", *options, *args], workspace, check=check, timeout=timeout, env=variables)


def gh_result(*args, cwd=None, check=False, timeout=180, env=None):
    workspace = root(cwd)
    variables = dict(os.environ if env is None else env)
    variables["GIT_DIR"] = jj("git", "root", cwd=workspace).stdout.rstrip("\n")
    variables["GH_PROMPT_DISABLED"] = "1"
    return invoke(["gh", *args], workspace, check=check, timeout=timeout, env=variables)


def symbol(name):
    return json.dumps(name, ensure_ascii=False)


def literal(path):
    return f"file:{symbol(path)}"


def log(revisions, template='commit_id ++ "\\n"', *, cwd=None, limit=None):
    options = ["-n", str(limit)] if limit is not None else []
    return jj("log", "--no-graph", f"--revisions={revisions}", "-T", template, *options, cwd=cwd).stdout


def resolve(revision, *, cwd=None):
    result = jj("log", "--no-graph", f"--revisions={revision}", "-T", 'commit_id ++ "\\n"',
                cwd=cwd, check=False)
    ids = result.stdout.splitlines()
    return ids[0] if result.returncode == 0 and len(ids) == 1 else None


def exact(revision, *, cwd=None):
    commit = resolve(revision, cwd=cwd)
    if not commit:
        raise Failure(f"expected one local revision for {revision!r}")
    return commit


def ancestor(base, head, *, cwd=None):
    return bool(log(f"({base}) & ::({head})", cwd=cwd).strip())


def merge_base(base, head):
    return exact(f"heads(::({base}) & ::({head}))")


def parents(revision, *, cwd=None):
    return log(revision, 'parents.map(|p| p.commit_id()).join(" ")', cwd=cwd).split()


def first_parents(revision, limit):
    result = []
    for _ in range(limit):
        if revision == "0" * 40:
            break
        result.append(revision)
        revision = next(iter(parents(revision)), None)
        if revision is None:
            break
    return result


def range_of(base, head, exclude=()):
    return f"({base})..({head})" + "".join(f" ~ ::({revision})" for revision in exclude)


def workspaces(cwd=None):
    template = ('json(name) ++ "\\t" ++ if(root, json(root.absolute()), "null") ++ "\\t" '
                '++ target.commit_id() ++ "\\t" ++ json(target.empty()) ++ "\\t" '
                '++ json(target.parents().map(|p| p.commit_id())) ++ "\\n"')
    for line in jj("workspace", "list", "-T", template, cwd=cwd).stdout.splitlines():
        name, path, commit, empty, parents_ = line.split("\t")
        yield {"name": json.loads(name), "worktree": json.loads(path), "HEAD": commit,
               "empty": json.loads(empty), "parents": json.loads(parents_)}


def main_workspace(cwd=None):
    workspace = root(cwd)
    # JJ's shared store lives under the main workspace; linked workspaces refer to it.
    pointer = os.path.join(workspace, ".jj", "repo")
    if os.path.isdir(pointer):
        return workspace
    with open(pointer, encoding="utf-8") as file:
        shared = os.path.realpath(os.path.join(os.path.dirname(pointer), file.read().rstrip("\n")))
    main = os.path.dirname(os.path.dirname(shared))
    if not any(row["worktree"] == main for row in workspaces(workspace)):
        raise Failure("the main JJ workspace is not registered with a recorded absolute root")
    return main


def origin(cwd=None):
    rows = jj("git", "remote", "list", cwd=cwd).stdout.splitlines()
    return next((line.partition(" ")[2] for line in rows if line.startswith("origin ")), "")


def remote_revision(branch, remote="origin"):
    return f"remote_bookmarks(exact:{symbol(branch)}, remote=exact:{symbol(remote)})"


def fetch(branch, remote="origin", *, url=None, cwd=None):
    if url:
        remotes = jj("git", "remote", "list", cwd=cwd).stdout.splitlines()
        existing = next((row.partition(" ")[2] for row in remotes if row.startswith(remote + " ")), None)
        if existing is None:
            jj("git", "remote", "add", "--", remote, url, cwd=cwd)
        elif existing != url:
            raise Failure(f"remote {remote} already has a different URL")
    jj("--config=git.abandon-unreachable-commits=false", "git", "fetch",
       f"--remote=exact:{symbol(remote)}", f"--branch=exact:{symbol(branch)}", cwd=cwd)
    return exact(remote_revision(branch, remote), cwd=cwd)


def pin(name, commit, *, cwd=None):
    revision = f"bookmarks(exact:{symbol(name)})"
    if resolve(revision, cwd=cwd) != commit:
        jj("bookmark", "set", "--revision", commit, "--", name, cwd=cwd)


def files(revision, *paths, cwd=None):
    template = 'json(path) ++ "\\t" ++ file_type ++ "\\t" ++ json(executable) ++ "\\n"'
    result = jj("file", "list", f"--revision={revision}", "-T", template, "--",
                *(f"root:{symbol(path)}" for path in paths), cwd=cwd)
    return {json.loads(path): (kind, json.loads(executable))
            for path, kind, executable in (row.split("\t") for row in result.stdout.splitlines())}


def file_kind(revision, path, *, cwd=None):
    listed = files(revision, path, cwd=cwd)
    return listed[path][0] if path in listed else "tree" if listed else None


def show_file(revision, path, *, cwd=None, optional=False):
    if optional and file_kind(revision, path, cwd=cwd) is None:
        return None
    return jj("file", "show", f"--revision={revision}", "--", literal(path), cwd=cwd).stdout


def diff(base, head, *options, paths=(), cwd=None, snapshot=False, operation=None):
    at = [f"--at-op={operation}"] if operation else []
    return jj(*at, "diff", f"--from={base}", f"--to={head}", *options, "--",
              *(literal(path) for path in paths), cwd=cwd, snapshot=snapshot).stdout


def entries(base, head, *, paths=(), cwd=None, snapshot=False, operation=None):
    def fields(entry):
        return (f'json({entry}.path()) ++ "\\t" ++ json({entry}.file_type()) ++ "\\t" '
                f'++ json({entry}.executable()) ++ "\\t" '
                f'++ if({entry}.normal_value(), json({entry}.normal_value().object_id()), "null")')
    template = f'json(status) ++ "\\t" ++ {fields("source")} ++ "\\t" ++ {fields("target")} ++ "\\n"'
    for line in diff(base, head, "-T", template, paths=paths, cwd=cwd, snapshot=snapshot,
                     operation=operation).splitlines():
        status, *parts = map(json.loads, line.split("\t"))
        yield status, tuple(parts[:4]), tuple(parts[4:])


def merged_entries(base, head):
    """Read the proposed merge's tree without integrating it or editing a workspace."""
    if ancestor(head, base):
        return []
    if ancestor(base, head):
        return list(entries(base, head))
    marker = f"afg-merge-{secrets.token_hex(12)}"
    result = jj("--no-integrate-operation", """--config=templates.commit_summary='""'""",
                "new", "--no-edit", "--message", marker, base, head)
    operation_ids = set(re.findall(r"\b[0-9a-f]{12,128}\b", result.stdout + "\n" + result.stderr))
    if len(operation_ids) != 1:
        raise Failure("could not verify the isolated JJ merge operation")
    operation = operation_ids.pop()
    revision = f"children({base}) & children({head}) & description(exact:{symbol(marker)})"
    commits = jj(f"--at-op={operation}", "log", "--no-graph", "-r", revision,
                 "-T", 'commit_id ++ "\\n"').stdout.splitlines()
    if len(commits) != 1:
        raise Failure("could not identify the isolated JJ merge revision")
    return list(entries(base, commits[0], operation=operation))


def names(base, head, *, cwd=None):
    return sorted({path for _, old, new in entries(base, head, cwd=cwd) for path in (old[0], new[0])})


def local_bookmarks(cwd=None):
    template = ('if(!remote, json(name) ++ "\\t" ++ if(normal_target, normal_target.commit_id()) '
                '++ "\\n")')
    for row in jj("bookmark", "list", "-T", template, cwd=cwd).stdout.splitlines():
        name, commit = row.split("\t")
        if commit:
            yield json.loads(name), commit
