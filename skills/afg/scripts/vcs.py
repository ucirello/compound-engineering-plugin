"""JJ queries shared by the AFG scripts."""

import json
import os
import subprocess

STORE_PARTS = (".tmp", "rocketclaw", "afg")

class Failure(OSError):
    pass


def jj(*args, cwd=None, snapshot=False, check=True, env=None):
    root = os.path.realpath(cwd or os.getcwd())
    flags = [] if snapshot else ["--ignore-working-copy"]
    result = subprocess.run(
        ["jj", "--no-pager", "--color=never", *flags, *args],
        cwd=root, env={**(os.environ if env is None else env), "GIT_TERMINAL_PROMPT": "0"},
        capture_output=True, timeout=180,
    )
    result.stdout, result.stderr = (
        value.decode("utf-8", "surrogateescape") for value in (result.stdout, result.stderr)
    )
    if check and result.returncode:
        raise Failure(f"jj {' '.join(args[:2])}: {result.stderr.strip()}")
    return result


def log(revisions, template='commit_id ++ "\\n"', cwd=None, snapshot=False):
    return jj("log", "--no-graph", "-r", revisions, "-T", template, cwd=cwd, snapshot=snapshot).stdout


def commit(revision, cwd=None):
    ids = log(revision, cwd=cwd).splitlines()
    if len(ids) != 1:
        raise Failure(f"expected one commit for {revision!r}, found {len(ids)}")
    return ids[0]


def known(revision, cwd=None):
    return bool(log(f"present({revision})", cwd=cwd).strip())


def ancestor(base, head, cwd=None):
    return bool(log(f"{base} & ::{head}", cwd=cwd).strip())


def merge_base(base, head):
    return commit(f"fork_point({base} | {head})")


def range_of(base, head, exclude=()):
    return f"({base}..{head})" + "".join(f" ~ ::{item}" for item in exclude)


def parents(revision, cwd=None):
    return log(revision, 'parents.map(|p| p.commit_id()).join("\\n") ++ "\\n"', cwd).splitlines()


def literal(path, exact=True):
    return ("root-file:" if exact else "root:") + json.dumps(path, ensure_ascii=False)


def files(revision, path=None, cwd=None):
    args = [] if path is None else [literal(path, exact=False)]
    template = 'path ++ "\\0" ++ file_type ++ "\\0" ++ if(executable, "x") ++ "\\0"'
    fields = jj("file", "list", "-r", revision, "-T", template, "--", *args, cwd=cwd).stdout.split("\0")
    return dict(zip(fields[::3], zip(fields[1::3], fields[2::3])))


def show(revision, path, cwd=None):
    return jj("file", "show", "-r", revision, "--", literal(path), cwd=cwd).stdout


def file_text(revision, path, cwd=None):
    kind, _ = files(revision, path, cwd).get(path, ("", ""))
    if kind and kind != "file":
        raise Failure(f"{path} at {revision} is not a regular file")
    return show(revision, path, cwd) if kind else ""


def diff(base, head, *args, cwd=None):
    return jj("diff", "--from", base, "--to", head, *args, cwd=cwd).stdout


def entries(base, head, cwd=None):
    template = (
        'source.path() ++ "\\0" ++ target.path() ++ "\\0" ++ '
        'source.file_type() ++ "\\0" ++ target.file_type() ++ "\\0" ++ '
        'if(source.executable(), "x") ++ "\\0" ++ if(target.executable(), "x") ++ "\\0" ++ '
        'status_char ++ "\\0" ++ source.normal_value() ++ "\\0" ++ target.normal_value() ++ "\\0"'
    )
    fields = diff(base, head, "-T", template, cwd=cwd).split("\0")
    return list(zip(*(fields[index::9] for index in range(9))))


def changed_paths(base, head):
    return {path for old, new, *_ in entries(base, head) for path in (old, new)}


def remotes(cwd=None):
    lines = jj("git", "remote", "list", cwd=cwd).stdout.splitlines()
    return dict(line.split(None, 1) for line in lines if line and not line[0].isspace())


def remote_tip(branch, remote="origin", cwd=None):
    name, source = (json.dumps(value, ensure_ascii=False) for value in (branch, remote))
    return commit(f"remote_bookmarks(exact:{name}, exact:{source})", cwd)


def fetch(branch, remote="origin", cwd=None):
    jj("git", "fetch", "--remote", remote, "--branch", f"exact:{json.dumps(branch, ensure_ascii=False)}",
       "--config", "git.abandon-unreachable-commits=false", cwd=cwd)
    return remote_tip(branch, remote, cwd)


def workspaces(cwd=None):
    template = 'name ++ "\\0" ++ root ++ "\\0" ++ target.commit_id() ++ "\\0"'
    fields = jj("workspace", "list", "-T", template, cwd=cwd).stdout.split("\0")
    return list(zip(fields[::3], fields[1::3], fields[2::3]))


def main_root(cwd=None):
    root = next((root for name, root, _ in workspaces(cwd) if name == "default" and root), None)
    if root is None or not os.path.isabs(root) or not os.path.isdir(root):
        raise Failure("the registered default JJ workspace has no usable absolute root")
    return os.path.realpath(root)


def gh_env(cwd=None, env=None):
    return {**(os.environ if env is None else env),
            "GIT_DIR": jj("git", "root", cwd=cwd).stdout.rstrip("\n")}


def tmp_ignored(root):
    path = os.path.join(root, ".gitignore")
    if os.path.islink(path):
        return False
    try:
        with open(path, encoding="utf-8") as ignore:
            relevant = [line.strip() for line in ignore if line.startswith("!") or line.strip() in ("/.tmp/", ".tmp/")]
    except (OSError, UnicodeError):
        return False
    return bool(relevant) and relevant[-1] in ("/.tmp/", ".tmp/")
