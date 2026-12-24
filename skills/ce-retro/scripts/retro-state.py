#!/usr/bin/env python3
"""Repo identity and decision ledger for ce-retro.

This script is the only writer of the ledger. It resolves which directories
belong to the repository, where the shared store lives, and what earlier runs
decided. Every subcommand prints one JSON object to stdout.

Store location:
  <shared JJ repo metadata>/.rocketclaw/ce-retro/
    Every workspace of the same JJ repository resolves the same store.

Store files:
  decisions.jsonl          one decision record per line, append-only
  runs.jsonl               one run record per line, append-only
  backups/<run>/<path>     pre-edit copies of files outside the repo, unless
                           backup --dest-root puts them under <dest-root>/backups/

Directories the script creates are made 0700. An existing directory above the
store, such as a shared .context/, keeps its mode; the store and everything
under it are restricted to the owner. Scratch lives under the current
workspace's .tmp/rocketclaw/ce-retro/.

Exit statuses:
  0  success
  2  command-line misuse
  3  cannot resolve a JJ workspace or repository (error "jj-workspace-unavailable")
  4  the store cannot be written (error "store-unwritable")
  5  the store path is unsafe: a symlink or not owned by you (error "store-unsafe")
  6  invalid input: a record outside the schema, a bad run name, or a
     missing backup source (error "invalid-input")
Failures print {"error": <name>, "reason": <text>}.
"""
import argparse
import glob
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

EXIT_NO_WORKSPACE = 3
EXIT_UNWRITABLE = 4
EXIT_UNSAFE = 5
EXIT_INVALID = 6

STATES = {"accepted", "routed", "routed-skipped", "approved-not-applied", "rejected"}
SIGNAL_STATES = {"accepted", "routed"}
DECISION_FIELDS = {"target", "kind", "state", "signal", "reason", "session_ids", "harness", "date"}
RUN_FIELDS = {"cutoffs", "date"}


class Failure(Exception):
    def __init__(self, code, error, reason):
        super().__init__(reason)
        self.code = code
        self.error = error
        self.reason = reason


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def jj(cwd, *args):
    try:
        result = subprocess.run(
            ["jj", "--ignore-working-copy", "--no-pager", "--color=never", *args],
            cwd=cwd, capture_output=True, text=True,
        )
    except OSError as e:
        raise Failure(EXIT_NO_WORKSPACE, "jj-workspace-unavailable", f"jj could not run: {e}")
    if result.returncode:
        raise Failure(EXIT_NO_WORKSPACE, "jj-workspace-unavailable", result.stderr.strip())
    return result.stdout


def roots(cwd):
    cwd = Path(cwd).resolve()
    workspace_root = next(
        (p for p in (cwd, *cwd.parents) if (p / ".jj").is_dir()),
        None,
    )
    if workspace_root is None:
        raise Failure(EXIT_NO_WORKSPACE, "jj-workspace-unavailable", f"{cwd} is not in a JJ workspace")
    listing = jj(workspace_root, "workspace", "list", "-T", 'name ++ "\\0" ++ if(root, root.absolute()) ++ "\\0"')
    parts = listing.split("\0")
    workspaces = sorted({os.path.realpath(path) for path in parts[1::2] if path} | {str(workspace_root)})
    unresolved = [name for name, path in zip(parts[::2], parts[1::2]) if not path]

    # A secondary workspace's .jj/repo is a path to the shared repo, not a directory.
    repo = workspace_root / ".jj" / "repo"
    try:
        if repo.is_file():
            repo = repo.parent / os.fsdecode(repo.read_bytes())
        repo = repo.resolve(strict=True)
        if not repo.is_dir():
            raise OSError(f"not a repository directory: {repo}")
    except (OSError, ValueError, RuntimeError) as e:
        raise Failure(EXIT_NO_WORKSPACE, "jj-workspace-unavailable", str(e))
    primary = str(repo.parent.parent)
    return {
        "repo_dir": str(repo),
        "workspace_root": str(workspace_root),
        "primary_workspace": primary if primary in workspaces else None,
        "workspaces": workspaces,
        "unresolved_workspaces": unresolved,
    }


def guard_dir(path, create, restrict):
    if os.path.islink(path):
        raise Failure(EXIT_UNSAFE, "store-unsafe", f"refusing symlink: {path}")
    if not os.path.exists(path):
        if not create:
            return False
        old = os.umask(0o077)
        try:
            os.mkdir(path)
        except FileExistsError:
            pass  # a concurrent run created it; the checks below still apply
        except OSError as e:
            raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"could not create {path}: {e}")
        finally:
            os.umask(old)
    st = os.lstat(path)
    if os.path.islink(path) or not os.path.isdir(path):
        raise Failure(EXIT_UNSAFE, "store-unsafe", f"not a directory: {path}")
    # Native Windows has no uid; there the symlink and directory checks above are the guard.
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise Failure(EXIT_UNSAFE, "store-unsafe", f"not owned by the current user: {path}")
    if restrict and st.st_mode & 0o077:
        try:
            os.chmod(path, st.st_mode & 0o700)
        except OSError as e:
            raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"could not restrict {path}: {e}")
    return True


def guard_chain(base, parts, create, restrict_from=0):
    path = base
    for i, part in enumerate(parts):
        path = os.path.join(path, part)
        if not guard_dir(path, create, i >= restrict_from):
            break
    return os.path.join(base, *parts)


def resolve_store(cwd, create=True):
    info = roots(cwd)
    store = guard_chain(info["repo_dir"], (".rocketclaw", "ce-retro"), create, restrict_from=1)
    if create and not os.access(store, os.W_OK | os.X_OK):
        raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"cannot write to {store}")
    return store


def scratch_root(workspace_root):
    return guard_chain(workspace_root, (".tmp", "rocketclaw", "ce-retro"), True, restrict_from=2)


def read_stdin_object(allowed):
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as e:
        raise Failure(EXIT_INVALID, "invalid-input", f"stdin is not JSON: {e}")
    if not isinstance(data, dict):
        raise Failure(EXIT_INVALID, "invalid-input", "stdin must be a JSON object")
    extra = sorted(set(data) - allowed)
    if extra:
        raise Failure(EXIT_INVALID, "invalid-input", f"fields outside the schema: {', '.join(extra)}")
    return data


def require_str(data, name):
    v = data.get(name)
    if not isinstance(v, str) or not v.strip():
        raise Failure(EXIT_INVALID, "invalid-input", f"{name} must be a non-empty string")
    return v


def parse_time(value, name):
    if not isinstance(value, str):
        raise Failure(EXIT_INVALID, "invalid-input", f"{name} must be an ISO 8601 time")
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise Failure(EXIT_INVALID, "invalid-input", f"{name} must be an ISO 8601 time: {value}")
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def append_line(path, obj):
    line = (json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    if os.path.islink(path):
        raise Failure(EXIT_UNSAFE, "store-unsafe", f"refusing symlink: {path}")
    try:
        fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as e:
        raise Failure(EXIT_UNSAFE, "store-unsafe", f"cannot open {path} safely: {e}")
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Failure(EXIT_UNSAFE, "store-unsafe", f"not a regular file: {path}")
        if fcntl:
            fcntl.flock(fd, fcntl.LOCK_EX)
        size = os.fstat(fd).st_size
        if size:
            os.lseek(fd, size - 1, os.SEEK_SET)
            if os.read(fd, 1) != b"\n":
                # An earlier write stopped mid-record; end it so this record stays readable.
                line = b"\n" + line
        view = memoryview(line)
        try:
            while view:
                view = view[os.write(fd, view):]
        except OSError as e:
            raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"could not finish writing {path}: {e}")
    finally:
        os.close(fd)


def parse_lines(lines):
    records, skipped = [], 0
    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            skipped += 1
            continue
        if isinstance(obj, dict):
            records.append(obj)
        else:
            skipped += 1
    return records, skipped


def read_lines(path):
    try:
        f = open(path, encoding="utf-8")
    except FileNotFoundError:
        return [], 0
    with f:
        return parse_lines(f)


def single_component(value, flag):
    if not value or value in (".", "..") or "/" in value or os.sep in value:
        raise Failure(EXIT_INVALID, "invalid-input", f"{flag} must be a single path component: {value!r}")
    return value


def cmd_roots(args):
    emit(roots(os.getcwd()))


def cmd_store(args):
    emit({"store": resolve_store(os.getcwd())})


def cmd_scratch(args):
    base = scratch_root(roots(os.getcwd())["workspace_root"])
    try:
        run = tempfile.mkdtemp(prefix=f"{datetime.now():%Y%m%d}-", dir=base)
    except OSError as e:
        raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"cannot create scratch under {base}: {e}")
    emit({"run_dir": run})


def cmd_record(args):
    data = read_stdin_object(DECISION_FIELDS)
    target = require_str(data, "target")
    kind = require_str(data, "kind")
    state = data.get("state")
    if state not in STATES:
        raise Failure(EXIT_INVALID, "invalid-input", f"state must be one of: {', '.join(sorted(STATES))}")
    detail = "signal" if state in SIGNAL_STATES else "reason"
    require_str(data, detail)
    harness = require_str(data, "harness")
    ids = data.get("session_ids")
    if not isinstance(ids, list) or not all(isinstance(i, str) and i for i in ids):
        raise Failure(EXIT_INVALID, "invalid-input", "session_ids must be a list of non-empty strings")
    date = data.get("date") or now_iso()
    parse_time(date, "date")

    rec = {
        "key": f"{target}::{kind}",
        "target": target,
        "kind": kind,
        "state": state,
        "session_ids": ids,
        "harness": harness,
        "date": date,
    }
    for name in ("signal", "reason"):
        if data.get(name):
            rec[name] = require_str(data, name)
    store = resolve_store(os.getcwd())
    append_line(os.path.join(store, "decisions.jsonl"), rec)
    emit({"recorded": rec})


def cmd_record_run(args):
    data = read_stdin_object(RUN_FIELDS)
    cutoffs = data.get("cutoffs")
    if not isinstance(cutoffs, dict):
        raise Failure(EXIT_INVALID, "invalid-input", "cutoffs must be an object of harness -> ISO time")
    for harness, value in cutoffs.items():
        if not harness.strip():
            raise Failure(EXIT_INVALID, "invalid-input", "harness names must be non-empty")
        parse_time(value, f"cutoffs.{harness}")
    date = data.get("date") or now_iso()
    parse_time(date, "date")
    rec = {"cutoffs": cutoffs, "date": date}
    store = resolve_store(os.getcwd())
    append_line(os.path.join(store, "runs.jsonl"), rec)
    emit({"recorded": rec})


def cmd_read(args):
    if bool(args.target) != bool(args.kind):
        raise Failure(EXIT_INVALID, "invalid-input", "--target and --kind go together")
    store = resolve_store(os.getcwd(), create=False)
    decisions, skipped_d = read_lines(os.path.join(store, "decisions.jsonl"))
    runs, skipped_r = read_lines(os.path.join(store, "runs.jsonl"))

    latest = {}
    for rec in decisions:
        if isinstance(rec.get("key"), str):
            latest[rec["key"]] = rec

    cutoffs, best = {}, {}
    for rec in runs:
        for harness, value in (rec.get("cutoffs") or {}).items():
            try:
                t = parse_time(value, harness)
            except Failure:
                continue
            if harness not in best or t > best[harness]:
                best[harness], cutoffs[harness] = t, value

    out = {
        "store": store,
        "decisions": list(latest.values()),
        "cutoffs": cutoffs,
        "unreadable_lines": skipped_d + skipped_r,
    }
    if args.target:
        key = f"{args.target}::{args.kind}"
        out["history"] = [r for r in decisions if r.get("key") == key]
    emit(out)


def backup_dest(backup_dir, source, pathmod=os.path):
    # A drive or UNC prefix becomes one ordinary component, so the result never escapes backup_dir.
    drive, rest = pathmod.splitdrive(source)
    parts = [p for p in rest.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    drive = "".join(c if c.isalnum() else "_" for c in drive).strip("_")
    if drive:
        parts.insert(0, drive)
    dest = pathmod.join(backup_dir, *parts)
    if pathmod.commonpath([backup_dir, dest]) != pathmod.normpath(backup_dir):
        raise Failure(EXIT_INVALID, "invalid-input", f"backup path escapes the backup directory: {source}")
    return dest


def cmd_backup(args):
    run = single_component(args.run, "--run")
    source = os.path.realpath(args.file)
    if not os.path.isfile(source):
        raise Failure(EXIT_INVALID, "invalid-input", f"not a file: {args.file}")
    if args.dest_root:
        root = run_dir(args.dest_root)
        if not guard_dir(root, False, False):
            raise Failure(EXIT_INVALID, "invalid-input", f"--dest-root does not exist: {args.dest_root}")
    else:
        root = resolve_store(os.getcwd())

    base = scratch_root(roots(os.getcwd())["workspace_root"])
    path = guard_chain(root, ("backups", run), True)
    dest = backup_dest(path, source)
    old = os.umask(0o077)
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.lexists(dest):
            emit({"backup": dest, "existing": True})
            return
        # Copy to a private temp file and publish it with a hard link, which fails if dest
        # exists: an interrupted copy must never be accepted later as a finished backup.
        fd, tmp = tempfile.mkstemp(dir=base, prefix=".partial-")
        try:
            with os.fdopen(fd, "wb") as out, open(source, "rb") as src:
                shutil.copyfileobj(src, out)
                out.flush()
                os.fsync(out.fileno())
            try:
                os.link(tmp, dest)
            except FileExistsError:
                emit({"backup": dest, "existing": True})
                return
        finally:
            os.unlink(tmp)
    except OSError as e:
        raise Failure(EXIT_UNWRITABLE, "store-unwritable", f"could not back up {source}: {e}")
    finally:
        os.umask(old)
    emit({"backup": dest, "existing": False})


HISTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-history")
SESSIONS_FILE = "sessions.jsonl"
ANTIGRAVITY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "antigravity.py")
HOME_VARS = {"claude": "CLAUDE_CONFIG_DIR", "codex": "CODEX_HOME", "pi": "PI_CODING_AGENT_DIR", "omp": "PI_CODING_AGENT_DIR"}
HISTORY_EXTRACTORS = (([os.path.join(HISTORY, "extract-skeleton.py")], ".skeleton.txt"), ([os.path.join(HISTORY, "extract-errors.py")], ".errors.txt"))
ANTIGRAVITY_EXTRACTORS = (([ANTIGRAVITY, "skeleton"], ".skeleton.txt"), ([ANTIGRAVITY, "errors"], ".errors.txt"))
ORCA_HOMES = {
    "codex": ("codex-accounts/*/home", "codex-accounts/*/home/.orca-set-aside-rollouts", "codex-runtime-home/home"),
    "claude": ("claude-profiles/*/home",),
}
APP_DATA_DIRS = ("~/Library/Application Support", os.environ.get("XDG_CONFIG_HOME") or "~/.config", os.environ.get("APPDATA"))
HOST_APPS = (
    ("T3 Code", "~/.t3/userdata", {"antigravity": ("providers/antigravity/*/antigravity-acp",)}),
    *(("Orca", f"{base}/orca", ORCA_HOMES) for base in APP_DATA_DIRS if base),
)
# Keeps each extract-metadata.py call well under the OS argument-length limit.
METADATA_CHUNK = 400
IS_WINDOWS = os.name == "nt"


def windows_bash():
    # Windows searches System32 before PATH, so a bare "bash" runs the WSL launcher, which
    # cannot see the host's session stores. Take an explicit setting, then a standard Git for
    # Windows install, then any other bash on PATH, and never System32's.
    env = os.environ
    system_root = env.get("SystemRoot") or r"C:\Windows"
    wsl_dirs = {os.path.normcase(os.path.join(system_root, d)) for d in ("System32", "Sysnative")}
    candidates = [env.get(key, "").strip() for key in ("ROCKETCLAW_BASH", "CLAUDE_CODE_GIT_BASH_PATH")]
    local = env.get("LOCALAPPDATA")
    git_roots = (env.get("ProgramW6432"), env.get("ProgramFiles") or r"C:\Program Files",
                 env.get("ProgramFiles(x86)") or r"C:\Program Files (x86)", local and os.path.join(local, "Programs"))
    for root in filter(None, git_roots):
        candidates += [os.path.join(root, "Git", "bin", "bash.exe"), os.path.join(root, "Git", "usr", "bin", "bash.exe")]
    for directory in filter(None, env.get("PATH", "").split(os.pathsep)):
        candidates += [os.path.join(directory, "bash.exe"), os.path.join(directory, "bash")]
    for path in filter(None, candidates):
        path = os.path.abspath(path)
        if os.path.isfile(path) and os.path.normcase(os.path.dirname(path)) not in wsl_dirs:
            return path
    raise Failure(EXIT_INVALID, "invalid-input",
                  "session discovery needs a native Bash with standard shell utilities; "
                  "set ROCKETCLAW_BASH to its bash.exe, outside System32's WSL launcher")


def run_dir(path):
    out = os.path.realpath(path)
    base = scratch_root(roots(os.getcwd())["workspace_root"])
    if os.path.dirname(out) != base or not os.path.isdir(out) or os.path.islink(path):
        raise Failure(EXIT_INVALID, "invalid-input", f"expected a run directory directly under {base}: {path}")
    guard_dir(out, False, True)
    return out


def session_roots(rows):
    parent_of = {r["session"]: r["parent_session"] for r in rows
                 if r.get("parent_session") and isinstance(r.get("session"), str) and r["session"] != r["parent_session"]}
    roots_by_row = {}
    for i, row in enumerate(rows):
        node, seen = row.get("parent_session"), set()
        if not node:
            continue
        while node in parent_of and node not in seen:
            seen.add(node)
            node = parent_of[node]
        roots_by_row[i] = node
    return roots_by_row


def host_app_homes():
    for app, folder, homes in HOST_APPS:
        folder = os.path.expanduser(folder)
        if os.path.isdir(folder):
            for harness, patterns in homes.items():
                found = {os.path.realpath(d) for p in patterns for d in glob.glob(os.path.join(glob.escape(folder), p)) if os.path.isdir(d)}
                yield app, folder, harness, sorted(found)


def modified_since(path, cutoff):
    try:
        return os.path.getmtime(path) >= cutoff
    except OSError:
        return False


def count_unread_compressed_rollouts(homes, cutoff, readable):
    names = set()
    for sessions in {os.path.realpath(os.path.join(home, "sessions")) for home in homes}:
        for folder, _, files in os.walk(sessions):
            names.update(f for f in files if f.endswith(".jsonl.zst") and f[:-4] not in readable and modified_since(os.path.join(folder, f), cutoff))
    return len(names)


def keep_largest_codex_copies(rows):
    def rollout(row):
        return os.path.basename(row["file"]) if row.get("platform") == "codex" else None

    best = {}
    for row in rows:
        name = rollout(row)
        if name and (name not in best or row["size"] > best[name]["size"]):
            best[name] = row
    return [row for row in rows if not rollout(row) or best[rollout(row)] is row]


def cmd_sessions(args):
    if args.days < 1:
        raise Failure(EXIT_INVALID, "invalid-input", "--days must be at least 1")
    out = run_dir(args.out)
    r = roots(os.getcwd())
    paths = r["workspaces"]
    name = os.path.basename(r["primary_workspace"] or r["workspace_root"])
    def flags(name):
        return [a for p in paths for a in (name, p)]

    stores, antigravity = [], {os.path.realpath(os.path.dirname(db)) for db in glob.glob(os.path.expanduser("~/.gemini/*/conversation_summaries.db"))}
    for spec in args.store or []:
        harness, _, store = spec.partition("=")
        if not store or harness not in (*HOME_VARS, "antigravity"):
            raise Failure(EXIT_INVALID, "invalid-input", f"--store wants HARNESS=DIR with HARNESS one of {', '.join(sorted((*HOME_VARS, 'antigravity')))}: {spec}")
        if not os.path.isdir(store):
            raise Failure(EXIT_INVALID, "invalid-input", f"--store directory does not exist: {store}")
        if harness == "antigravity":
            antigravity.add(os.path.realpath(store))
        else:
            stores.append((harness, os.path.realpath(store)))
    known = list(host_app_homes())
    for _, _, harness, homes in known:
        if harness == "antigravity":
            antigravity.update(homes)
        else:
            stores += [(harness, home) for home in homes if (harness, home) not in stores]
    cutoff = time.time() - args.days * 86400
    active = {("antigravity", s) for s in antigravity
              if any(modified_since(os.path.join(s, "conversation_summaries.db" + end), cutoff) for end in ("", "-wal"))}
    discover = [windows_bash() if IS_WINDOWS else "bash", os.path.join(HISTORY, "discover-sessions.sh"), name, str(args.days), "--include-subagents", *flags("--cwd")]
    files, seen = [], set()
    warnings = [f"workspace {name!r} has no registered root; sessions there may be missing"
                for name in r["unresolved_workspaces"]]
    for harness, store in [(None, None), *stores]:
        # An inherited session-dir override would win over the home passed here; empty counts as unset.
        env = dict(os.environ, **({HOME_VARS[harness]: store, "PI_CODING_AGENT_SESSION_DIR": ""} if harness else {}))
        found = subprocess.run(discover + (["--platform", harness] if harness else []), capture_output=True, text=True, env=env)
        got = [f for f in found.stdout.splitlines() if f]
        if found.returncode != 0:
            if not harness and not got:
                raise Failure(EXIT_INVALID, "invalid-input", f"session discovery failed: {found.stderr.strip()}")
            warnings.append(f"discovery{' in ' + store if store else ''} exited {found.returncode}, so some stores may be missing: {found.stderr.strip()[:300]}")
        # Codex discovery also lists ~/.agents/sessions, which says nothing about this home.
        if harness and any(f.startswith(os.path.join(store, "")) for f in got):
            active.add((harness, store))
        for f in got:
            real = os.path.realpath(f)
            if real not in seen:
                seen.add(real)
                files.append(f)
    codex_homes = [os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"), *(s for h, s in stores if h == "codex")]
    compressed = count_unread_compressed_rollouts(codex_homes, cutoff, {os.path.basename(f) for f in files})
    if compressed:
        warnings.append(f"{compressed} recent Codex session files across all projects are compressed (.jsonl.zst) and were not read")
    # An app that moves a home leaves the old one behind, so existing is not enough.
    to_find = [{"app": app, "folder": folder, "harness": harness} for app, folder, harness, homes in known
               if not any((harness, home) in active for home in homes)]

    rows, totals = [], {"files_processed": 0, "parse_errors": 0, "files_without_metadata": 0, "filtered_by_cwd": 0}
    filters = flags("--cwd-filter")
    for i in range(0, len(files), METADATA_CHUNK):
        meta = subprocess.run(
            [sys.executable, "-I", os.path.join(HISTORY, "extract-metadata.py"), "--no-ancestor", *filters, *files[i:i + METADATA_CHUNK]],
            capture_output=True, text=True,
        )
        if meta.returncode != 0:
            warnings.append(f"metadata failed on files {i + 1}-{i + len(files[i:i + METADATA_CHUNK])}: {meta.stderr.strip()[-300:]}")
        for obj in parse_lines(meta.stdout.splitlines())[0]:
            if obj.get("_meta"):
                for k in totals:
                    totals[k] += obj.get(k, 0)
            else:
                rows.append(obj)

    rows = keep_largest_codex_copies(rows)

    antigravity = sorted(antigravity)
    if antigravity:
        ag = subprocess.run(
            [sys.executable, "-I", ANTIGRAVITY, "sessions", "--days", str(args.days), *flags("--root"), *antigravity],
            capture_output=True, text=True,
        )
        if ag.returncode != 0:
            warnings.append(f"antigravity discovery failed: {ag.stderr.strip()[-300:]}")
        for obj in parse_lines(ag.stdout.splitlines())[0]:
            if obj.get("_meta"):
                warnings += [f"antigravity {w}" for w in obj.get("warnings", [])]
            else:
                rows.append(obj)

    roots_by_row = session_roots(rows)
    children = [row for row in rows if row.get("parent_session")]
    sessions = [row for row in rows if not row.get("parent_session")]
    subagents = {}
    for i, root in roots_by_row.items():
        n, size = subagents.get(root, (0, 0))
        subagents[root] = (n + 1, size + rows[i].get("size", 0))
    counts = {}
    for row in sessions:
        n, size = subagents.get(row.get("session"), (0, 0))
        row["subagents"], row["subagent_size"] = n, size
        c = counts.setdefault(row.get("platform", "unknown"), {"sessions": 0, "subagents": 0})
        c["sessions"] += 1
        c["subagents"] += n
    sessions.sort(key=lambda s: s.get("last_ts") or s.get("ts") or "", reverse=True)

    dest = os.path.join(out, SESSIONS_FILE)
    with open(dest, "w", encoding="utf-8") as f:
        for row in sessions + children:
            f.write(json.dumps(row) + "\n")
    searched = {"antigravity": antigravity} if antigravity else {}
    for harness, store in stores:
        searched.setdefault(harness, []).append(store)
    emit({"wrote": dest, "by_harness": counts, "stores_searched": searched, "stores_to_find": to_find, "files_searched": len(files), **totals, "warnings": warnings})


def extract_one(job):
    command, source, dest = job
    with open(source, "rb") as fin:
        r = subprocess.run([sys.executable, "-I", *command, "--output", dest], stdin=fin, capture_output=True, text=True)
    try:
        status = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        status = {}
    return r.returncode == 0, status


def extract_target(row, dest_dir):
    if row.get("platform") == "antigravity":
        # Every Antigravity transcript has the same file name, so name its extracts after the conversation.
        return row["file"], os.path.join(dest_dir, f"{single_component(row['session'], 'session id')}.jsonl"), ANTIGRAVITY_EXTRACTORS
    return row["file"], os.path.join(dest_dir, os.path.basename(row["file"])), HISTORY_EXTRACTORS


def cmd_extract(args):
    out = run_dir(args.out)
    rows, _ = read_lines(os.path.join(out, SESSIONS_FILE))
    if not rows:
        raise Failure(EXIT_INVALID, "invalid-input", f"no {SESSIONS_FILE} in {out}; run sessions first")
    tops = [r for r in rows if not r.get("parent_session") and isinstance(r.get("session"), str)]

    chosen = []
    for want in args.session:
        hits = [r for r in tops if r["session"] == want] or [r for r in tops if r["session"].startswith(want)]
        if len(hits) != 1:
            raise Failure(EXIT_INVALID, "invalid-input", f"session {want!r} matches {len(hits)} sessions")
        chosen.append(hits[0])

    summary = {"dir": os.path.join(out, "extracts"), "sessions": {}, "unrecognized": [], "failed": [], "no_transcript": []}
    roots_by_row = session_roots(rows)
    plan = []
    for top in chosen:
        sid = single_component(top["session"], "session id")
        dest_dir = guard_chain(out, ("extracts", sid), True)
        members = [top] + [rows[i] for i, root in roots_by_row.items() if root == sid]
        plan.append((sid, [extract_target(m, dest_dir) for m in members if m.get("file")]))
        summary["no_transcript"] += [m["session"] for m in members if not m.get("file")]

    jobs = [(command, source, base + suffix) for _, targets in plan for source, base, extractors in targets
            for command, suffix in extractors]
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        results = iter(pool.map(extract_one, jobs))

    for sid, targets in plan:
        size = 0
        for source, _, _ in targets:
            (ok, skel), (ok_err, err) = next(results), next(results)
            if not (ok and ok_err):
                summary["failed"].append(source)
            elif skel.get("warning") or not (skel.get("user") or skel.get("assistant") or skel.get("tool")):
                summary["unrecognized"].append(source)
            size += skel.get("bytes", 0) + err.get("bytes", 0)
        summary["sessions"][sid] = {"files": len(targets), "bytes": size}
    emit(summary)


def main():
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=(
            "record reads one JSON object on stdin: target, kind, state, session_ids, harness, "
            "plus signal (accepted, routed) or reason (routed-skipped, approved-not-applied, rejected), "
            "and an optional date (UTC ISO; defaults to now). Any other field is refused. "
            "record-run reads {\"cutoffs\": {<harness>: <ISO time>}, \"date\"?: <ISO time>} on stdin."
        ),
    )
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("roots", help="shared JJ repository and registered workspace roots")
    sub.add_parser("store", help="resolve and create the shared JJ ledger store")
    sub.add_parser("scratch", help="create a private run directory under the current workspace's .tmp/")
    sub.add_parser("record", help="append one decision record read from stdin")
    sub.add_parser("record-run", help="append one run record of per-harness cutoffs read from stdin")
    rd = sub.add_parser("read", help="latest decision per key, per-harness cutoffs, optional history")
    rd.add_argument("--target", help="with --kind: every record on this target and friction kind")
    rd.add_argument("--kind")
    bk = sub.add_parser("backup", help="copy a file outside the repo into backups/<run>/ before editing it")
    bk.add_argument("--run", required=True, help="run name, one path component")
    bk.add_argument("--file", required=True)
    bk.add_argument("--dest-root", help="put backups/<run>/ under this existing directory instead of the store")
    ss = sub.add_parser("sessions", help=f"find this repo's sessions and subagents from every workspace; write <out>/{SESSIONS_FILE}")
    ss.add_argument("--days", type=int, required=True)
    ss.add_argument("--out", required=True, help="this run's scratch directory")
    ss.add_argument("--store", action="append", metavar="HARNESS=DIR",
                    help="also search a harness home a host app moved: claude, codex, pi, or omp home, or an antigravity store; repeatable")
    ex = sub.add_parser("extract", help="extract skeletons and errors for sessions and their subagents into <out>/extracts/<session>/")
    ex.add_argument("--out", required=True, help="this run's scratch directory, holding the sessions output")
    ex.add_argument("session", nargs="+", help="session id or unique prefix")
    args = p.parse_args()

    handlers = {
        "roots": cmd_roots,
        "store": cmd_store,
        "scratch": cmd_scratch,
        "record": cmd_record,
        "record-run": cmd_record_run,
        "read": cmd_read,
        "backup": cmd_backup,
        "sessions": cmd_sessions,
        "extract": cmd_extract,
    }
    try:
        handlers[args.command](args)
    except Failure as f:
        emit({"error": f.error, "reason": f.reason})
        sys.exit(f.code)


if __name__ == "__main__":
    main()
