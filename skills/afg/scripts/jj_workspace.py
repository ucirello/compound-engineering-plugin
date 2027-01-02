"""Workspace and repository identity for the AFG support commands."""

import difflib
import json
import os
import re
import stat
import subprocess


def jj(cwd, *args, check=True, snapshot=False, timeout=60):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    # JJ's colocated workspace operation can spawn its Git backend. As with the
    # former mechanical checkout path, it must not run project checkout hooks.
    env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.hooksPath", GIT_CONFIG_VALUE_0=os.devnull)
    working_copy = [] if snapshot else ["--ignore-working-copy"]
    result = subprocess.run(
        ["jj", "--no-pager", "--color=never", *working_copy, *args],
        cwd=os.path.realpath(cwd), env=env, capture_output=True, timeout=timeout,
    )
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    if check and result.returncode:
        raise OSError(f"jj {' '.join(args[:2])}: {result.stderr.strip()}")
    return result


def workspace_root(cwd, name=None):
    args = ("--name", name) if name is not None else ()
    root = jj(cwd, "workspace", "root", *args).stdout.rstrip("\n")
    if not os.path.isabs(root) or not os.path.isdir(root):
        raise OSError(f"JJ did not report an existing absolute workspace root: {root!r}")
    return os.path.realpath(root)


def workspace_names(cwd):
    result = jj(workspace_root(cwd), "workspace", "list", "-T", r'name ++ "\0"')
    return [name for name in result.stdout.split("\0") if name]


def primary_root(cwd):
    root = workspace_root(cwd)
    if os.path.isdir(os.path.join(root, ".jj", "repo")):
        return root
    primaries = []
    for name in workspace_names(root):
        try:
            candidate = workspace_root(root, name)
        except OSError:
            continue
        if os.path.isdir(os.path.join(candidate, ".jj", "repo")):
            primaries.append(candidate)
    if len(primaries) != 1:
        raise OSError("could not verify one primary JJ workspace")
    return primaries[0]


def origin_url(cwd):
    return remote_urls(cwd).get("origin", "")


def remote_urls(cwd):
    urls = {}
    for line in jj(workspace_root(cwd), "git", "remote", "list").stdout.splitlines():
        name, _, url = line.partition(" ")
        urls[name] = url.split(" (push: ", 1)[0].strip()
    return urls


def push_url(cwd, remote):
    for line in jj(cwd, "git", "remote", "list").stdout.splitlines():
        name, _, value = line.partition(" ")
        if name == remote:
            url, separator, push = value.partition(" (push: ")
            return push.removesuffix(")") if separator else url
    raise OSError(f"remote {remote} was not found")


def file_kind(cwd, revision, path):
    listing = jj(
        cwd, "file", "list", "-r", revision, "-T", r'path ++ "\0" ++ file_type ++ "\0"',
        f"root:{json.dumps(path)}",
    ).stdout.split("\0")
    for name, kind in zip(listing[::2], listing[1::2]):
        if name == path:
            return kind
        if name.startswith(path + "/"):
            return "tree"
    return None


def show_file(cwd, revision, path):
    return jj(cwd, "file", "show", "-r", revision, f"root-file:{json.dumps(path)}").stdout


def exact_commit(cwd, revset):
    revisions = jj(cwd, "log", "--no-graph", "-r", revset, "-T", r'commit_id ++ "\n"').stdout.splitlines()
    if len(revisions) != 1:
        raise OSError(f"{revset!r} did not resolve to exactly one commit")
    return revisions[0]


def remote_tip(cwd, branch, remote="origin"):
    return exact_commit(cwd, f"remote_bookmarks(exact:{json.dumps(branch)}, exact:{json.dumps(remote)})")


def fetch_branch(cwd, branch, remote="origin"):
    config = ["--config", "git.abandon-unreachable-commits=false"]
    if remote.startswith("afg-read-"):
        config += ["--config", f'remotes.{remote}.auto-track-bookmarks=\'exact:""\'']
    jj(cwd, *config, "git", "fetch", "--remote", f"exact:{json.dumps(remote)}",
       "--branch", f"exact:{json.dumps(branch)}", timeout=180)
    return remote_tip(cwd, branch, remote)


def local_bookmarks(cwd):
    template = r'if(present && !remote && !conflict, name ++ "\0" ++ normal_target.commit_id() ++ "\0")'
    rows = jj(cwd, "bookmark", "list", "-T", template).stdout.split("\0")
    return dict(zip(rows[::2], rows[1::2]))


def workspace_rows(cwd):
    template = r'name ++ "\0" ++ target.commit_id() ++ "\0" ++ target.parents().map(|c| c.commit_id()).join(" ") ++ "\0" ++ target.empty() ++ "\0"'
    fields = jj(cwd, "workspace", "list", "-T", template).stdout.split("\0")
    return list(zip(fields[::4], fields[1::4], fields[2::4], fields[3::4]))


def dirty_workspace(cwd, head):
    """Snapshot tracked entries only; never write untracked test output into objects."""
    result = jj(cwd, "--config", "snapshot.auto-track='none()'", "log", "--no-graph",
                "-r", "@", "-T", 'if(empty && !conflict && parents.len() == 1, parents.map(|p| p.commit_id()).join(""))',
                snapshot=True)
    return result.stdout != head


def extra_paths(cwd, revision):
    """List filesystem paths outside the tracked tree, including ignored content."""
    tracked = set(jj(cwd, "file", "list", "-r", revision, "-T", r'path ++ "\0"').stdout.split("\0"))
    directories = {os.path.dirname(path) for path in tracked}
    directories |= {parent for directory in tuple(directories) for parent in _ancestors(directory)}
    extra = []
    def unreadable(error):
        raise error

    for current, dirs, files in os.walk(cwd, followlinks=False, onerror=unreadable):
        for name in dirs + files:
            path = os.path.join(current, name)
            relative = os.path.relpath(path, cwd)
            if relative in (".jj", ".git"):
                if name in dirs:
                    dirs.remove(name)
            elif name in dirs and relative in directories and not os.path.islink(path):
                continue
            elif relative not in tracked:
                extra.append(relative)
                if name in dirs:
                    dirs.remove(name)
    return extra


def _ancestors(path):
    while path:
        path = os.path.dirname(path)
        yield path


_ENTRY = r'{side}.file_type() ++ "\0" ++ if({side}.executable(), "1", "0") ++ "\0" ++ {side}.normal_value() ++ "\0"'


def _mode(kind, executable):
    if kind == "file":
        return "100755" if executable == "1" else "100644"
    return {"": "000000", "symlink": "120000", "git-submodule": "160000"}.get(kind, "unclassified")


def diff_entries(cwd, base, head):
    """Exact before/after objects by path, expanding JJ copy and rename pairs."""
    template = (
        r'status ++ "\0" ++ source.path() ++ "\0" ++ target.path() ++ "\0" ++ '
        + " ++ ".join(_ENTRY.format(side=side) for side in ("source", "target"))
    )
    fields = jj(cwd, "diff", "--from", base, "--to", head, "-T", template).stdout.split("\0")
    out = {}
    for index in range(0, len(fields) - 1, 9):
        kind, source, target, old_kind, old_exec, old_id, new_kind, new_exec, new_id = fields[index:index + 9]
        old, new = (_mode(old_kind, old_exec), old_id), (_mode(new_kind, new_exec), new_id)
        if kind in ("renamed", "copied"):
            absent = ("000000", "")
            if kind == "renamed":
                out[source] = (old, absent)
            out[target] = (absent, new)
        else:
            out[target] = (old, new)
    return dict(sorted(out.items(), key=lambda row: os.fsencode(row[0])))


def diff_lines(cwd, base, head, path, entry):
    """Return changed text lines for this path, or None for non-text changes."""
    sides = []
    for revision, (mode, _) in zip((base, head), entry):
        if mode == "000000":
            sides.append([])
        elif mode in ("100644", "100755"):
            text = show_file(cwd, revision, path)
            if "\0" in text or re.search(r"[\udc80-\udcff]", text):
                return None
            # Keep line endings for matching, including a missing final newline.
            parts = text.split("\n")
            sides.append([line + "\n" for line in parts[:-1]] + ([parts[-1]] if parts[-1] else []))
        else:
            return None
    before, after = sides
    changes = difflib.SequenceMatcher(None, before, after).get_opcodes()
    lines = []
    for tag, i, j, k, l in changes:
        if tag != "equal":
            lines.extend(("-", text.removesuffix("\n")) for text in before[i:j])
            lines.extend(("+", text.removesuffix("\n")) for text in after[k:l])
    return lines


def probe_plan(cwd, text):
    """Validate a text-only unified diff and render all its edits before writing."""
    if "\0" in text:
        raise ValueError("binary probe")
    lines = text.encode("utf-8", "surrogateescape").split(b"\n")
    lines = [line + b"\n" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    index, plan = 0, {}
    while index < len(lines):
        if lines[index].startswith(b"diff --git "):
            index += 1
            while index < len(lines) and re.fullmatch(
                rb"(?:index [0-9a-f]+\.\.[0-9a-f]+(?: 100(?:644|755))?|(?:new|deleted) file mode 100644)\r?\n",
                lines[index],
            ):
                index += 1
        if index + 1 >= len(lines) or not lines[index].startswith(b"--- ") or not lines[index + 1].startswith(b"+++ "):
            raise ValueError("expected unified diff file headers")
        old = _probe_path(lines[index][4:], b"a/")
        new = _probe_path(lines[index + 1][4:], b"b/")
        path = new or old
        if not path or path in plan or (old and new and old != new):
            raise ValueError("probe contains duplicate paths or a rename")
        target = os.path.join(cwd, path)
        for parent in _ancestors(path):
            ancestor = os.path.join(cwd, parent)
            if os.path.lexists(ancestor) and (os.path.islink(ancestor) or not os.path.isdir(ancestor)):
                raise ValueError(f"unsafe probe parent: {parent}")
        if old:
            if not stat.S_ISREG(os.lstat(target).st_mode):
                raise ValueError(f"probe target is not a regular file: {path}")
            with open(target, "rb") as source:
                original = source.read()
        else:
            if os.path.lexists(target):
                raise ValueError(f"probe creates an existing path: {path}")
            original = b""
        if b"\0" in original:
            raise ValueError(f"binary probe target: {path}")
        index += 2
        data, index = _probe_hunks(lines, index, original)
        if (not new and data) or (old and new and original == data):
            raise ValueError(f"inconsistent or empty edit: {path}")
        plan[path] = data if new else None
    if not plan:
        raise ValueError("probe has no edits")
    return plan


def _probe_path(header, prefix):
    path = header.rstrip(b"\r\n").split(b"\t", 1)[0]
    if path == b"/dev/null":
        return None
    if not path.startswith(prefix):
        raise ValueError("expected a repository-relative unified diff path")
    decoded = os.fsdecode(path[len(prefix):])
    if "\\" in decoded or any(part.casefold() in ("", ".", "..", ".git", ".jj", ".tmp") for part in decoded.split("/")):
        raise ValueError(f"unsafe probe path: {decoded}")
    return decoded


def _probe_hunks(lines, index, original):
    parts = original.split(b"\n")
    old_lines = [line + b"\n" for line in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
    result, cursor, hunks = [], 0, 0
    while index < len(lines) and lines[index].startswith(b"@@ "):
        match = re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n?", lines[index])
        if not match:
            raise ValueError("malformed probe hunk header")
        old_start, old_count, new_start, new_count = (int(value or b"1") for value in match.groups())
        start = old_start - bool(old_count)
        if not cursor <= start <= len(old_lines):
            raise ValueError("probe hunks overlap or point outside the file")
        result += old_lines[cursor:start]
        cursor = start
        if new_start - bool(new_count) != len(result):
            raise ValueError("probe result positions are inconsistent")
        index += 1
        while old_count or new_count:
            if index >= len(lines) or lines[index][:1] not in (b" ", b"+", b"-"):
                raise ValueError("truncated probe hunk")
            sign, line = lines[index][:1], lines[index][1:]
            index += 1
            if index < len(lines) and lines[index].rstrip(b"\r\n") == br"\ No newline at end of file":
                line = line.removesuffix(b"\n")
                index += 1
            if sign != b"+":
                if not old_count or cursor >= len(old_lines) or old_lines[cursor] != line:
                    raise ValueError("probe does not match the verified file")
                old_count -= 1
                cursor += 1
            if sign != b"-":
                if not new_count:
                    raise ValueError("probe hunk has too many result lines")
                new_count -= 1
                result.append(line)
        hunks += 1
    if not hunks:
        raise ValueError("file edit has no unified diff hunks")
    return b"".join(result + old_lines[cursor:]), index
