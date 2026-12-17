"""Read repository facts through JJ from the containing workspace root."""

import json
import os
import subprocess
import tempfile
from datetime import date
from functools import lru_cache
from pathlib import Path


def root(path=None):
    path = Path(path or os.getcwd()).resolve()
    for folder in (path, *path.parents):
        if os.path.lexists(folder / ".jj"):
            return str(folder)
        if os.path.lexists(folder / ".git"):
            break
    raise OSError(f"No JJ workspace contains {path}")


def run(*args, cwd=None, check=True, snapshot=False):
    workspace = root(cwd)
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    command = ["jj", "--no-pager", "--color=never"]
    if not snapshot:
        command.append("--ignore-working-copy")
    result = subprocess.run([*command, *args], cwd=workspace, env=env, capture_output=True, timeout=180)
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    if check and result.returncode:
        raise OSError(f"jj {' '.join(args[:3])}: {result.stderr.strip()}")
    return result


def workspaces(cwd=None):
    template = 'json(self) ++ "\\0" ++ root ++ "\\0" ++ if(target.empty(), "1", "0") ++ "\\0"'
    fields = run("workspace", "list", "-T", template, cwd=cwd).stdout.split("\0")[:-1]
    return [{**json.loads(state), "root": path or None, "empty": empty == "1"}
            for state, path, empty in zip(fields[::3], fields[1::3], fields[2::3])]


def primary(cwd=None):
    roots = [item["root"] for item in workspaces(cwd) if item.get("root") and os.path.isdir(os.path.join(item["root"], ".jj", "repo"))]
    if len(roots) != 1:
        raise OSError("Could not verify the primary JJ workspace")
    return roots[0]


def scratch(cwd=None):
    try:
        workspace = root(cwd)
    except OSError:
        workspace = str(Path(cwd or os.getcwd()).resolve())
        return scratch_at(workspace, jj_workspace=False)
    return scratch_at(workspace, jj_workspace=True)


@lru_cache(maxsize=32)
def scratch_at(workspace, jj_workspace):
    parent = Path(workspace) / ".tmp" / "rocketclaw" / "afg"
    for path in reversed((parent, parent.parent, parent.parent.parent)):
        if path.is_symlink():
            raise OSError(f"Scratch path is a symlink: {path}")
        path.mkdir(mode=0o700, exist_ok=True)
    if jj_workspace:
        fd, filename = tempfile.mkstemp(prefix="verify-ignore-", dir=parent)
        os.close(fd)
        try:
            if not ignored(workspace, os.path.relpath(filename, workspace)):
                raise OSError(f"JJ must ignore {parent} before AFG can write scratch files there")
        finally:
            os.unlink(filename)
    return parent


def tempdir(prefix, cwd=None):
    return tempfile.mkdtemp(prefix=prefix, dir=scratch(cwd))


def checked_workspace(source, path, name):
    actual = [item for item in workspaces(source) if item["name"] == name]
    if len(actual) != 1 or actual[0]["root"] != path or root(path) != path:
        raise OSError(f"Cannot verify the registration for workspace {name}: {path}")
    status = run("git", "colocation", "status", cwd=path).stdout
    if "is currently colocated with Git." not in status:
        raise OSError(f"Workspace {name} is not colocated")
    return actual[0]


def add_workspace(source, parent, slug, revision, previous=None):
    if previous:
        name, path = previous
    else:
        base = f"{date.today():%Y%m%d}-{slug}"
        used = {item["name"] for item in workspaces(source)}
        suffix, name = 2, base
        while name in used or os.path.lexists(os.path.join(parent, name)):
            name = f"{base}-{suffix}"
            suffix += 1
        path = os.path.join(parent, name)
    run("workspace", "add", "--colocate", "--name", name, "--revision", revision, path, cwd=source, snapshot=True)
    checked_workspace(source, path, name)
    return name, path


def remove_workspace(source, name, path):
    current = os.path.realpath(os.getcwd())
    if source == path or os.path.commonpath((current, path)) == path:
        raise OSError(f"Cannot clean active workspace {name}")
    checked_workspace(source, path, name)
    run("--config", "snapshot.auto-track=none()", "workspace", "remove", name, cwd=source, snapshot=True)
    if os.path.lexists(path) or any(item["name"] == name for item in workspaces(source)):
        raise OSError(f"Workspace cleanup is incomplete: {name} at {path}")


def disposable_contents(path, commit):
    """List filesystem content outside the verified tree, including ignored files."""
    expected = files(commit, cwd=path)
    extras = set()
    for folder, directories, names in os.walk(path, followlinks=False):
        if folder == path:
            directories[:] = [name for name in directories if name not in (".jj", ".git")]
            names = [name for name in names if name not in (".jj", ".git")]
        for name in names + directories:
            item = os.path.join(folder, name)
            relative = os.path.relpath(item, path)
            if (os.path.islink(item) or name in names or not any(p.startswith(relative + "/") for p in expected)) and relative not in expected:
                extras.add(relative)
    return sorted(extras)


def remote_url(remote="origin", cwd=None):
    for line in run("git", "remote", "list", cwd=cwd).stdout.splitlines():
        name, _, url = line.partition(" ")
        if name == remote:
            return url
    return ""


def remote_ref(bookmark, remote="origin"):
    return f'{json.dumps(bookmark)}@{json.dumps(remote)}'


def revision(expression, cwd=None):
    return run("log", "--no-graph", "-r", f"exactly({expression}, 1)", "-T", "commit_id", cwd=cwd).stdout


def literal(path):
    return "file:" + json.dumps(path, ensure_ascii=False)


def file_at(revision, path, cwd=None, check=True):
    return run("file", "show", "-r", revision, "--", literal(path), cwd=cwd, check=check).stdout


def symlink_at(revision, path):
    patch = diff("root()", revision, path)
    new = [line[1:] for line in patch.split("\n") if line.startswith("+") and not line.startswith("+++ ")]
    if len(new) != 1 or not new[0]:
        raise OSError(f"Unreadable symlink target at {path}")
    return new[0]


def ignored(workspace, path):
    """Check an existing untracked path without letting JJ capture its content."""
    if not os.path.lexists(os.path.join(workspace, path)) or path in files("@", path, cwd=workspace):
        return False
    result = run("--no-integrate-operation", "--config", "snapshot.auto-track=none()",
                 "status", "--", literal(path), cwd=workspace, snapshot=True)
    return "Working copy  (@)" in result.stdout and "Untracked paths:" not in result.stdout


def merge_base(base, head):
    return revision(f"fork_point(({base}) | ({head}))")


def ancestor(base, head):
    result = run("log", "--no-graph", "-r", f"({base}) & ::({head})", "-T", "commit_id")
    return bool(result.stdout)


def known(commit, cwd=None):
    try:
        return bool(revision(commit, cwd=cwd))
    except OSError:
        return False


def intersection_ancestor(base, head):
    return known(base) and ancestor(base, head)


def history(expression, template="description ++ \"\\n\"", cwd=None):
    return run("log", "--no-graph", "-r", expression, "-T", template, cwd=cwd).stdout


def parents(commit, cwd=None):
    return history(f"exactly({commit}, 1)", 'parents.map(|p| p.commit_id()).join(" ")', cwd=cwd).split()


def fetch(bookmark, remote="origin", cwd=None):
    run("--config", "git.abandon-unreachable-commits=false",
        "git", "fetch", "--remote", f"exact:{remote}", "--branch", f"exact:{bookmark}", cwd=cwd)
    return revision(remote_ref(bookmark, remote), cwd=cwd)


def named_remote(name, url, cwd=None):
    configured = remote_url(name, cwd=cwd)
    if configured and configured != url:
        raise OSError(f"JJ remote {name} does not match the verified repository")
    if not configured:
        run("git", "remote", "add", name, url, cwd=cwd)
    return name


def files(revision, path=None, cwd=None):
    args = ["--", literal(path)] if path is not None else []
    template = 'path.display() ++ "\\0" ++ file_type ++ "\\0" ++ if(executable, "x") ++ "\\0"'
    fields = run("file", "list", "-r", revision, "-T", template, *args, cwd=cwd).stdout.split("\0")[:-1]
    return {p: (kind, bool(executable)) for p, kind, executable in zip(fields[::3], fields[1::3], fields[2::3])}


def diff(base, head, path=None, cwd=None, snapshot=False):
    args = ["--", literal(path)] if path is not None else []
    return run("diff", "--from", base, "--to", head, "--git", "--context", "0", *args, cwd=cwd, snapshot=snapshot).stdout


def operation_id(result):
    marker = "Operation left uncommitted because --no-integrate-operation was requested: "
    operation = next((line.removeprefix(marker).strip() for line in result.stderr.splitlines() if line.startswith(marker)), "")
    if not operation or not all(c in "0123456789abcdef" for c in operation):
        raise OSError("JJ did not identify the isolated operation")
    return operation


def unintegrated_merge(left, right):
    operation = operation_id(run("--no-integrate-operation", "new", "--no-edit", left, right))
    revision = f"exactly(children({left}) & children({right}) & heads(all()), 1)"
    actual = run("--at-operation", operation, "log", "--no-graph", "-r", revision, "-T",
                 'commit_id ++ "\\n" ++ if(conflict, "conflict")').stdout.split("\n")
    return operation, actual[0], actual[1] == "conflict"


def push_forward(bookmark, base, head, dry=False):
    """Pin the push to the verified remote target and the exact reviewed head."""
    operation = run("--at-operation", "@", "operation", "log", "--no-graph", "-n", "1", "-T", "id").stdout.strip()
    remote = remote_ref(bookmark)
    local = json.dumps(bookmark)
    fixed = ["--at-operation", operation]
    if run(*fixed, "log", "--no-graph", "-r", f"exactly({remote}, 1)", "-T", "commit_id").stdout != base:
        raise OSError("The default remote bookmark moved before the direct push")
    existing = run(*fixed, "bookmark", "list", f"exact:{bookmark}", "-T",
                   'if(!remote, if(normal_target, normal_target.commit_id(), "conflict"))').stdout
    if existing not in ("", base, head):
        raise OSError("The local default bookmark has unrelated work")
    if run(*fixed, "log", "--no-graph", "-r", f"({base}) & ::({head})", "-T", "commit_id").stdout != base:
        raise OSError("Direct landing is not a fast-forward")
    tracking = run(*fixed, "bookmark", "list", "--remote", "origin", f"exact:{bookmark}", "-T",
                   'if(remote && tracked, "tracked")').stdout
    if not tracking:
        operation = operation_id(run(*fixed, "--no-integrate-operation", "bookmark", "track", f"{bookmark}@origin"))
    fixed = ["--at-operation", operation]
    if not existing:
        existing = run(*fixed, "log", "--no-graph", "-r", f"exactly({local}, 1)", "-T", "commit_id").stdout
    if existing != head:
        operation = operation_id(run(*fixed, "--no-integrate-operation", "bookmark", "move",
                                     f"exact:{bookmark}", "--from", base, "--to", head))
    fixed = ["--at-operation", operation]
    if run(*fixed, "log", "--no-graph", "-r", f"exactly({local}, 1)", "-T", "commit_id").stdout != head:
        raise OSError("Could not verify the exact local head for direct landing")
    extra = ["--dry-run"] if dry else []
    return run(*fixed, "git", "push", "--remote", "origin", "--bookmark", f"exact:{bookmark}", *extra)


def entries(base, head, cwd=None, snapshot=False, operation=None):
    def side(name):
        return f'{name}.path().display() ++ "\\0" ++ {name}.file_type() ++ "\\0" ++ if({name}.executable(), "x") ++ "\\0"'

    template = 'status_char ++ "\\0" ++ ' + side("source") + " ++ " + side("target")
    op = ["--at-operation", operation] if operation else []
    fields = run(*op, "diff", "--from", base, "--to", head, "-T", template, cwd=cwd, snapshot=snapshot).stdout.split("\0")[:-1]
    for i in range(0, len(fields), 7):
        status, old, old_type, old_exec, new, new_type, new_exec = fields[i:i + 7]
        yield status, old, new, (old_type, bool(old_exec)), (new_type, bool(new_exec))


def changed_paths(base, head, cwd=None, operation=None):
    return {path for status, old, new, _, _ in entries(base, head, cwd=cwd, operation=operation)
            for path in ((old, new) if status == "R" else (old if status == "D" else new,)) if path}


def change_records(base, head):
    """Full before/after object identities for the exact comparison."""
    def side(name):
        return (f'json({name}.path().display()) ++ "\\0" ++ {name}.file_type() ++ "\\0" ++ '
                f'if({name}.executable(), "x") ++ "\\0" ++ if({name}.normal_value(), {name}.normal_value().object_id()) ++ "\\0"')

    template = 'status_char ++ "\\0" ++ ' + side("source") + " ++ " + side("target")
    return run("diff", "--from", base, "--to", head, "-T", template).stdout


def gh(args, cwd=None, timeout=180):
    workspace = root(cwd)
    git_dir = run("git", "root", cwd=workspace).stdout.rstrip("\n")
    if not git_dir or not os.path.isdir(git_dir):
        raise OSError("JJ did not return a valid Git backend root")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in ("GH_REPO", "GH_FORCE_TTY", "CLICOLOR_FORCE", "FORCE_COLOR")}
    env.update(GIT_DIR=git_dir, GH_PROMPT_DISABLED="1", GIT_TERMINAL_PROMPT="0", NO_COLOR="1")
    result = subprocess.run(["gh", *args], cwd=workspace, env=env, capture_output=True, timeout=timeout)
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    return result
