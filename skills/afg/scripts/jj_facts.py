"""Native repository facts shared by the AFG helpers."""
import json
import os
import subprocess


def run(cwd, *args, check=True, snapshot=False):
    command = ["jj", "--no-pager", "--color=never"]
    if not snapshot:
        command.append("--ignore-working-copy")
    result = subprocess.run(
        command + list(args), cwd=os.path.realpath(cwd), capture_output=True,
        encoding="utf-8", errors="surrogateescape", timeout=60,
    )
    if check and result.returncode:
        raise OSError(f"jj {' '.join(args[:2])}: {result.stderr.strip()}")
    return result


def workspace_root(cwd=None):
    here = os.path.realpath(cwd or os.getcwd())
    # Discover the root before invoking JJ so paths in templates are repo-relative.
    while not os.path.lexists(os.path.join(here, ".jj")):
        parent = os.path.dirname(here)
        if parent == here:
            raise FileNotFoundError("not in a JJ workspace")
        here = parent
    result = run(here, "workspace", "root").stdout.rstrip("\n")
    if os.path.realpath(result) != here:
        raise OSError(f"unexpected JJ workspace root: {result}")
    return here


def workspaces(cwd):
    result = run(
        cwd, "workspace", "list", "-T",
        r'json(name) ++ "\t" ++ if(root, json(root), "null") ++ "\t" ++ target.commit_id() ++ "\n"',
    )
    return [
        (json.loads(name), json.loads(path), commit)
        for name, path, commit in (line.split("\t") for line in result.stdout.splitlines())
    ]


def main_checkout(cwd):
    rows = workspaces(cwd)
    path = next((path for name, path, _ in rows if name == "default"), None)
    if not path or workspace_root(path) != path:
        raise OSError("the registered default JJ workspace is unavailable")
    return path


def remote_url(cwd, remote="origin"):
    return remotes(cwd).get(remote, "")


def remotes(cwd):
    return dict(line.split(" ", 1) for line in run(cwd, "git", "remote", "list").stdout.splitlines())


def gh_env(cwd, env=None):
    backend = run(cwd, "git", "root").stdout.rstrip("\n")
    if not backend:
        raise OSError("JJ did not report a Git backend for gh")
    return {**(os.environ if env is None else env), "GIT_DIR": os.path.abspath(os.path.join(cwd, backend))}


def revisions(cwd, revset, template=r'commit_id ++ "\n"', *, check=True):
    return run(cwd, "log", "--no-graph", "-r", revset, "-T", template, check=check)


def revision(cwd, revset):
    ids = revisions(cwd, revset).stdout.splitlines()
    if len(ids) != 1:
        raise OSError(f"expected one revision for {revset!r}, found {len(ids)}")
    return ids[0]


def fork_point(cwd, base, head):
    return revision(cwd, f"fork_point(({base}) | ({head}))")


def is_ancestor(cwd, ancestor, head):
    return bool(revisions(cwd, f"({ancestor}) & ::({head})").stdout)


def known(cwd, revision):
    result = revisions(cwd, revision, check=False)
    return result.returncode == 0 and result.stdout.splitlines() == [revision]


def history_range(base, head, exclude=()):
    excluded = " | ".join(f"::({revision})" for revision in (base, *exclude))
    return f"::({head}) ~ ({excluded})"


def description_range(cwd, base, head, exclude=()):
    return revisions(cwd, history_range(base, head, exclude), r'description ++ "\n"').stdout


def literal(path):
    return f"file:{json.dumps(path, ensure_ascii=False)}"


def remote_bookmark(branch, remote="origin"):
    return f"{json.dumps(branch, ensure_ascii=False)}@{json.dumps(remote, ensure_ascii=False)}"


def fetch_branch(cwd, branch, remote="origin"):
    run(cwd, "git", "fetch", "--config", "git.abandon-unreachable-commits=false",
        "--remote", f"exact:{json.dumps(remote, ensure_ascii=False)}",
        "--branch", f"exact:{json.dumps(branch, ensure_ascii=False)}")
    return revision(cwd, remote_bookmark(branch, remote))


def contents(cwd, revision, path):
    return run(cwd, "file", "show", "-r", revision, "--", literal(path), check=False)


def file_types(cwd, revision, *paths):
    args = ["file", "list", "-r", revision, "-T", r'self.path() ++ "\0" ++ self.file_type() ++ "\0"']
    if paths:
        args.extend(("--", *(literal(path) for path in paths)))
    fields = iter(run(cwd, *args).stdout.split("\0"))
    return dict(zip(fields, fields))


def diff_entries(cwd, base, head, operation=None):
    """Return exact path and tree values, including native copy metadata."""
    fields = [r'self.status_char()', 'self.source().path()', 'self.target().path()']
    for end in ("source", "target"):
        entry = f"self.{end}()"
        value = f"{entry}.normal_value()"
        fields.extend((f"{entry}.file_type()", f'if({entry}.executable(), "1", "0")',
                       f"if({value}, {value}.object_id())"))
    template = r' ++ "\0" ++ '.join(fields) + r' ++ "\0"'
    at = ("--at-operation", operation) if operation else ()
    raw = run(cwd, *at, "diff", "--from", base, "--to", head, "-T", template).stdout
    values = iter(raw.removesuffix("\0").split("\0")) if raw else iter(())
    for status, old, new, old_kind, old_exec, old_id, new_kind, new_exec, new_id in zip(*[values] * 9):
        if "conflict" in (old_kind, new_kind):
            raise OSError(f"conflicted file in reviewed range: {new}")
        yield status, old, new, entry_mode(old_kind, old_exec), entry_mode(new_kind, new_exec), old_id, new_id


def entry_mode(kind, executable):
    if kind == "file":
        return "100755" if executable == "1" else "100644"
    return {"": "000000", "symlink": "120000", "git-submodule": "160000"}[kind]


def path_changes(cwd, base, head, operation=None):
    """Return endpoint paths and modes with copies and renames unfolded."""
    for status, old, new, old_mode, new_mode, old_id, new_id in diff_entries(cwd, base, head, operation):
        if status == "R":
            yield old, old_mode, "000000", old_id, ""
        if status in ("R", "C"):
            yield new, "000000", new_mode, "", new_id
        else:
            yield new, old_mode, new_mode, old_id, new_id


def patch(cwd, base, head, path=None):
    args = ["diff", "--from", base, "--to", head, "--git", "--context", "0"]
    if path is not None:
        args.extend(("--", literal(path)))
    return run(cwd, *args).stdout


def temp_root(root):
    path = os.path.join(root, ".tmp")
    if os.path.islink(path):
        raise OSError(f"workspace temp directory is a symlink: {path}")
    os.makedirs(path, exist_ok=True, mode=0o700)
    return path


def local_temp():
    try:
        root = workspace_root()
    except FileNotFoundError:
        root = os.getcwd()
    return temp_root(root)


def add_check_workspace(source, destination, commit):
    name = os.path.basename(os.path.dirname(destination)) + "-" + os.path.basename(destination)
    if os.path.lexists(destination) or any(row[0] == name for row in workspaces(source)):
        raise OSError(f"check workspace already exists: {destination}")
    run(source, "workspace", "add", "--colocate", "--name", name, "--revision", commit, destination,
        "--config", 'snapshot.auto-track="none()"', snapshot=True)
    status = run(destination, "git", "colocation", "status").stdout
    if f"Workspace '{name}' is currently colocated with Git." not in status or revision(destination, "@-") != commit:
        raise OSError(f"check workspace could not be verified: {destination}")
    return name


def remove_check_workspace(source, destination, name, base):
    """Remove only clean scratch from this check; keep user or generated data."""
    matches = [(path, commit) for candidate, path, commit in workspaces(source) if candidate == name]
    if len(matches) != 1 or matches[0][0] != destination:
        raise OSError(f"check workspace registration changed: {destination}")
    if not check_workspace_at(destination, base):
        raise OSError(f"check workspace has tracked changes: {destination}")
    files = file_types(destination, "@")
    folders = {parent for name in files for parent in _parent_dirs(name)}
    for current, dirs, filenames in os.walk(destination, followlinks=False):
        for item in dirs + filenames:
            relative = os.path.relpath(os.path.join(current, item), destination)
            if relative in (".jj", ".git"):
                if item in dirs:
                    dirs.remove(item)
                continue
            if relative not in files and relative not in folders:
                raise OSError(f"check workspace has ignored or untracked content: {destination}/{relative}")
    result = run(source, "workspace", "remove", name, "--config", 'snapshot.auto-track="none()"',
                 check=False, snapshot=True)
    if result.returncode or os.path.lexists(destination) or any(row[0] == name for row in workspaces(source)):
        raise OSError(f"check workspace removal was incomplete: {destination}: {result.stderr.strip()}")


def _parent_dirs(path):
    parent = os.path.dirname(path)
    while parent:
        yield parent
        parent = os.path.dirname(parent)


def check_workspace_at(destination, base):
    if run(destination, "sparse", "list").stdout.strip() != ".":
        return False
    status = run(destination, "log", "--no-graph", "-r", "@", "-T",
                 r'if(empty && !conflict && parents.len() == 1, parents.map(|p| p.commit_id()).join(""))',
                 "--config", 'snapshot.auto-track="none()"', snapshot=True)
    return status.stdout == base
