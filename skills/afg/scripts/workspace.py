"""JJ facts shared by the AFG command-line helpers."""
import json
import difflib
import os
import subprocess


REPOSITORY_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                  "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_PREFIX")


def run(args, path, **kwargs):
    env = kwargs.pop("env", os.environ)
    env = {k: v for k, v in env.items() if k not in REPOSITORY_ENV}
    result = subprocess.run(args, cwd=os.path.realpath(path), env=env, capture_output=True,
                            timeout=180, **kwargs)
    result.stdout = result.stdout.decode("utf-8", "surrogateescape")
    result.stderr = result.stderr.decode("utf-8", "surrogateescape")
    return result


def root(path="."):
    result = run(["jj", "workspace", "root"], path)
    return result.stdout.strip() if result.returncode == 0 else None


def jj(*args, cwd=None, snapshot=False):
    path = root(cwd or ".")
    if path is None:
        raise ValueError(f"no JJ workspace at {os.path.realpath(cwd or '.')}")
    options = ["--no-pager", "--color=never"]
    if not snapshot:
        options.append("--ignore-working-copy")
    return run(["jj", *options, *args], path)


def entries(path=None):
    result = jj("workspace", "list", "-T",
                'name ++ "\\0" ++ root ++ "\\0" ++ target.commit_id() ++ "\\0"', cwd=path)
    if result.returncode:
        raise ValueError(result.stderr.strip())
    fields = result.stdout.removesuffix("\0").split("\0")
    return list(zip(fields[::3], fields[1::3], fields[2::3]))


def main_root(path=None):
    workspaces = entries(path)
    primary = [p for _, p, _ in workspaces if p and os.path.isdir(os.path.join(p, ".jj", "repo"))]
    if len(primary) != 1:
        raise ValueError("cannot identify the main JJ workspace")
    return primary[0]


def literal(path):
    return f"file:{json.dumps(path, ensure_ascii=False)}"


def revision(ref, path=None):
    result = jj("log", "--no-graph", "-r", ref, "-T", 'commit_id ++ "\\n"', cwd=path)
    if len(result.stdout.splitlines()) != 1 and result.returncode == 0:
        return subprocess.CompletedProcess(result.args, 1, "", f"{ref!r} did not resolve to exactly one commit")
    return result


def remote_url(name="origin", path=None):
    result = jj("git", "remote", "list", cwd=path)
    return next((line.partition(" ")[2] for line in result.stdout.splitlines()
                 if line.partition(" ")[0] == name), "")


def remote_bookmark(remote, name):
    return f"remote_bookmarks(exact:{json.dumps(name)}, remote=exact:{json.dumps(remote)})"


def gh(*args, cwd=None, env=None):
    path = root(cwd or ".")
    if path is None:
        raise ValueError("gh requires a JJ workspace")
    result = jj("git", "root", cwd=path)
    if result.returncode:
        return result
    # run() removes inherited repository variables, so supply the verified one here.
    context = {k: v for k, v in (env or os.environ).items() if k not in REPOSITORY_ENV}
    context["GIT_DIR"] = os.path.realpath(os.path.join(path, result.stdout.strip()))
    return subprocess.run(["gh", *args], cwd=path, env=context, capture_output=True,
                          encoding="utf-8", errors="surrogateescape", timeout=180)


def mode(entry):
    return (f'if({entry}.normal_value(), '
            f'if({entry}.file_type() == "symlink", "120000", '
            f'if({entry}.file_type() == "git-submodule", "160000", '
            f'if({entry}.executable(), "100755", "100644"))), '
            f'if({entry}.conflict(), "160000", "000000"))')


def tree(ref, *paths, cwd=None):
    return jj("file", "list", "-r", ref, "-T",
              f'{mode("self")} ++ " " ++ file_type ++ " " ++ normal_value ++ "\\t" ++ path ++ "\\0"',
              "--", *paths, cwd=cwd)


def extras(path, ref):
    """List files outside the tracked tree, including files JJ ignores."""
    result = jj("file", "list", "-r", ref, "-T", 'path ++ "\\0"', cwd=path)
    if result.returncode:
        raise ValueError(result.stderr.strip())
    tracked = set(result.stdout.split("\0")) - {""}
    expected_dirs = set()
    for file in tracked:
        prefix = os.path.dirname(file)
        while prefix and prefix not in expected_dirs:
            expected_dirs.add(prefix)
            prefix = os.path.dirname(prefix)
    unknown = []
    for folder, dirs, files in os.walk(path, followlinks=False):
        if folder == path:
            dirs[:] = [d for d in dirs if d not in (".jj", ".git")]
            files = [f for f in files if f not in (".jj", ".git")]
        for name in files + dirs:
            relative = os.path.relpath(os.path.join(folder, name), path)
            if relative not in tracked and relative not in expected_dirs:
                unknown.append(relative)
    return unknown


def ignored(path, relative):
    """Prove a literal private path is excluded; ambiguous rules fail closed."""
    result = jj("git", "root", cwd=path)
    rules = []
    if result.returncode == 0:
        rules.append(os.path.join(path, result.stdout.strip(), "info", "exclude"))
    rules.append(os.path.join(path, ".gitignore"))
    answer = False
    for rule_file in rules:
        try:
            with open(rule_file, encoding="utf-8") as source:
                for line in source:
                    rule = line.rstrip("\r\n")
                    if rule.startswith("!"):
                        answer = False
                    elif rule and not rule.startswith("#") and not any(c in rule for c in "*?[]\\"):
                        rule = rule.removeprefix("/")
                        if relative == rule or (rule.endswith("/") and relative.startswith(rule)):
                            answer = True
        except FileNotFoundError:
            continue
    return answer


def show(ref, path, cwd=None):
    result = jj("file", "show", "-r", ref, "--", literal(path), cwd=cwd)
    if result.returncode == 0 and result.stderr.startswith("Warning: Path "):
        result.returncode = 1
    return result


def diff(base, head, *paths, cwd=None):
    template = ' ++ "\\0" ++ '.join((mode("source"), mode("target"), 'source.normal_value()',
                                   'target.normal_value()', 'status_char', 'source.path()', 'target.path()')) + ' ++ "\\0"'
    result = jj("diff", "--from", base, "--to", head, "-T", template, "--", *paths, cwd=cwd)
    values = result.stdout.removesuffix("\0").split("\0") if result.stdout else []
    return result, list(zip(*(values[i::7] for i in range(7))))


def bookmarks(cwd=None):
    return jj("bookmark", "list", "-T",
              'if(!remote && !conflict && present, "refs/heads/" ++ name ++ " " ++ normal_target.commit_id() ++ "\\n")',
              cwd=cwd)


def fetch(remote, branch, cwd=None):
    result = jj("git", "fetch", "--config", "git.abandon-unreachable-commits=false",
                "--remote", f"exact:{remote}", "--branch", f"exact:{branch}", cwd=cwd)
    if "No matching branches found" in result.stderr:
        result.returncode = 1
    return result


def history(*args, cwd=None):
    """Read the tree, graph, or patch representation consumed by the receipt and policy checks."""
    def outcome(code=0, stdout="", stderr=""):
        return subprocess.CompletedProcess(args, code, stdout, stderr)

    cmd, *rest = args
    invoke = lambda *a: jj(*a, cwd=cwd)
    resolve = lambda ref: revision(ref, cwd)
    if cmd == "merge-base":
        if rest[0] == "--is-ancestor":
            left, right = rest[1:]
            result = invoke("log", "--no-graph", "-r", f"({left}) & ::({right})", "-T", "commit_id")
            return outcome(2, stderr=result.stderr) if result.returncode else outcome(0 if result.stdout else 1)
        return resolve(f"fork_point(({rest[0]}) | ({rest[1]}))")
    if cmd == "show":
        ref, _, path = rest[0].partition(":")
        return show(ref, path, cwd)
    if cmd == "for-each-ref":
        return bookmarks(cwd)
    if cmd == "ls-files":
        result = tree("@", cwd=cwd)
        return result
    if cmd == "ls-tree":
        index = rest.index("--") if "--" in rest else len(rest)
        ref = rest[index - 1]
        pattern = "root:" if "-r" in rest else "root-file:"
        paths = [pattern + json.dumps(p.removeprefix(":(top,literal)"), ensure_ascii=False) for p in rest[index + 1:]]
        result = tree(ref, *paths, cwd=cwd)
        if result.returncode:
            return result
        rows = []
        for row in result.stdout.split("\0"):
            if row:
                meta, path = row.split("\t", 1)
                kind = meta.split(" ")[1]
                rows.append(path if "--name-only" in rest else
                            meta.replace(f" {kind} ", " blob " if kind in ("file", "symlink") else f" {kind} ") + "\t" + path)
        return outcome(stdout="".join(row + ("\0" if "-z" in rest else "\n") for row in rows))
    if cmd in ("log", "rev-list"):
        refs = [x for x in rest if not x.startswith("-") and x not in ("1",)]
        revset = " | ".join(f"({x})" for x in refs if not x.startswith("^"))
        for ref in (x[1:] for x in refs if x.startswith("^")):
            revset = f"({revset}) ~ ::({ref})"
        if cmd == "log" and not any(".." in x for x in refs) and "--grep=" in " ".join(rest):
            pattern = next(x.removeprefix("--grep=") for x in rest if x.startswith("--grep="))
            revset = f"::({revset}) & description(regex:{json.dumps('(?i)' + pattern)})"
        fmt = next((x[9:] for x in rest if x.startswith("--format=")), None)
        templates = {
            "%B": 'description ++ "\\n"',
            "%P": 'parents.map(|p| p.commit_id()).join(" ") ++ "\\n"',
            "%H %ae %ce": 'commit_id ++ " " ++ author.email() ++ " " ++ committer.email() ++ "\\n"',
            "%cI%x00%B%x01": 'committer.timestamp().format("%Y-%m-%dT%H:%M:%S%:z") ++ "\\0" ++ description ++ "\\x01"',
        }
        if "--name-only" in rest:
            result = invoke("log", "--no-graph", "-r", revset,
                            "-T", 'commit_id ++ " " ++ parents.map(|p| p.commit_id()).join(" ") ++ "\\n"')
            if result.returncode:
                return result
            names = []
            for line in result.stdout.splitlines():
                commit, *parents = line.split()
                for parent in parents:
                    comparison = diff(parent, commit, cwd=cwd)
                    if comparison[0].returncode:
                        return comparison[0]
                    names.extend(p for row in comparison[1] for p in row[-2:])
            return outcome(stdout="\0".join(names))
        if "--count" in rest:
            result = invoke("log", "--no-graph", "-r", revset, "-T", 'commit_id ++ "\\n"')
            return result if result.returncode else outcome(stdout=str(len(result.stdout.splitlines())))
        return invoke("log", "--no-graph", "-r", revset, "-T",
                      templates.get(fmt, 'commit_id ++ " " ++ parents.map(|p| p.commit_id()).join(" ") ++ "\\n"'),
                      *(["--limit", "1"] if "-1" in rest or "-n" in rest else []))
    if cmd == "diff":
        index = rest.index("--") if "--" in rest else len(rest)
        base, head = [a for a in rest[:index] if not a.startswith("-")]
        paths = [literal(p.removeprefix(":(top,literal)")) for p in rest[index + 1:]]
        if "-U0" in rest:
            return invoke("diff", "--from", base, "--to", head, "--git", "--context", "0", "--", *paths)
        result, rows = diff(base, head, *paths, cwd=cwd)
        if result.returncode:
            return result
        if "--no-renames" in rest:
            rows = [piece for old, new, before, after, status, src, dst in rows
                    for piece in ([("000000", new, "", after, "A", dst, dst)] if status == "C" else
                                  [(old, "000000", before, "", "D", src, src), ("000000", new, "", after, "A", dst, dst)]
                                  if status == "R" else [(old, new, before, after, status, src, dst)])]
            rows.sort(key=lambda row: row[-1])
        if "--name-only" in rest:
            return outcome(stdout="".join(dst + "\0" for _, _, _, _, status, _, dst in rows
                                          if "--diff-filter=D" not in rest or status == "D"))
        if "--raw" in rest:
            return outcome(stdout="".join(f":{old} {new} {before or '0' * 40} {after or '0' * 40} {status}\0"
                                          + (src + "\0" if status in "RC" else "") + dst + "\0"
                                          for old, new, before, after, status, src, dst in rows))
        if "--numstat" in rest:
            stats = []
            for old, new, _, _, _, src, dst in rows:
                if any(m not in ("000000", "100644", "100755") for m in (old, new)):
                    stats.append(f"-\t-\t{dst}")
                    continue
                sides = []
                for m, ref, name in ((old, base, src), (new, head, dst)):
                    if m == "000000":
                        sides.append("")
                    else:
                        content = show(ref, name, cwd)
                        if content.returncode:
                            return content
                        sides.append(content.stdout)
                if any("\0" in text for text in sides):
                    added = removed = "-"
                else:
                    removed = added = 0
                    chunks = difflib.SequenceMatcher(None, *[s.splitlines(keepends=True) for s in sides], autojunk=False)
                    for op, a, b, c, d in chunks.get_opcodes():
                        if op != "equal":
                            removed += b - a
                            added += d - c
                stats.append(f"{added}\t{removed}\t{dst}")
            separator = "\0" if "-z" in rest else "\n"
            return outcome(stdout=separator.join(stats))
    raise ValueError(f"unsupported history query: {args!r}")
