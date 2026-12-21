#!/usr/bin/env python3
"""Policy, state and landing gate for afg.

This script is the only writer of autonomous-mode state and the only path through which
autonomous mode merges, pushes to the default branch, updates a PR branch, or closes
an item. It reads policy and GitHub facts itself; a caller supplies only what to
act on and receipts the script checks.

Every subcommand prints one JSON object. Exit statuses:
  0  done, or allowed
  1  denied (the object carries "reasons")
  2  command-line misuse
  3  the repository, GitHub, or the store could not be read or written
Anything unreadable denies. --dry-run evaluates and writes nothing.

Store: <main checkout>/.context/afg/, shared by linked workspaces.
An existing legacy store remains in use so leases and receipts are preserved.
  state.json    the run lease
  ledger.jsonl  append-only events: run, job, job-end, worker, worker-end, adopt, receipt, rule,
                main-check, looked, blocked, chose, audit, flags,
                upstream-rules, upstream-search, upstream-judge, upstream-ready, upstream-verdict,
                park, answer, retire, land-intent, land, rejected, close, update
  allowance.json  optional, written by whatever shares this machine's capacity
                across repositories: {"version": 1, "jobs": <at once>, "expires_at": <UTC>}, and
                optionally "work" (kinds of the contract), "tokens" and "granted_at".
                Present, it bounds every new job; this script only reads it.
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote, urlsplit
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache

try:
    import fcntl
except ImportError:
    fcntl = None

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import contract  # noqa: E402  the files beside this one
import page  # noqa: E402
import upstream  # noqa: E402
import usage  # noqa: E402

LEASE_TTL = timedelta(hours=3)
EARN_AFTER = 5
LEVELS = ["report", "pr", "babysit", "merge"]
PROFILES = ["cautious", "balanced", "hands-off"]
MOTIONS = ["main-red", "bugs", "security", "backlog", "stack", "climb", "create"]
DEFAULT_MOTIONS = ["main-red", "bugs", "backlog", "stack"]
# motion -> (start, ceiling) per profile
_REPAIR = [("pr", "pr"), ("babysit", "merge"), ("merge", "merge")]
TABLE = {
    "main-red": _REPAIR,
    "bugs": _REPAIR,
    "backlog": _REPAIR,
    "stack": _REPAIR,
    "security": [("pr", "pr"), ("pr", "pr"), ("pr", "merge")],
    "climb": [("report", "report"), ("pr", "merge"), ("merge", "merge")],
    "create": [("report", "report"), ("pr", "pr"), ("pr", "merge")],
    # Upstream only, where nothing lands.
    "tend": [("pr", "pr")] * 3,
}
# The skill a job's work must have gone through. lfg is how work gets done; a measured search is the exception.
CALLEES = {"climb": ["ce-optimize", "lfg"], "tend": ["lfg"]}
# A job that answers someone's request records who asked.
ORIGIN_REQUIRED = {"bugs", "security", "backlog"}
# Nobody asked for this work, so the run says before it starts what the result would change.
DECIDES = {"climb", "create"}
DECISION_FORM = "if this comes out X we do Y, otherwise Z"
DECISION = re.compile(r"\s*if\b.+\botherwise\b.*\w", re.I | re.S)
# Jobs in a row that may take up one idea while another has had none.
FOLLOW_UPS = 2
DEFAULTS = {"autonomous_motions": DEFAULT_MOTIONS, "autonomous_jobs_per_hour": None, "autonomous_open_pr_cap": 5,
            "autonomous_overrides": [], "autonomous_trusted_authors": [], "autonomous_babysit_authors": [],
            "autonomous_rules": [], "autonomous_landing_steps": [], "autonomous_judges": [], "autonomous_ignored_checks": [], "autonomous_checks": [],
            "autonomous_landing": "pull-request", "autonomous_ci": "required", "autonomous_merge_method": None,
            "autonomous_target_branch": None}
CHOICES = {"autonomous_landing": ["pull-request", "direct", "upstream"], "autonomous_ci": ["required", "if-running", "ignored"],
           "autonomous_merge_method": ["squash", "rebase", "merge"]}
# How work lands is the repository's own rule; a local file may repeat it, never replace it.
FIXED = ["autonomous_landing", "autonomous_ci", "autonomous_merge_method", "autonomous_checks", "autonomous_ignored_checks",
         "autonomous_target_branch"]
# One branch, named exactly: no pattern, no ref syntax. Who approves it is the default branch's policy alone.
TARGET = re.compile(r"(?!.*\.\.)(?!.*//)(?!.*@\{)(?!.*\.lock$)(?!.*/$)(?!.*\.$)[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")
# The approved landing branch of the policy read last, or None. Receipts and landings carry it, so one never counts for another.
ONTO = None
PARK_DAYS = 7
# What parked work may wait for, and for how long at most.
UNTIL = re.compile(r"date:([0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01]))|pr:([1-9][0-9]*)")
WAIT_DAYS = 30
# How many recent entries a digest prints of the kinds the owner need not be told, and how much of a long text and a hash.
DIGEST_RECENT, DIGEST_TEXT, DIGEST_HASH = 5, 160, 12
# How long a choice can still be checked and a reader's flags stay shown, and how much a reader may flag.
TRAIL_DAYS, FLAG_MAX, FLAG_TEXT = 7, 10, 400
ITEM_KINDS = ("pr", "issue", "main", "idea", "security", "commit", "sweep", "setting")
EVIDENCE = re.compile(r"^(commit:[0-9a-f]{40}|(pr|issue):[1-9][0-9]*)$")
JOBS_AT_ONCE = 2
JOBS_WITH_ROOM = 4
BUSY_PER_CPU = 4
LANES = 3
MACHINE_WAIT = 2 * 3600
# What can keep a job from starting now and passes without anyone deciding anything.
PASSING = {"machine-busy", "allowance-spent", "jobs-at-once"}
KEYS = {
    "autonomous_profile": "str",
    "autonomous_motions": "list",
    "autonomous_overrides": "maps",
    "autonomous_trusted_authors": "list",
    "autonomous_babysit_authors": "list",
    "autonomous_rules": "list",
    "autonomous_jobs_per_hour": "int",
    "autonomous_open_pr_cap": "int",
    "autonomous_landing": "str",
    "autonomous_ci": "str",
    "autonomous_merge_method": "str",
    "autonomous_checks": "maps",
    "autonomous_landing_steps": "list",
    "autonomous_judges": "list",
    "autonomous_ignored_checks": "list",
    "autonomous_upstream_open": "int",
    "autonomous_target_branch": "str",
}
OK_CONCLUSIONS = {"success", "neutral", "skipped"}
NOT_CI = {"issues", "issue_comment", "schedule", "workflow_dispatch", "discussion", "discussion_comment", "label",
          "milestone", "watch", "fork", "gollum", "public", "page_build", "pull_request_review_comment"}
SHA = re.compile(r"^[0-9a-f]{40}$")
TOKEN_HEX = 16

# Changes a human always lands. Matched against old and new paths, lowercased.
HARD_PATHS = [
    ("judge", rf"^(?:{re.escape(contract.PATH)}|{re.escape(contract.OLD)})$|^\.github/promises\.svg$"),
    ("judge", r"(^|/)\.(github|gitlab|circleci|buildkite|husky|rocketclaw|compound[-]engineering|opencode|claude|codex|cursor|agents|vscode|devcontainer)/"),
    ("judge", r"(^|/)(\.gitlab-ci\.ya?ml|\.travis\.yml|azure-pipelines\.ya?ml|bitbucket-pipelines\.ya?ml|jenkinsfile|appveyor\.yml|\.drone\.yml)$|(^|/)\.githooks/"),
    ("judge", r"(^|/)(karma\.conf\.[^/]+|\.mocharc[^/]*|\.eslintrc[^/]*|phpunit\.xml[^/]*|[^/]*\.workspace\.[^/]+|jest\.setup\.[^/]+|tsconfig[^/]*\.json|turbo\.json|nx\.json|build\.gradle[^/]*|\.swcrc|biome\.jsonc?)$"),
    ("judge", r"(^|/)(\.pnpmfile\.c?js|pnpm-workspace\.yaml|build\.rs|gradlew[^/]*|pom\.xml|noxfile\.py|cmakelists\.txt|taskfile\.ya?ml|deno\.jsonc?|\.?mise\.toml|\.envrc|\.cursorrules|claude\.local\.md|action\.ya?ml|\.releaserc[^/]*)$|(^|/)(\.yarn|\.cargo|\.mvn)/"),
    # Installed packages are never source, and a tool's own settings decide what it reports.
    ("judge", r"(^|/)(node_modules|\.venv|venv|site-packages|vendor/bundle)/|\.env$"),
    ("judge", r"(^|/)\.[^/]+(rc|\.ya?ml|\.jsonc?|\.toml|\.c?js|\.ini|ignore)$|\.config\.[^/]+$"),
    ("judge", r"(^|/)(agents|claude|gemini|coding_standards|review)\.md$"),
    ("judge", r"(^|/)(\.mcp\.json|\.gitattributes|\.gitmodules|codeowners|makefile|rakefile|justfile|dockerfile[^/]*|docker-compose[^/]*|conftest\.py|pytest\.ini|tox\.ini|setup\.(py|cfg)|lefthook\.ya?ml|\.pre-commit-config\.ya?ml|\.npmrc|\.yarnrc[^/]*|bunfig\.toml|\.bundle/config|\.rspec)$"),
    ("judge", r"(^|/)(jest|vitest|vite|playwright|cypress|babel|webpack|rollup|eslint|karma|metro)[^/]*\.config\.[^/]+$"),
    ("judge", r"(^|/)(spec|test|tests)/(.*_helper\.rb|setup\.[^/]+|rails_helper\.rb)$"),
    ("judge", r"(^|/)(bin|script|scripts)/"),
    ("migration", r"(^|/)(migrations?|migrate)/|(^|/)(schema|structure)\.(rb|sql|prisma)$|\.sql$"),
    ("permissions", r"(^|[/_.-])(auth|oauth|sso|saml|authn|authz|authentication|authorization|permissions?|policies|policy|roles?|acl|rbac|sessions?|login|passwords?|iam)([/_.-]|$)"),
    ("billing", r"(^|[/_.-])(billing|payments?|stripe|subscriptions?|invoices?|checkout|pricing|charges?|refunds?)([/_.-]|$)"),
    ("secrets", r"(^|/)\.env([.]|$)|\.(pem|key|p12|pfx|keystore)$|(^|[/_.-])(secrets?|credentials?)([/_.-]|$)"),
    ("release", r"(^|/)(version|\.goreleaser[^/]*|release[^/]*|changelog\.md|.*\.gemspec|fastlane/.*)$|(^|/)(terraform|k8s|helm|deploy)/|\.tf$"),
]
HARD_LINES = [
    ("data-deletion", r"\b(drop\s+(table|column|database)|truncate\s+table|delete\s+from)\b|\b(delete_all|destroy_all|deleteMany|drop_table|remove_column)\b"),
    ("secrets", r"BEGIN [A-Z ]*PRIVATE KEY|(api[_-]?key|secret|password|access[_-]?token)['\"]?\s*[:=]\s*['\"][^'\"]{8,}"),
]
TEST_FILE = re.compile(r"(^|/)(tests?|specs?|__tests__|e2e|cypress)/|[._-](test|spec)\.[^/]+$|(^|/)test_[^/]+\.py$")
NOT_A_TEST = re.compile(r"^\s*($|//|#\s|import\s[^'\"]*\sfrom\s*['\"][^'\"]+['\"];?\s*$|from\s+\S+\s+import\s+[\w, ]+$)")
# What decides only what a check reports. Anything else that judges a change can also run, grant or publish.
GUARD = re.compile(
    r"(^|/)(\.rubocop[^/]*\.ya?ml|\.eslintrc(\.json|\.ya?ml)?|\.eslintignore|\.prettierrc(\.json|\.ya?ml)?|\.prettierignore|"
    r"\.stylelintrc(\.json|\.ya?ml)?|\.stylelintignore|\.oxlintrc\.json|biome\.jsonc?|\.markdownlint(\.json|\.ya?ml)?|\.golangci\.ya?ml|\.flake8|\.pylintrc|"
    r"\.?ruff\.toml|\.erb[-_]lint\.ya?ml|\.reek\.ya?ml|\.standard\.ya?ml|\.editorconfig|brakeman\.ignore)$")
# The project's own test folder, which nothing ships from.
OWN_TEST = re.compile(r"^((desktop|demo|frontend|sync|bridge|live|web)/)?(test|tests|spec)/")
# Dependency manifests pass only when nothing but version numbers changed.
MANIFEST = re.compile(r"(^|/)(package\.json|gemfile|cargo\.toml|pyproject\.toml|go\.mod|requirements[^/]*\.txt|composer\.json)$")
LOCKFILE = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|gemfile\.lock|cargo\.lock|poetry\.lock|uv\.lock|go\.sum|composer\.lock)$")
VERSION = re.compile(r"v?\d+(?:\.\d+)+(?:[-+.][0-9A-Za-z.-]+)?")


class Failure(Exception):
    pass


# What a read raises when a fact is missing, malformed or out of reach.
UNREADABLE = (Failure, OSError, KeyError, TypeError, ValueError, AttributeError)


def emit(obj, code=0):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    return code


def deny(*reasons, **extra):
    return emit({"allowed": False, "reasons": list(dict.fromkeys(reasons)), **extra}, 1)


def now():
    return datetime.now(timezone.utc)


def iso(t):
    return t.isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# --- processes ---------------------------------------------------------------

def _env():
    env = dict(os.environ)
    for k in ("GH_REPO", "GH_FORCE_TTY", "CLICOLOR_FORCE", "FORCE_COLOR"):
        env.pop(k, None)
    env.update(NO_COLOR="1", GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1")
    return env


def run(args, cwd=None, timeout=180, env=None):
    try:
        p = subprocess.run(args, cwd=cwd, env=_env() if env is None else env, capture_output=True, timeout=timeout)
        # Decoded here so a carriage return inside a line is kept, not turned into a line end.
        p.stdout, p.stderr = (x.decode("utf-8", "surrogateescape") for x in (p.stdout, p.stderr))
        return p
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Failure(f"{args[0]} could not run: {e}")


def jj_env():
    env = {key: value for key, value in _env().items() if not key.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def workspace_root(cwd=None):
    root = run(["jj", "workspace", "root", "--ignore-working-copy"],
               cwd=os.path.abspath(cwd or os.getcwd()), env=jj_env())
    if root.returncode or not os.path.isabs(root.stdout.strip()):
        raise Failure(f"cannot resolve JJ workspace: {root.stderr.strip()}")
    return root.stdout.strip()


def jj(*args, cwd=None, update_working_copy=False):
    working_copy = [] if update_working_copy else ["--ignore-working-copy"]
    result = run(["jj", *working_copy, "--no-pager", "--color=never", *args],
                 cwd=workspace_root(cwd), env=jj_env())
    if result.returncode:
        raise Failure(f"jj {' '.join(args[:3])}: {result.stderr.strip()}")
    return result.stdout


def revision_ids(revset, cwd=None):
    return jj("log", "--no-graph", "-r", revset, "-T", 'commit_id ++ "\\n"', cwd=cwd).splitlines()


def known_revision(sha, cwd=None):
    if not isinstance(sha, str) or not SHA.fullmatch(sha) or sha == "0" * 40:
        return False
    return revision_ids(f'present({sha})', cwd) == [sha]


def exact_revision(sha, cwd=None):
    if not known_revision(sha, cwd):
        raise Failure(f"missing exact revision: {sha}")
    return sha


def is_ancestor(ancestor, descendant, cwd=None):
    ancestor, descendant = (exact_revision(sha, cwd) for sha in (ancestor, descendant))
    return bool(revision_ids(f"{ancestor} & ::{descendant}", cwd))


def merge_base(base, head, cwd=None):
    base, head = (exact_revision(sha, cwd) for sha in (base, head))
    bases = revision_ids(f"heads(::{base} & ::{head})", cwd)
    if len(bases) != 1 or bases[0] == "0" * 40:
        raise Failure("no unique real merge base")
    return bases[0]


def commit_parents(sha, cwd=None):
    return jj("log", "--no-graph", "-r", exact_revision(sha, cwd), "-T",
              'parents.map(|p| p.commit_id()).join(" ")', cwd=cwd).split()


def commit_range(base, head, beside=(), cwd=None):
    base, head = (exact_revision(sha, cwd) for sha in (base, head))
    excluded = "".join(f" ~ ::{exact_revision(sha, cwd)}" for sha in beside)
    return f"({base}..{head}){excluded}"


def tree_modes(revision, *paths, cwd=None):
    revision = exact_revision(revision, cwd)
    fields = jj("file", "list", "-r", revision, "-T",
                r'path ++ "\0" ++ if(conflict, "conflict", file_type) ++ "\0" ++ executable ++ "\0"',
                *[f"root:{json.dumps(path, ensure_ascii=False)}" for path in paths], cwd=cwd).split("\0")
    modes = {}
    for name, kind, executable in zip(fields[::3], fields[1::3], fields[2::3]):
        modes[name] = file_mode(kind, executable)
        for path in paths:
            if name.startswith(path + "/"):
                modes[path] = "040000"
    return modes


def file_mode(kind, executable):
    if kind == "file":
        return "100755" if executable == "true" else "100644"
    return {"symlink": "120000", "git-submodule": "160000", "": "000000"}.get(kind, "unknown")


def tree_text(revision, path, cwd=None):
    mode = tree_modes(revision, path, cwd=cwd).get(path)
    if mode is None:
        return None
    if mode not in ("100644", "100755"):
        raise Failure(f"not a regular file at {revision}: {path}")
    return jj("file", "show", "-r", revision, f"root-file:{json.dumps(path, ensure_ascii=False)}", cwd=cwd)


def remote_branch(branch, remote="origin", cwd=None):
    if not isinstance(branch, str) or not TARGET.fullmatch(branch):
        raise Failure(f"invalid branch: {branch}")
    jj("--config=git.abandon-unreachable-commits=false",
       f'--config=remotes.{remote}.auto-track-bookmarks="glob:* ~ glob:*"',
       "git", "fetch", "--remote", f"exact:{remote}", "--branch", f"exact:{branch}", cwd=cwd)
    revisions = revision_ids(f"present({json.dumps(branch)}@{remote})", cwd)
    if len(revisions) != 1:
        raise Failure(f"missing exact remote branch: {branch}@{remote}")
    return exact_revision(revisions[0], cwd)


def fetch_url_branch(url, branch, cwd=None):
    remote = "afg-" + secrets.token_hex(12)
    jj("git", "remote", "add", remote, url, cwd=cwd)
    try:
        return remote_branch(branch, remote, cwd)
    finally:
        jj("git", "remote", "remove", remote, cwd=cwd)


def origin_url(cwd=None):
    urls = [url for row in jj("git", "remote", "list", cwd=cwd).splitlines()
            for name, _, url in [row.partition(" ")] if name == "origin" and url]
    if len(urls) != 1:
        raise Failure("origin is missing or ambiguous")
    return urls[0]


def gh_result(*args, cwd=None):
    if gh.read_only and not upstream.readable(args):
        raise Failure(f"gh {' '.join(args[:2])} could change a project this account does not maintain")
    cwd = workspace_root(cwd)
    backing = run(["jj", "git", "root", "--ignore-working-copy"], cwd=cwd, env=jj_env())
    if backing.returncode or not os.path.isabs(backing.stdout.strip()):
        raise Failure(f"cannot resolve JJ Git backing for gh: {backing.stderr.strip()}")
    env = jj_env()
    env["GIT_DIR"] = backing.stdout.strip()
    return run(["gh", *args], cwd=cwd, env=env)


def gh(*args, cwd=None):
    r = gh_result(*args, cwd=cwd)
    if r.returncode != 0:
        raise Failure(f"gh {' '.join(args[:4])}: {(r.stderr or r.stdout).strip()}")
    return r.stdout


gh.read_only = False


def gh_json(*args):
    out = gh(*args)
    try:
        return json.loads(out)
    except ValueError as e:
        raise Failure(f"gh {' '.join(args[:3])} returned invalid JSON: {e}")


def gh_list(repo, kind, number, what):
    """A complete listing, or a Failure when it cannot be read completely."""
    out = []
    for page in range(1, 11):
        rows = gh_json("api", f"repos/{repo}/{kind}/{number}/{what}?per_page=100&page={page}")
        if not isinstance(rows, list):
            break
        out += rows
        if len(rows) < 100:
            return out
    raise Failure(f"too many {what} on {kind} {number} to read completely")


# --- repository --------------------------------------------------------------

class Repo:
    def __init__(self):
        self.root = workspace_root()
        self.common = os.path.realpath(jj("git", "root", cwd=self.root).strip())
        roots = {os.path.realpath(w["worktree"]) for w in worktrees()}
        self.main = next((root for root in roots if self.common in
                          (os.path.join(root, ".git"), os.path.join(root, ".jj", "repo", "store", "git"))), None)
        if self.main is None:
            raise Failure("cannot identify the main colocated JJ workspace for shared state")
        self._gh = self._tip = self._login = self._up = self._onto = self._land_tip = None
        self.beginning = False

    @property
    def upstream(self):
        """In upstream mode, the fork and its parent. Every fact here is then about the parent."""
        if self._up is None:
            self._up = upstream.facts(sys.modules[__name__], self) if upstream.wanted(sys.modules[__name__], self) else False
        return self._up

    @property
    def info(self):
        if self._gh is None and self.upstream:
            if "problem" in self.upstream:
                raise Failure(f"{self.upstream['problem']}: {self.upstream['detail']}")
            self._gh = (self.upstream["parent"], self.upstream["parent_default"])
        if self._gh is None:
            # Policy and code come from origin, so GitHub facts must be about origin too.
            url = origin_url()
            m = re.search(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)(?::\d+)?[:/]([^/:]+/[^/]+?)(?:\.git)?/?$", url)
            if not m:
                raise Failure("origin is not a GitHub repository URL")
            d = gh_json("repo", "view", f"{m[1]}/{m[2]}", "--json", "nameWithOwner,defaultBranchRef")
            if d["nameWithOwner"].lower() != m[2].lower():
                raise Failure(f"origin is {m[2]} but GitHub answered for {d['nameWithOwner']}")
            self._gh = (d["nameWithOwner"], d["defaultBranchRef"]["name"])
        return self._gh

    @property
    def name(self):
        return self.info[0]

    @property
    def default(self):
        return self.info[1]

    @property
    def login(self):
        if self._login is None:
            self._login = gh_json("api", "user")["login"].lower()
        return self._login

    @property
    def onto(self):
        """The branch pull requests land on: the default branch, or the one target the default branch's policy approves."""
        if self._onto is None:
            # Set before reading policy, so whatever that read touches sees the default branch.
            self._onto = self.default
            if not self.upstream:
                load_policy(self)
        return self._onto

    def tip(self, fresh=False):
        """The tip of the landing branch. Everything about landing is judged on it; policy never is (policy_tip)."""
        if self.onto == self.default:
            return self.policy_tip(fresh)
        if fresh or self._land_tip is None:
            self._land_tip = self.origin_tip(self.onto)
        return self._land_tip

    def origin_tip(self, branch):
        tip = remote_branch(branch, cwd=self.root)
        path = quote("heads/" + branch, safe="/")
        advertised = gh_json("api", f"repos/{self.name}/git/ref/{path}")
        obj = advertised.get("object") or {}
        if advertised.get("ref") != f"refs/heads/{branch}" or obj.get("type") != "commit" or obj.get("sha") != tip:
            raise Failure(f"origin branch moved or did not fetch exactly: {branch}")
        return tip

    def policy_tip(self, fresh=False):
        """The tip of the default branch, where policy, the contract and maps are read."""
        if fresh or self._tip is None:
            kept = upstream.kept_tip(sys.modules[__name__], self) if self.upstream else None
            if kept:
                self._tip = exact_revision(kept, self.root)
            elif self.upstream:
                self._tip = upstream.fetch_parent(sys.modules[__name__], self)
            else:
                self._tip = self.origin_tip(self.default)
        return self._tip

    def fetch_pr(self, number, expected):
        def source():
            data = gh_json("api", f"repos/{self.name}/pulls/{number}")
            try:
                head = data["head"]
                if data["base"]["repo"]["full_name"].lower() != self.name.lower() or head["sha"] != expected:
                    raise Failure(f"PR {number} no longer advertises the expected head: {expected}")
                repo = head["repo"]
                url = urlsplit(repo["clone_url"])
                base_url = urlsplit(data["base"]["repo"]["clone_url"])
                if (url.scheme != "https" or url.netloc != base_url.netloc or url.username or url.password
                        or url.path.lower() != f"/{repo['full_name'].lower()}.git"
                        or url.query or url.fragment):
                    raise Failure(f"PR {number} has an unexpected source URL")
                return url.geturl(), head["ref"]
            except (KeyError, TypeError, AttributeError, ValueError) as error:
                raise Failure(f"cannot verify PR {number} source") from error

        url, branch = source()
        got = fetch_url_branch(url, branch, self.root)
        if got != expected or source() != (url, branch):
            raise Failure(f"fetched source of PR {number} is not the exact advertised head: {expected}")
        exact_revision(got, self.root)


# --- policy ------------------------------------------------------------------

def strip_comment(line):
    out, quote = [], ""
    for i, ch in enumerate(line):
        prev = line[i - 1] if i else " "
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"" and prev in " \t[{,:":
            quote = ch
        elif ch == "#" and prev in " \t":
            break
        out.append(ch)
    return "".join(out).rstrip()


def split_flow(text):
    parts, buf, quote = [], "", ""
    for i, ch in enumerate(text):
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"" and (not buf.strip() or buf.rstrip().endswith(":")):
            quote = ch
        elif ch == ",":
            parts.append(buf)
            buf = ""
            continue
        buf += ch
    if buf.strip():
        parts.append(buf)
    return [p.strip() for p in parts]


def scalar(raw):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    return raw


def flow_map(text, where):
    if not (text.startswith("{") and text.endswith("}")):
        raise ValueError(f"{where}: expected {{ key: value, ... }}")
    out = {}
    for part in split_flow(text[1:-1]):
        key, sep, val = part.partition(":")
        if not sep:
            raise ValueError(f"{where}: expected key: value in {part!r}")
        out[key.strip()] = scalar(val)
    return out


def parse_policy(text, label):
    """The autonomous_* keys of one config file. Raises ValueError on anything malformed."""
    values, key = {}, None
    for n, raw in enumerate(text.lstrip("﻿").splitlines(), 1):
        line, where = strip_comment(raw), f"{label}:{n}"
        if not line.strip():
            continue
        body = line.strip()
        if body[0] == "-" and key is not None:
            item = body[1:].strip()
            if KEYS[key] == "maps":
                values[key].append(flow_map(item, where) if item.startswith("{") else dict([pair(item, where)]))
            elif KEYS[key] == "list" and item:
                values[key].append(scalar(item))
            else:
                raise ValueError(f"{where}: {key} does not take a list item here")
            continue
        if line[0] in " \t":
            if key is None:
                continue
            if KEYS[key] == "maps" and values[key]:
                k, v = pair(body, where)
                values[key][-1][k] = v
                continue
            raise ValueError(f"{where}: unexpected line under {key}")
        name, sep, rest = line.partition(":")
        name, rest, key = name.strip(), rest.strip(), None
        if not name.startswith("autonomous_"):
            continue
        if not sep or name not in KEYS:
            raise ValueError(f"{where}: unknown key {name}")
        if name in values:
            raise ValueError(f"{where}: {name} is set twice")
        kind = KEYS[name]
        if kind in ("list", "maps"):
            if rest == "":
                values[name], key = [], name
            elif rest.startswith("[") and rest.endswith("]") and (kind == "list" or rest == "[]"):
                values[name] = [scalar(p) for p in split_flow(rest[1:-1])]
            else:
                raise ValueError(f"{where}: {name} must be a list")
        elif rest == "":
            continue
        elif kind == "int":
            if not re.fullmatch(r"\d{1,3}", rest):
                raise ValueError(f"{where}: {name} must be a whole number")
            values[name] = int(rest)
        elif kind == "bool":
            if rest not in ("true", "false"):
                raise ValueError(f"{where}: {name} must be true or false")
            values[name] = rest == "true"
        else:
            values[name] = scalar(rest)
    if values.get("autonomous_profile", PROFILES[0]) not in PROFILES:
        raise ValueError(f"{label}: autonomous_profile must be one of {', '.join(PROFILES)}")
    for k, allowed in CHOICES.items():
        if values.get(k, allowed[0]) not in allowed:
            raise ValueError(f"{label}: {k} must be one of {', '.join(allowed)}")
    if values.get("autonomous_ci") == "ignored" and values.get("autonomous_landing") != "direct":
        raise ValueError(f"{label}: autonomous_ci: ignored needs autonomous_landing: direct")
    if "autonomous_target_branch" in values:
        if not TARGET.fullmatch(values["autonomous_target_branch"]) or values["autonomous_target_branch"] == "HEAD":
            raise ValueError(f"{label}: autonomous_target_branch names one branch exactly, without patterns")
        if values.get("autonomous_landing", "pull-request") != "pull-request":
            raise ValueError(f"{label}: autonomous_target_branch needs autonomous_landing: pull-request")
    if values.get("autonomous_landing") == "direct" and values.get("autonomous_merge_method") == "rebase":
        raise ValueError(f"{label}: direct landing is one commit (squash), or the merge of one (merge)")
    for c in values.get("autonomous_checks", []):
        if set(c) - ({"run", "paths", "for"} if values.get("autonomous_landing") == "upstream" else {"run", "paths"}) or not c.get("run"):
            raise ValueError(f"{label}: a check needs run, and may have paths")
        globs(c.get("paths", ""), label)
    for g in values.get("autonomous_judges", []):
        globs(g, label)
    here = values.get("autonomous_landing") == "upstream"
    if not here and any(k.startswith("autonomous_upstream") for k in values):
        raise ValueError(f"{label}: autonomous_upstream_open needs autonomous_landing: upstream")
    for m in values.get("autonomous_motions", []):
        if m not in (upstream.MOTIONS if here else MOTIONS):
            raise ValueError(f"{label}: unknown motion {m}")
    for k in ("autonomous_trusted_authors", "autonomous_babysit_authors"):
        if k in values:
            values[k] = [spell(v) for v in values[k]]
    for o in values.get("autonomous_overrides", []):
        if "author" in o:
            o["author"] = spell(o["author"])
        if set(o) - {"motion", "author", "max"} or o.get("max") not in LEVELS or len(o) < 2:
            raise ValueError(f"{label}: an override needs max (one of {', '.join(LEVELS)}) and motion or author")
        if "motion" in o and o["motion"] not in MOTIONS:
            raise ValueError(f"{label}: unknown motion {o['motion']}")
    return values


def globs(text, label):
    if re.search(r"[\[\]{},!\\]", text):
        raise ValueError(f"{label}: paths take * ** and ? only, separated by spaces: {text!r}")


def spell(login):
    """The one spelling every author comparison uses."""
    return re.sub(r"^app/(.*)$", r"\1[bot]", login.strip().lstrip("@").lower())


def pair(text, where):
    k, sep, v = text.partition(":")
    if not sep:
        raise ValueError(f"{where}: expected key: value")
    return k.strip(), scalar(v)


def load_policy(repo):
    if repo.upstream:
        return load_upstream(repo)
    global ONTO
    ONTO, repo._onto = None, repo.default
    tip = repo.policy_tip()
    path = ".rocketclaw/config.yaml"
    team_text = tree_text(tip, path) or ""
    local_text = ""
    if repo.main:
        local = os.path.join(repo.main, ".rocketclaw", "config.local.yaml")
        if os.path.isfile(local):
            with open(local, encoding="utf-8") as f:
                local_text = f.read()
    try:
        team = parse_policy(team_text, "config.yaml")
        mine = parse_policy(local_text, "config.local.yaml")
        odd = upstream.unread(sys.modules[__name__], local_text)
        if odd:
            raise ValueError(f"config.local.yaml: a setting that cannot be read: {odd.strip()}")
    except ValueError as e:
        return {"active": False, "reason": "policy-malformed", "detail": str(e)}
    if "upstream" in (team.get("autonomous_landing"), mine.get("autonomous_landing")):
        return {"active": False, "reason": "policy-malformed", "detail": "autonomous_landing: upstream belongs in config.local.yaml, in plain form"}
    if "autonomous_profile" in team:
        p = {**DEFAULTS, **team}
        source = "default branch, tightened by config.local.yaml" if mine else "default branch"
        if "autonomous_profile" in mine:
            p["autonomous_profile"] = min(p["autonomous_profile"], mine["autonomous_profile"], key=PROFILES.index)
        for k in ("autonomous_motions", "autonomous_trusted_authors", "autonomous_babysit_authors"):
            if k in mine:
                p[k] = [v for v in p[k] if v in mine[k]]
        for k in ("autonomous_jobs_per_hour", "autonomous_open_pr_cap"):
            if k in mine:
                p[k] = mine[k] if p[k] is None else min(p[k], mine[k])
        for k in FIXED:
            if k in mine and mine[k] != p[k]:
                return {"active": False, "reason": "policy-malformed",
                        "detail": f"config.local.yaml cannot replace the repository's {k}"}
        for k in ("autonomous_overrides", "autonomous_rules", "autonomous_landing_steps", "autonomous_judges"):
            p[k] = p[k] + mine.get(k, [])
    elif team:
        return {"active": False, "reason": "policy-malformed",
                "detail": "config.yaml sets autonomous_* keys without autonomous_profile"}
    elif "autonomous_target_branch" in mine:
        return {"active": False, "reason": "policy-malformed",
                "detail": "autonomous_target_branch is approved only by config.yaml on the default branch"}
    elif "autonomous_profile" in mine:
        p, source = {**DEFAULTS, **mine}, "config.local.yaml"
    else:
        return {"active": False, "reason": "no-profile"}
    if p["autonomous_profile"] == "hands-off" and "autonomous_ci" not in {**team, **mine}:
        # Hosted CI that does not run says nothing. Its own failures still count.
        p["autonomous_ci"] = "if-running"
    def at_tip(name):
        if modes.get(name, "100644") not in ("100644", "100755"):
            raise contract.Unsound(f"{name} is a link or a folder")
        return tree_text(tip, name) if name in modes else None
    try:
        # One listing for both names: {path: mode} of those the tip holds at its root.
        modes = tree_modes(tip, contract.OLD, contract.PATH)
        p["contract"] = contract.contract_of(at_tip)
    except (contract.Unsound, UnicodeError) as e:
        # A contract that says something this cannot read permits nothing.
        return {"active": False, "reason": "contract-malformed", "detail": str(e)}
    if p["autonomous_target_branch"] == repo.default:
        return {"active": False, "reason": "policy-malformed",
                "detail": "autonomous_target_branch names the default branch; leave it unset to land there"}
    repo.policy = p
    ONTO = p["autonomous_target_branch"]
    repo._onto = ONTO or repo.default
    return {"active": True, "source": source, **p}


def load_upstream(repo):
    """The owner's local file is the whole policy. What the project commits is never policy here."""
    if "problem" in repo.upstream:
        return {"active": False, "reason": repo.upstream["problem"], "detail": repo.upstream["detail"]}
    try:
        text = upstream.local_text(repo)
        odd = upstream.unread(sys.modules[__name__], text)
        if odd:
            raise ValueError(f"config.local.yaml: a setting that cannot be read: {odd.strip()}")
        p = upstream.settings(sys.modules[__name__], parse_policy(text, "config.local.yaml"))
    except ValueError as e:
        return {"active": False, "reason": "policy-malformed", "detail": str(e)}
    if "autonomous_profile" not in p:
        return {"active": False, "reason": "no-profile"}
    repo.policy = p
    return {"active": True, "source": "config.local.yaml", **p}


def rule_id(rule):
    return hashlib.sha256(rule.encode("utf-8")).hexdigest()[:12]


def judged(policy, kinds=None):
    """Everything in the owner's words that must be confirmed at the exact head before it lands. Without kinds, all of it."""
    terms = policy.get("contract") or {"work": {}}
    return policy["autonomous_rules"] + policy["autonomous_landing_steps"] \
        + [r for k, w in terms["work"].items() if kinds is None or k in kinds
           # Whoever starts work names its kind, so what it is gets confirmed too.
           for r in w["rules"] + ([w["is"]] if kinds is None or len(kinds) == 1 else [])]


def contract_runs(policy, kinds):
    return [c for k in kinds for c in policy["contract"]["work"][k]["runs"]] if policy.get("contract") else []


def ran_for(policy, kinds):
    """What a test receipt must say it ran, where some kind has commands of its own."""
    return {"kinds": sorted(kinds)} if policy.get("contract") and any(w["runs"] for w in policy["contract"]["work"].values()) else {}


def checks_id(policy):
    named = {k: w["runs"] for k, w in policy["contract"]["work"].items() if w["runs"]} if policy.get("contract") else {}
    return hashlib.sha256(json.dumps([policy["autonomous_checks"], named] if named else policy["autonomous_checks"], sort_keys=True).encode()).hexdigest()[:12]


def kinds_of(policy, job, motion):
    return contract.kinds_for(policy["contract"], (job or {}).get("kind"), motion) if policy.get("contract") else []


def contract_says(policy, job, motion, author, team):
    """(why the contract keeps this from landing by itself, what it promised). It never allows what something else refuses."""
    if not policy.get("contract"):
        return [], None
    kinds = kinds_of(policy, job, motion)
    if job and job.get("kind") and kinds and policy["contract"]["work"][kinds[0]]["motion"] != motion:
        return ["not-listed"], None
    return contract.verdict(policy["contract"], kinds, author, team)


def gap_denial(a, repo, policy):
    """(reasons, facts) against the gap this job names or leaves out, or None: a kind that fits a map takes one of its open gaps (references/map.md)."""
    path = policy["contract"]["work"][a.kind].get("fits") if policy.get("contract") else None
    if not path:
        return (["gap-without-map"], {}) if a.gap else None
    try:
        text = tree_text(repo.policy_tip(), path)
        if text is None:
            raise contract.Unsound("it is not a file on the default branch")
        open_now = [g["id"] for g in contract.open_gaps(contract.read_map(text))]
    except (contract.Unsound, Failure, UnicodeError) as e:
        return ["map-unreadable"], {"map": path, "detail": str(e)}
    if a.gap in open_now:
        return None
    return ["gap-not-open" if a.gap else "gap-missing"], {"map": path, "open": open_now}


def applying_checks(policy, names):
    out = []
    for c in policy["autonomous_checks"]:
        wanted = c.get("paths", "").split()
        if not wanted or any(glob_match(n, g) for n in names for g in wanted):
            out.append(c["run"])
    return out


def level_for(policy, motion, author, landed):
    if not policy["active"] or motion not in policy["autonomous_motions"]:
        return "report"
    if policy["autonomous_landing"] == "upstream":
        return "report"
    start, ceiling = TABLE[motion][PROFILES.index(policy["autonomous_profile"])]
    level = ceiling if landed >= EARN_AFTER else start
    for o in policy["autonomous_overrides"]:
        if o.get("motion", motion) == motion and o.get("author", author) == author:
            level = min(level, o["max"], key=LEVELS.index)
    return level


# --- store -------------------------------------------------------------------

def user_home():
    configured = os.environ.get("ROCKETCLAW_HOME") or os.environ.get("COMPOUND_ENGINEERING_HOME")
    if configured:
        return os.path.join(configured, "afg")
    modern = os.path.expanduser("~/.rocketclaw/afg")
    legacy = os.path.expanduser(f"~/.{upstream.LEGACY_BRAND}/afg")
    return legacy if os.path.lexists(legacy) and not os.path.lexists(modern) else modern


def store_path(base, *, bare=False, create=False):
    context = () if bare else (".context",)
    modern = (*context, "afg")
    legacy = (*context, upstream.LEGACY_BRAND, "afg")
    modern_path, legacy_path = (os.path.join(base, *parts) for parts in (modern, legacy))
    if os.path.lexists(modern_path) and os.path.lexists(legacy_path):
        raise Failure(f"multiple AFG stores; reconcile {modern_path} and {legacy_path} before continuing")
    parts = legacy if os.path.lexists(legacy_path) else modern
    path = base
    for part in parts:
        path = os.path.join(path, part)
        if os.path.islink(path):
            raise Failure(f"store path is a symlink: {path}")
        if not os.path.isdir(path):
            if not create:
                return os.path.join(base, *parts)
            os.makedirs(path, mode=0o700, exist_ok=True)
    return path


def store_dir(repo, create=True):
    path = store_path(repo.main or repo.common, bare=not repo.main, create=create)
    if not create and not os.path.isdir(path):
        return path
    st = os.lstat(path)
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise Failure(f"store is not owned by the current user: {path}")
    if st.st_mode & 0o077:
        os.chmod(path, 0o700)
    return path


@contextmanager
def locked(repo):
    if fcntl is None:
        raise Failure("no file locking on this platform; autonomous mode cannot write state safely")
    fd = os.open(os.path.join(store_dir(repo), "lock"),
                 os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def read_state(repo):
    path = os.path.join(store_dir(repo, create=False), "state.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {"corrupt": True}
    except FileNotFoundError:
        return {}
    except ValueError:
        return {"corrupt": True}


def write_state(repo, state):
    d = store_dir(repo)
    fd, tmp = tempfile.mkstemp(dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(state, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, os.path.join(d, "state.json"))
    except BaseException:
        os.unlink(tmp)
        raise


def append(repo, event, **fields):
    if event in ("receipt", "adopt", "land-intent", "land", "rejected"):
        # Evidence, work and landings say which branch they were for; none means the default branch.
        onto = fields.pop("onto") if "onto" in fields else repo.onto
        if onto and onto != repo.default:
            fields["onto"] = onto
    path = os.path.join(store_dir(repo), "ledger.jsonl")
    line = (json.dumps({"event": event, "at": iso(now()), **fields}, sort_keys=True) + "\n").encode()
    fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Failure("ledger is not a regular file")
        size = os.fstat(fd).st_size
        if size:
            os.lseek(fd, size - 1, os.SEEK_SET)
            if os.read(fd, 1) != b"\n":
                line = b"\n" + line
        # Callers hold the repository lock. A short write followed by ENOSPC
        # must not leave half an event for the next ledger reader.
        written = 0
        try:
            while written < len(line):
                count = os.write(fd, line[written:])
                if count == 0:
                    raise OSError("ledger write made no progress")
                written += count
        except OSError:
            if written:
                os.ftruncate(fd, size)
            raise
    finally:
        os.close(fd)


def ledger(repo):
    path = os.path.join(store_dir(repo, create=False), "ledger.jsonl")
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                    parse_iso(row["at"])
                    row["event"]
                except (ValueError, KeyError, TypeError) as e:
                    raise Failure(f"ledger.jsonl has an unreadable row; a person must repair it: {e}")
                rows.append(row)
    except FileNotFoundError:
        pass
    return rows


@contextmanager
def machine_turn(repo, token, seconds, alone=False):
    """One check at a time on this machine, and up to two more while processors are idle. Waiting is not failing.

    alone: nothing else runs in any lane meanwhile, because idle processors are what a measurement leaves.
    """
    if fcntl is None or not hasattr(os, "getuid"):
        raise Failure("file locking is unavailable")
    line_dir = os.environ.get("AFG_TURN_DIR")
    if not line_dir:
        line_dir = user_home()
        os.makedirs(line_dir, mode=0o700, exist_ok=True)
    path = os.path.join(line_dir, f"afg-line-{os.getuid()}.lock")
    more, fd, ticket = [], os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0), 0o600), None
    try:
        if os.fstat(fd).st_uid != os.getuid():
            raise Failure("the machine lock belongs to someone else")
        end, beat = now() + timedelta(seconds=seconds), now()
        more = [os.open(f"{path}.{n}", os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0), 0o600)
                for n in range(2, LANES + 1)]
        ticket = take_ticket(path + ".d")
        while True:
            try:
                if not first_in_line(ticket):
                    raise OSError("not yet")
                try:
                    for lane in [fd, *more] if alone else [fd]:
                        fcntl.flock(lane, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    if alone:
                        for lane in [fd, *more]:
                            fcntl.flock(lane, fcntl.LOCK_UN)
                    if alone or not machine_spare():
                        raise
                    for extra in more:
                        try:
                            fcntl.flock(extra, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            break
                        except OSError:
                            continue
                    else:
                        raise
                break
            except OSError:
                if now() > end:
                    raise Failure("other checks held this machine too long; try again later")
                time.sleep(2)
                if token and (now() - beat).total_seconds() > 300:
                    with locked(repo):
                        require_lease(repo, token)
                    beat = now()
        # The place in line is for waiting. The next one waits while this runs.
        os.unlink(ticket)
        ticket = None
        yield
    finally:
        os.close(fd)
        for extra in more:
            os.close(extra)
        if ticket:
            try:
                os.unlink(ticket)
            except OSError:
                pass


def take_ticket(line):
    """First come, first served. A lock alone goes to whoever asks at the right moment."""
    os.makedirs(line, mode=0o700, exist_ok=True)
    st = os.lstat(line)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise Failure("the machine queue belongs to someone else")
    ticket = os.path.join(line, f"{time.time_ns():020d}-{os.getpid()}")
    os.close(os.open(ticket, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    return ticket


def first_in_line(ticket):
    for name in sorted(os.listdir(os.path.dirname(ticket))):
        m = re.fullmatch(r"\d{20}-(\d+)", name)
        if not m:
            continue
        if name == os.path.basename(ticket):
            return True
        try:
            os.kill(int(m.group(1)), 0)
            return False
        except ProcessLookupError:
            # Whoever held this one is gone.
            try:
                os.unlink(os.path.join(os.path.dirname(ticket), name))
            except OSError:
                pass
    return True


def load_now():
    try:
        return round(os.getloadavg()[0], 1)
    except (OSError, AttributeError):
        return None


def machine_calm():
    """Quiet enough that a timing test failing now says something about the code."""
    limit = os.environ.get("AFG_LOAD_LIMIT")
    try:
        return os.getloadavg()[0] < (float(limit) if limit else 0.5 * (os.cpu_count() or 1))
    except (OSError, AttributeError, ValueError):
        return True


def machine_spare():
    """Processors are idle now. The load average says what was wanted minutes ago."""
    limit = os.environ.get("AFG_SPARE_LIMIT")
    if machine_busy():
        return False
    try:
        if limit:
            return os.getloadavg()[0] < float(limit)
        p = subprocess.run(["ps", "-Ao", "pcpu="], capture_output=True, text=True, timeout=5)
        used = sum(float(x.replace(",", ".")) for x in p.stdout.split())
        return p.returncode == 0 and used < 55 * (os.cpu_count() or 1)
    except (OSError, AttributeError, ValueError, subprocess.SubprocessError):
        return False


def machine_busy():
    """Far more is waiting for a processor than this machine can run, or the system says memory is critical."""
    limit = os.environ.get("AFG_LOAD_LIMIT")
    if sys.platform == "darwin" and not limit:
        try:
            p = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True, timeout=5)
            if p.stdout.strip() == "4":
                return True
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        return os.getloadavg()[0] > (float(limit) if limit else BUSY_PER_CPU * (os.cpu_count() or 1))
    except (OSError, AttributeError, ValueError):
        return False


def require_lease(repo, token):
    """Inside locked(): the caller still holds the run, and its lease is renewed."""
    state = read_state(repo)
    if not token:
        raise Failure("token-missing: pass --token with the token `begin` returned")
    if state.get("token") != token:
        raise Failure("lease-lost: another run holds or took over the lease")
    if parse_iso(state["at"]) + LEASE_TTL < now():
        raise Failure("lease-lost: the lease expired")
    state["at"] = iso(now())
    write_state(repo, state)


def allowance_path(repo):
    return os.path.join(store_dir(repo, create=False), "allowance.json")


def allowance(repo):
    """What an outside allocator permits here, or None when nothing allocates.

    A present file that cannot be trusted permits nothing: it says that something
    allocates, and not what.
    """
    nothing = {"jobs": 0, "state": "unreadable"}
    try:
        # Never waits on a pipe: the caller may hold the store lock.
        fd = os.open(allowance_path(repo), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return None
    except OSError:
        return nothing
    try:
        regular = stat.S_ISREG(os.fstat(fd).st_mode)
        text = os.read(fd, 4096) if regular else b""
    except OSError:
        return nothing
    finally:
        os.close(fd)
    try:
        data = json.loads(text)
        jobs, expires = data["jobs"], parse_iso(data["expires_at"])
        sound = type(data["version"]) is int and data["version"] == 1 and type(jobs) is int and jobs >= 0 and expires.tzinfo is not None
        work, tokens, since = data.get("work"), data.get("tokens"), data.get("granted_at")
        sound = sound and (work is None or isinstance(work, list) and all(isinstance(k, str) for k in work))
        sound = sound and (tokens is None or type(tokens) is int and tokens >= 0 and parse_iso(since).tzinfo is not None)
        spent = sound and expires <= now()
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
        return nothing
    if not sound:
        return nothing
    return {"jobs": 0 if spent else jobs, "state": "expired" if spent else "current", "expires_at": iso(expires),
            **({"work": work} if work is not None else {}), **({"tokens": tokens, "granted_at": since} if tokens is not None else {})}


def active_work(rows):
    """Jobs not adopted or ended, and workers not ended. A worker can outlive the run that
    started it, so earlier runs' count too, until they are too old to still be going."""
    done = {r["job"] for r in rows if r["event"] in ("adopt", "job-end")} | {r["worker"] for r in rows if r["event"] == "worker-end"}
    recent = now() - 2 * LEASE_TTL
    return [r for r in rows if (r["event"] == "job" and r["job"] not in done or r["event"] == "worker" and r["worker"] not in done)
            and parse_iso(r["at"]) > recent]


def allowance_reasons(repo, rows):
    given = allowance(repo)
    if given is None:
        begun = next((r for r in reversed(rows) if r["event"] == "run"), {})
        return ["allowance-missing"] if begun.get("under_allowance", begun.get("allowed")) else []
    if given["state"] != "current":
        return [f"allowance-{given['state']}"]
    if "tokens" in given:
        used = usage.spent([repo.main or repo.common, *note_worktrees(repo)], given["granted_at"])
        if used is not None and used >= given["tokens"]:
            return ["allowance-tokens-spent"]
    return ["allowance-spent"] if len(active_work(rows)) >= given["jobs"] else []


def note_worktrees(repo):
    """Where this repository's work has run, kept after `clean` removes it, so what it spent there still counts."""
    path = os.path.join(store_dir(repo), "worktrees.txt")
    known = set()
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            known = set(f.read().splitlines())
    new = [t["worktree"] for t in worktrees() if t["worktree"] not in known]
    if new:
        with open(path, "a", encoding="utf-8") as f:
            f.write("".join(f"{n}\n" for n in new))
    return known | set(new)


def going_now(rows):
    return [{k: r[k] for k in ("job", "worker", "what", "at") if k in r} for r in active_work(rows)]


def allowance_facts(repo, rows):
    return {"allowance": {**(allowance(repo) or {}), "file": allowance_path(repo)}, "going": going_now(rows)}


def deny_allowance(repo, rows, reasons):
    return deny(*reasons, **allowance_facts(repo, rows))


def place_reasons(repo, rows, motion=None):
    """(why no place is free for a job now, places left), asked the same way by `job` and by whatever waits for one."""
    going, repair = active_work(rows), motion == "main-red"
    busy = ["machine-busy"] if not repair and machine_busy() else []
    reasons, given = allowance_reasons(repo, rows), allowance(repo)
    # Without an allocator nothing else shares this machine out.
    places = given["jobs"] if given else JOBS_WITH_ROOM if machine_spare() else JOBS_AT_ONCE
    # A repair everything else waits for takes one place beyond the limit.
    spare = repair and not any(r.get("motion") == "main-red" for r in going)
    if not reasons and given is None and len(going) >= places + spare:
        reasons = ["jobs-at-once"]
    return busy + reasons, places - len(going)


def jobs_left(policy, rows):
    """None when the owner set no hourly limit."""
    if policy["autonomous_jobs_per_hour"] is None:
        return None
    cutoff = now() - timedelta(hours=1)
    used = sum(1 for r in rows if r["event"] == "job" and parse_iso(r["at"]) > cutoff)
    return max(0, policy["autonomous_jobs_per_hour"] - used)


def joined_work(rows, merges, subjects, cwd=None):
    """Adopted source commits included in the same job's confirmed direct merge."""
    adoptions = {r["sha"]: r for r in rows if r["event"] == "adopt" and r.get("sha")}
    relevant_jobs = {adoptions[sha]["job"] for sha in subjects & adoptions.keys()}
    jobs = {}
    for sha in (subjects | merges) & adoptions.keys():
        adoption = adoptions[sha]
        jobs.setdefault(adoption["job"], set()).add(sha)
    included, unreadable = set(), set()
    for sha in merges & adoptions.keys():
        adoption = adoptions[sha]
        same_job = jobs[adoption["job"]]
        if adoption["job"] not in relevant_jobs or len(same_job) < 2:
            continue
        joined = adoption.get("joined")
        if joined is None:
            # Early ledgers predate joined.
            if not known_revision(sha, cwd):
                unreadable.add(sha)
                continue
            joined = commit_parents(sha, cwd)[1:]
        elif not isinstance(joined, dict):
            raise Failure("ledger contains unreadable joined commits")
        included.update(same_job.intersection(joined))
    # A shallow clone can prove inclusion from the merge even when its source object is absent.
    if unreadable - included:
        raise Failure("cannot verify historical direct landings: missing commit " + min(unreadable - included))
    return included & subjects


def counted_landings(rows, selected, cwd=None):
    lands = [r for r in selected if r["event"] == "land"]
    merges = {r["sha"] for r in rows if r["event"] == "land" and r.get("sha") and r.get("by") == "script"}
    # Older ledgers also credited the adopted source, under either attribution.
    included = joined_work(rows, merges, {r["sha"] for r in lands if r.get("sha")}, cwd)
    return [r for r in lands if r.get("sha") not in included]


def landed_count(repo, rows, motion):
    """Clean landings in this motion onto the current landing branch since its last revert or rejected PR.

    Trust earned on one branch never counts on another. A rejection on any branch still resets it, and a revert counts
    whether it sits on the landing branch or the default branch, where policy is read.
    """
    lands = [r for r in rows if r["event"] == "land" and r.get("motion") == motion and r.get("onto") == ONTO]
    resets = [parse_iso(r["at"]) for r in rows if r["event"] == "rejected" and r.get("motion") == motion]
    last = max(resets, default=None)
    ours = {r.get("merge_sha") for r in lands}
    numbers = {r["pr"] for r in lands if r.get("pr")}
    merges = {r["sha"] for r in lands if r.get("sha") and r.get("by") == "script"}
    history = " | ".join(f"::{exact_revision(tip)}" for tip in dict.fromkeys((repo.tip(), repo.policy_tip())))
    log = jj("log", "--no-graph", "-r", history, "-T",
             r'committer.timestamp().format("%Y-%m-%dT%H:%M:%S%:z") ++ "\0" ++ description ++ "\0"').split("\0")
    possible = []
    for when, body in zip(log[::2], log[1::2]):
        if not re.search(r"reverts? (commit |[A-Za-z0-9_./-]*#)", body, re.I):
            continue
        at = parse_iso(when)
        if last and at <= last:
            continue
        commits = set(re.findall(r"This reverts commit ([0-9a-f]{40})", body))
        if ours & commits or numbers & {int(n) for n in re.findall(r"[Rr]everts? (?:[\w.-]+/[\w.-]+)?#(\d+)", body)}:
            last = at
        elif commits:
            possible.append((at, commits))
    # Only a later revert of a joined source can move the known reset forward.
    for at, commits in sorted(possible, key=lambda r: r[0], reverse=True):
        if last and at <= last:
            break
        if joined_work(rows, merges, commits):
            last = at
            break
    return len(counted_landings(rows, (r for r in lands if last is None or parse_iso(r["at"]) > last)))


# --- GitHub facts ------------------------------------------------------------

NOT_STARTED = "The job was not started because "


def never_started(repo, flow):
    """Names of this run's jobs, when GitHub itself refused to start every one that failed. Nothing in a repository can fake it."""
    if not flow.get("id"):
        return None
    jobs = gh_json("api", f"repos/{repo.name}/actions/runs/{flow['id']}/jobs?per_page=100")
    if jobs["total_count"] > len(jobs["jobs"]):
        return None
    bad = [j for j in jobs["jobs"] if j.get("conclusion") not in OK_CONCLUSIONS]
    for j in bad:
        if j.get("conclusion") != "failure" or j.get("runner_id") or j.get("steps"):
            return None
        notes = gh_json("api", f"repos/{repo.name}/check-runs/{j['id']}/annotations")
        if not any((n.get("message") or "").startswith(NOT_STARTED) for n in notes):
            return None
    return {j["id"] for j in bad} if bad else None


def checks_at(repo, sha, onto=None):
    """(state, failing names, names that succeeded). state is green, red, unknown, or not-run when GitHub started nothing.

    With onto, a pull-request run that GitHub ties only to pull requests into another branch says nothing about this one.
    """
    policy = getattr(repo, "policy", None) or {}
    ignored = set(policy.get("autonomous_ignored_checks", []))
    runs = gh_json("api", f"repos/{repo.name}/commits/{sha}/check-runs?per_page=100")
    stats = gh_json("api", f"repos/{repo.name}/commits/{sha}/status?per_page=100")
    flows = gh_json("api", f"repos/{repo.name}/actions/runs?head_sha={sha}&per_page=100")
    rows, contexts, flow_rows = runs["check_runs"], stats["statuses"], flows["workflow_runs"]
    if runs["total_count"] > len(rows) or len(contexts) >= 100 or flows["total_count"] > len(flow_rows):
        return "unknown", [], []
    # Comments, schedules, manual runs and Dependabot's own updater attach to the same commit without testing it.
    # Code scanning is dynamic too and does test it, so the event alone does not say; GitHub sets the path.
    apart = [f for f in flow_rows if f.get("event") in NOT_CI
             or f.get("event") == "dynamic" and f.get("path") == "dynamic/dependabot/dependabot-updates"
             or onto and str(f.get("event", "")).startswith("pull_request") and f.get("pull_requests")
             and all(((x.get("base") or {}).get("ref")) != onto for x in f["pull_requests"])]
    ci = [f for f in flow_rows if f not in apart]
    other = {f.get("check_suite_id") for f in apart}
    rows = [c for c in rows if (c.get("check_suite") or {}).get("id") not in other - {None}]
    rows = [c for c in rows if c.get("name") not in ignored]
    contexts = [c for c in contexts if c.get("context") not in ignored]
    idle = False
    if policy.get("autonomous_ci") == "if-running":
        for f in [f for f in ci if f.get("status") == "completed" and f.get("conclusion") == "failure"]:
            dead = never_started(repo, f)
            if dead:
                idle = True
                ci = [x for x in ci if x is not f]
                rows = [c for c in rows if c.get("id") not in dead]
    # A workflow between jobs shows only finished checks, so the run itself must be finished.
    pending = any(f.get("status") != "completed" for f in ci)
    failed = set()
    passed = {f["name"] for f in ci if f.get("name") and f.get("conclusion") == "success"}
    for c in rows:
        if c.get("status") != "completed":
            pending = True
        elif c.get("conclusion") not in OK_CONCLUSIONS:
            failed.add(c["name"])
        elif c["conclusion"] == "success":
            passed.add(c["name"])
    for c in contexts:
        if c.get("state") == "success":
            passed.add(c["context"])
        elif c.get("state") == "pending":
            pending = True
        else:
            failed.add(c["context"])
    passed -= failed
    failed |= {f.get("name") or "workflow run" for f in ci
               if f.get("status") == "completed" and f.get("conclusion") not in OK_CONCLUSIONS}
    if failed:
        return "red", sorted(failed), sorted(passed)
    if idle and not pending:
        return "not-run", [], sorted(passed)
    if pending or not passed:
        return "unknown", [], sorted(passed)
    return "green", [], sorted(passed)


def rules_on_default(repo):
    """Active rule types on the landing branch, or None when they cannot be read."""
    r = gh_result("api", f"repos/{repo.name}/rules/branches/{repo.onto}?per_page=100")
    if r.returncode != 0:
        text = r.stdout + r.stderr
        # GitHub answers this for a plan where no rules can exist.
        return [] if "403" in text and "Upgrade to GitHub" in text else None
    try:
        types = [x.get("type") for x in json.loads(r.stdout)]
        return types if len(types) < 100 else None
    except (ValueError, AttributeError):
        return None


def has_merge_queue(repo):
    """Classic branch protection can hold a queue that the rules listing never shows."""
    owner, name = repo.name.split("/")
    query = "query($o:String!,$n:String!,$b:String!){repository(owner:$o,name:$n){mergeQueue(branch:$b){id}}}"
    d = gh_json("api", "graphql", "-f", f"query={query}", "-f", f"o={owner}", "-f", f"n={name}", "-f", f"b={repo.onto}")
    return d["data"]["repository"]["mergeQueue"] is not None


def canonical(author):
    """One spelling per account, so a user named like a bot never matches the bot."""
    login = author.get("login") or ""
    bot = author.get("is_bot") or author.get("type") == "Bot" or login.startswith("app/") or login.endswith("[bot]")
    login = login.lower()
    return re.sub(r"^app/|\[bot\]$", "", login) + "[bot]" if bot else login


PR_FIELDS = ("number,state,isDraft,author,headRefOid,headRefName,isCrossRepository,"
             "headRepositoryOwner,maintainerCanModify,baseRefName,mergeable,mergeStateStatus,reviewDecision,title,url,updatedAt")


def pr_view(repo, number):
    return gh_json("pr", "view", str(number), "-R", repo.name, "--json", PR_FIELDS)


def glob_match(name, glob):
    """`*` crosses directories; `**/` may match none."""
    pat = re.escape(glob).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", ".*").replace(r"\?", ".")
    return re.fullmatch(pat, name) is not None


def judge_hits(policy, names):
    """Files the owner or a check command names as deciding whether a change passes."""
    said = {t.strip("'\"();") for c in policy.get("autonomous_checks", []) for t in (c["run"] + " " + c.get("for", "").replace(",", " ")).split()}
    said |= {t.strip("'\"();") for w in (policy.get("contract") or {"work": {}})["work"].values() for c in w["runs"] for t in c.split()}
    owner = [n for n in names if any(glob_match(n, g) for g in policy.get("autonomous_judges", []))]
    run = [n for n in names if n in said or f"./{n}" in said]
    return [f"judge:{n}" for n in owner] + [f"{'guard' if is_guard(n) else 'judge'}:{n}" for n in run]


def is_guard(p):
    low = p.lower()
    named = re.search(r"(^|[_.-])(guard|lint|gate)([_.-]|$)", low.rsplit("/", 1)[-1])
    return bool(GUARD.search(low) or (named and TEST_FILE.search(low) and not low.endswith(".sh")))


def stops(policy, facts, own):
    """Hard limits that still need a person. Hands-off settles a guard in its own work by a verdict and a probe."""
    settles = own and policy["autonomous_profile"] == "hands-off" and policy["autonomous_landing"] != "upstream"
    return [h for h in facts["hard"] if not (settles and h.startswith("guard:"))]


def guards_of(facts):
    return sorted(h.partition(":")[2] for h in facts["hard"] if h.startswith("guard:"))


DIFF_ENTRY = (
    r'source.path() ++ "\0" ++ target.path() ++ "\0" ++ status ++ "\0" ++ '
    r'source.file_type() ++ "\0" ++ source.executable() ++ "\0" ++ '
    r'target.file_type() ++ "\0" ++ target.executable() ++ "\0" ++ '
    r'(source.conflict() || target.conflict()) ++ "\0"'
)
ATTR_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|(?:\\.|[^\s\\])+')
ATTR_GLOB = re.compile(r"\\.|(?<![^/])\*\*/|(?<![^/])\*\*$|\*+|\?|\[[^]]+\]|.", re.S)


def diff_attribute_pattern(pattern):
    parts = []
    for token in ATTR_GLOB.findall(pattern.removeprefix("/")):
        if token == "**/":
            parts.append("(?:.*/)?")
        elif token == "**":
            parts.append(".*")
        elif token.startswith("*"):
            parts.append("[^/]*")
        elif token == "?":
            parts.append("[^/]")
        elif token.startswith("[") and len(token) > 1:
            chars = token[1:-1]
            if chars.startswith(("!", "^")):
                chars = "^" + chars[1:]
            parts.append(r"(?!/)[" + chars + "]")
        else:
            parts.append(re.escape(token.removeprefix("\\")))
    return re.compile(("" if "/" in pattern else "(?:.*/)?") + "".join(parts), re.S)


def binary_attributes(base, names):
    """JJ's unified output does not apply the tree's Git diff attributes."""
    paths = set(names)
    if not paths:
        return set()
    available = set(jj("file", "list", "-r", base, "-T", r'path ++ "\0"',
                       "root-file:.gitattributes | root-glob:**/.gitattributes").split("\0"))
    directories = {"", *(directory for name in paths for directory in tree_ancestors(name))}
    marked = {}
    for directory in sorted(directories, key=lambda value: (value.count("/"), len(value))):
        attr_path = os.path.join(directory, ".gitattributes")
        if attr_path not in available:
            continue
        rules = tree_text(base, attr_path)
        if rules is None:
            continue
        prefix = directory + "/" if directory else ""
        for line in rules.splitlines():
            tokens = ATTR_TOKEN.findall(line)
            if len(tokens) < 2 or line.lstrip().startswith("#"):
                continue
            pattern, *attributes = tokens
            if pattern.startswith('"'):
                try:
                    pattern = json.loads(pattern)
                except ValueError as error:
                    raise Failure(f"cannot read binary attributes in {attr_path}") from error
            if pattern.startswith(("!", "[attr]")) or pattern.endswith("/"):
                continue
            state = None
            for attribute in attributes:
                if attribute in ("-diff", "binary"):
                    state = True
                elif attribute in ("diff", "!diff"):
                    state = False
                elif attribute.startswith("diff="):
                    # A named driver can set its own binary behavior.
                    state = True
            if state is not None:
                try:
                    matcher = diff_attribute_pattern(pattern)
                except re.error as error:
                    raise Failure(f"cannot read binary attributes in {attr_path}") from error
                for name in paths:
                    if name.startswith(prefix) and matcher.fullmatch(name[len(prefix):]):
                        marked[name] = state
    return {name for name, state in marked.items() if state}


def diff_entries(base, head, cwd=None):
    args = ("diff", "--from", exact_revision(base, cwd), "--to", exact_revision(head, cwd))
    fields = jj(*args, "-T", DIFF_ENTRY, cwd=cwd).split("\0")[:-1]
    if len(fields) % 8:
        raise Failure("unreadable JJ diff manifest")
    return [
        (old, new, status, file_mode(old_type, old_exec), file_mode(new_type, new_exec), conflict == "true")
        for old, new, status, old_type, old_exec, new_type, new_exec, conflict
        in zip(*(fields[i::8] for i in range(8)))
    ]


def changed_paths(base, head, cwd=None):
    return {path for old, new, status, *_ in diff_entries(base, head, cwd)
            for path in ((new,) if status == "copied" else (old, new))}


@lru_cache(maxsize=8)
def diff_sections(base, head, cwd):
    entries = diff_entries(base, head, cwd)
    args = ("diff", "--from", base, "--to", head, "--git", "--context", "0")
    patch = jj(*args, cwd=cwd)
    sections = re.split(r"(?m)^diff --git ", patch)[1:]
    if len(entries) != len(sections):
        raise Failure("JJ patch does not agree with its diff manifest")
    return list(zip(entries, sections))


def patch_lines(section):
    in_hunk = False
    for line in section.split("\n"):
        if line.startswith("@@ "):
            in_hunk = True
        elif in_hunk and line.startswith(("+", "-")):
            yield line[0], line[1:]


def diff_facts(repo, base, head, policy=None):
    """Files changed from the merge base, and every hard limit the change matches."""
    mb = merge_base(base, head)
    hits, files, touched, manifests = [], set(), set(), []
    sections = diff_sections(mb, head, workspace_root())
    attrs = binary_attributes(mb, {name for (old, new, *_), _ in sections for name in (old, new)})
    for (old, new, status, old_mode, new_mode, conflict), patch in sections:
        paths = [old, new] if old != new and status != "copied" else [new]
        files.add(paths[-1])
        touched |= set(paths)
        if conflict or "unknown" in (old_mode, new_mode):
            hits.append(f"unclassified:{new}")
        binary = any(line.startswith("Binary files ") and line.endswith(" differ")
                     for line in patch.partition("\n@@ ")[0].split("\n"))
        if old != new and not conflict:
            binary = binary or any(
                "\0" in (tree_text(rev, path) or "")[:8000]
                for rev, path, mode in ((mb, old, old_mode), (head, new, new_mode))
                if mode in ("100644", "100755")
            )
        if binary or attrs.intersection(paths):
            hits.append("unclassified:binary change")
        for mode in (old_mode, new_mode):
            if mode in ("120000", "160000"):
                hits.append(f"unclassified:{paths[-1]}")
        if old_mode != new_mode and "000000" not in (old_mode, new_mode):
            hits.append(f"unclassified:{paths[-1]}")
        for p in paths:
            low = p.lower()
            if MANIFEST.search(low):
                manifests.append(p)
            elif not LOCKFILE.search(low):
                # userAuth and UserAuth read as user_auth.
                spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", p).lower()
                mine = [name for name, pat in HARD_PATHS if re.search(pat, low) or re.search(pat, spaced)]
                # A changelog line releases nothing.
                if low.rsplit("/", 1)[-1] == "changelog.md" and only_grows(mb, head, p):
                    mine = [n for n in mine if n != "release"]
                if is_guard(p):
                    mine.append("guard")
                if GUARD.search(low):
                    # Its own name is what a judge pattern sees; a protected folder or subject around it still counts.
                    around = low.rsplit("/", 1)[0] + "/" if "/" in low else ""
                    mine = [n for n in mine if n != "judge"] + \
                        [n for n, pat in HARD_PATHS if n == "judge" and around and re.search(pat, around)]
                hits += [f"{name}:{p}" for name in mine]
    for name in touched:
        if TEST_FILE.search(name.lower()):
            # Tests judge the change; a person decides to have fewer of them. Imports, comments and blank lines are not tests.
            counted = [s for s, t in changed_lines(mb, head, name) if not NOT_A_TEST.search(t)]
            if counted.count("-") > counted.count("+"):
                hits.append(f"fewer-tests:{name}")
    major = False
    for p in sorted(set(manifests)):
        verdict = manifest_change(changed_lines(mb, head, p))
        if verdict == "other":
            hits.append(f"judge:{p}")
        major = major or verdict == "major"
    for p in files:
        if LOCKFILE.search(p.lower()):
            lines = changed_lines(mb, head, p)
            if p.lower().endswith("gemfile.lock"):
                major = major or gem_major(tree_text(mb, p) or "", tree_text(head, p) or "")
            elif p.lower().endswith("package-lock.json"):
                was, will = (tree_text(x, p) or "" for x in (mb, head))
                verdict = npm_change(was, will)
                major = major or verdict == "major"
                if verdict == "source":
                    hits.append(f"unclassified:{p}")
                continue
            else:
                major = major or lock_major(lines)
            if lock_source_changed(lines):
                hits.append(f"unclassified:{p}")
    for _, text in changed_lines(mb, head):
        if "\r" in text.rstrip("\r"):
            hits.append("unclassified:carriage return")
        hits += [f"{name}:changed line" for name, pat in HARD_LINES if name != "data-deletion" and re.search(pat, text, re.I)]
    for p in touched:
        # A test cleans up its own database. What ships does not.
        if not OWN_TEST.search(p.lower()):
            hits += [f"data-deletion:changed line in {p}" for _, text in changed_lines(mb, head, p)
                     if any(n == "data-deletion" and re.search(pat, text, re.I) for n, pat in HARD_LINES)]
    hits += judge_hits(policy or {}, touched)
    if re.search(r"\[(skip ci|ci skip|no ci|skip actions|actions skip)\]|^(skip-checks|release-as):",
                 jj("log", "--no-graph", "-r", commit_range(mb, head), "-T", r'description ++ "\n"'), re.I | re.M):
        hits.append("release:commit message")
    dependencies = bool(files) and all(MANIFEST.search(f.lower()) or LOCKFILE.search(f.lower()) for f in files)
    return {"merge_base": mb, "files": len(files), "hard": sorted(set(hits)), "major": major,
            "only_dependencies": dependencies, "names": sorted(touched)}


def only_grows(base, head, path):
    return not any(s == "-" for s, _ in changed_lines(base, head, path))


def changed_lines(base, head, path=None):
    """[(sign, text)] for every changed line. File headers end at the first hunk."""
    out = []
    for (old, new, status, old_mode, new_mode, conflict), section in diff_sections(base, head, workspace_root()):
        if path is not None and path not in (old, new):
            continue
        if old == new:
            out.extend(patch_lines(section))
        elif not conflict:
            # The gate evaluates each side of a rename as a removal and addition.
            for name, sign, rev, mode in ((old, "-", base, old_mode), (new, "+", head, new_mode)):
                if (path is None or path == name) and mode in ("100644", "100755") and not (sign == "-" and status == "copied"):
                    text = tree_text(rev, name)
                    if text and "\0" not in text:
                        out.extend((sign, line) for line in text.removesuffix("\n").split("\n"))
    return out


def major_pair(x, y):
    xs, ys = [v.lstrip("v").split(".") for v in (x, y)]
    return xs[0] != ys[0] or (xs[0] == "0" and xs[1] != ys[1])


def lock_source_changed(lines):
    """Where a dependency comes from changed, or its contents did without its version."""
    def hosts(sign):
        return {h for s, t in lines if s == sign for h in re.findall(r"[a-z+]+://([^/\s\"']+)", t)}

    def versions(sign):
        return sorted(v for s, t in lines if s == sign for v in VERSION.findall(re.sub(r"\S+://\S+", "", t)))
    git_source = any(s == "+" and re.search(r"git\+|git@|github:|\.git\b|file:|link:", t) for s, t in lines)
    return bool(hosts("+") - hosts("-")) or git_source or versions("+") == versions("-")


def lock_major(lines):
    old = [v for sign, t in lines if sign == "-" for v in VERSION.findall(t)]
    new = [v for sign, t in lines if sign == "+" for v in VERSION.findall(t)]
    return not old or len(old) != len(new) or any(major_pair(x, y) for x, y in zip(old, new))


def npm_change(old, new):
    """By package name: a direct dependency that is new, or any that changed majorly, is major. Where it comes from may not change."""
    try:
        docs = [json.loads(x) for x in (old, new)]
        a, b = (d["packages"] for d in docs)
    except (ValueError, KeyError, TypeError, RecursionError):
        return "source"
    # An older format lists every package twice, and only one copy is read here.
    if any(d.get("lockfileVersion") != 3 or "dependencies" in d for d in docs) \
            or any(not isinstance(p, dict) or not all(isinstance(v, dict) for v in p.values()) for p in (a, b)):
        return "source"
    host = "https://registry.npmjs.org/"

    def own(p):
        return {k for f in ("dependencies", "devDependencies", "optionalDependencies") for k in (p.get("", {}).get(f) or {})}
    if own(b) - own(a):
        return "major"
    verdict = "same"
    for k, v in b.items():
        if not k:
            continue
        o = a.get(k)
        name = k.split("node_modules/")[-1]
        # The package at this path, from the public registry, under its own name.
        here = "name" not in v and str(v.get("resolved", "")).startswith(f"{host}{name}/-/")
        if v.get("inBundle") and "resolved" not in v and not v.get("link"):
            # Shipped inside the package above it, whose own entry is checked.
            up = k
            while up in b and b[up].get("inBundle"):
                up = up.rsplit("/node_modules/", 1)[0] if "/node_modules/" in up else ""
            holder = b.get(up) or {}
            own_name = up.split("node_modules/")[-1]
            held = up and str(holder.get("resolved", "")).startswith(f"{host}{own_name}/-/") and holder.get("integrity")
            if o == v or held and holder != a.get(up) and (o is None or o.get("inBundle")):
                continue
            return "source"
        if o is not None and here and not str(o.get("resolved", "")).startswith(f"{host}{name}/-/"):
            return "source"
        if v.get("link") or not here or not v.get("integrity"):
            if o != v:
                return "source"
            continue
        if o is None:
            if v.get("hasInstallScript"):
                return "source"
            continue
        if o.get("version") == v.get("version"):
            if o.get("integrity") != v.get("integrity") or o.get("resolved") != v.get("resolved"):
                return "source"
        elif v.get("hasInstallScript") and not o.get("hasInstallScript"):
            return "source"
        else:
            x, y = (str(e.get("version", "0.0")) + ".0" for e in (o, v))
            # Below 1.0 a minor may break whoever asked for it directly; a transitive one is its parent's business.
            direct = k == f"node_modules/{name}" and name in own(b)
            if major_pair(x, y) and (direct or x.split(".")[0] != y.split(".")[0]):
                verdict = "major"
    return verdict


def gem_major(old, new):
    """A gem that is new, or whose own version changed majorly. What one gem asks of another is not an install."""
    def gems(text):
        out = {}
        for name, v in re.findall(r"^ {4}(\S+) \(([^)]+)\)\r?$", text, re.M):
            out.setdefault(name, set()).add(v.split("-")[0])
        return out
    was, now_ = gems(old), gems(new)
    rest = [re.search(r"^(?:RUBY VERSION|BUNDLED WITH)\r?\n\s+(.+)$", t, re.M | re.S) for t in (old, new)]
    tools = [VERSION.findall(r.group(1)) if r else [] for r in rest]
    return not was or not set(now_) <= set(was) or len(tools[0]) != len(tools[1]) \
        or any(major_pair(x, y) for x, y in zip(*tools)) \
        or any(major_pair(x, y) for n in now_ for x in was[n] for y in now_[n])


def manifest_change(lines):
    minus = [t for sign, t in lines if sign == "-"]
    plus = [t for sign, t in lines if sign == "+"]
    if not minus or len(minus) != len(plus):
        return "other"
    kind = "versions"
    for a, b in zip(minus, plus):
        own = re.match(r"""\s*["']?version["']?\s*[:=]""", b)
        if own or VERSION.sub("V", a) != VERSION.sub("V", b) or not VERSION.search(b):
            return "other"
        if any(major_pair(x, y) for x, y in zip(VERSION.findall(a), VERSION.findall(b))):
            kind = "major"
    return kind


def adopted(rows, number):
    return [r for r in rows if r["event"] == "adopt" and r.get("pr") == number]


def commits_attributed(repo, pr, allowed):
    """Every commit up to this exact head belongs to an allowed account GitHub can vouch for."""
    commits = gh_list(repo.name, "pulls", pr["number"], "commits")
    if not commits or len(commits) >= 250 or commits[-1].get("sha") != pr["headRefOid"]:
        return False
    owner = ((pr.get("headRepositoryOwner") or {}).get("login") or "").lower()
    for c in commits:
        who = canonical(c.get("author") or {})
        verified = (c.get("commit", {}).get("verification") or {}).get("verified") is True
        # The address on an unsigned commit can be anyone's, unless only that person can push there.
        alone = pr.get("isCrossRepository") is True and pr.get("maintainerCanModify") is False
        if who not in allowed or (not verified and not (alone and who == owner and who != repo.login)):
            return False
    return True


def author_facts(repo, policy, rows, pr):
    """Who this PR may be trusted as: own, own-unrecorded, trusted, babysit or unlisted."""
    author = canonical(pr["author"])
    if author == repo.login:
        mine = [r for r in adopted(rows, pr["number"]) if r.get("head") == pr["headRefOid"]]
        if mine and not pr["isCrossRepository"]:
            return "own", author, mine[-1]
        # The same account's other PRs are a person's, and a person lands them.
        return "own-unrecorded", author, None
    trusted = set(policy.get("autonomous_trusted_authors", []))
    babysit = set(policy.get("autonomous_babysit_authors", []))
    if author in trusted and commits_attributed(repo, pr, trusted | {repo.login}):
        return "trusted", author, None
    if author in babysit and commits_attributed(repo, pr, trusted | babysit | {repo.login}):
        return "babysit", author, None
    return "unlisted", author, None


def people_on(repo, kind, number):
    """Everyone whose text or code is part of an issue or PR."""
    item = gh_json("api", f"repos/{repo.name}/issues/{number}")
    people = [item.get("user")] + [c.get("user") for c in gh_list(repo.name, "issues", number, "comments")]
    if kind == "pr":
        for what in ("comments", "reviews"):
            people += [c.get("user") for c in gh_list(repo.name, "pulls", number, what)]
        people += [c.get("author") for c in gh_list(repo.name, "pulls", number, "commits")]
    return {canonical(p or {}) for p in people}


def origin_trusted(repo, policy, origin):
    if origin in ("internal", "external"):
        return origin == "internal"
    kind, _, number = origin.partition(":")
    if kind == "idea":
        # The run's own found work. `job` refuses one that was never parked.
        return True
    if kind not in ("issue", "pr") or not number.isdigit():
        raise Failure(f"origin must be internal, external, issue:N, pr:N or idea:SLUG, not {origin!r}")
    return people_on(repo, kind, number) <= set(policy["autonomous_trusted_authors"]) | {repo.login}


def work_trusted(repo, policy, rows, number):
    """Asked again at landing: every job behind this PR, and everyone who has since spoken on either."""
    jobs = [job_of(rows, r["job"]) for r in adopted(rows, number)]
    return all(j and j.get("origin_trusted") and origin_trusted(repo, policy, j["origin"]) for j in jobs) \
        and origin_trusted(repo, policy, f"pr:{number}")


def receipt(rows, subject, head, base, kind, **match):
    for r in reversed(rows):
        if (r["event"] == "receipt" and r.get("subject") == subject and r.get("kind") == kind and r.get("onto") == ONTO
                and all(r.get(k) == v for k, v in match.items())):
            return r if r.get("head") == head and r.get("base") == base else None
    return None


def change_of(base, head):
    """The exact change: each path with the content it had and has. The same only on files nobody else touched."""
    mb = merge_base(base, head)
    entries = diff_entries(mb, head)
    if not entries or any(conflict for *_, conflict in entries):
        return None
    paths = {name for old, new, *_ in entries for name in (old, new)}
    modes = [tree_modes(rev, *paths) for rev in (mb, head)]
    proof = bytearray()
    for name in sorted(paths, key=os.fsencode):
        old, new = (tree.get(name, "000000") for tree in modes)
        if {old, new} - {"000000", "100644", "100755"}:
            return None
        before, after = (blob_id(rev, name, mode) for rev, mode in ((mb, old), (head, new)))
        if old == new and before == after:
            continue
        status = "A" if old == "000000" else "D" if new == "000000" else "M"
        proof.extend(f":{old} {new} {before} {after} {status}\0".encode())
        proof.extend(os.fsencode(name) + b"\0")
    return hashlib.sha256(proof).hexdigest() if proof else None


def blob_id(revision, path, mode):
    """Reproduce the existing receipt format for regular files and deletions."""
    if mode == "000000":
        return "0" * 40
    data = tree_text(revision, path).encode("utf-8", "surrogateescape")
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def carried_review(rows, subject, head, base):
    """A review of this exact change on an earlier base, when nothing in the folders it touches has moved since."""
    jobs = {r["job"] for r in rows if r["event"] == "adopt" and (r.get("sha") == head or f"pr:{r.get('pr')}" == subject)}
    mine = {f"direct:{r['sha']}" if r.get("sha") else f"pr:{r.get('pr')}" for r in rows if r["event"] == "adopt" and r["job"] in jobs}
    # The latest word on this job's work, whatever it was about.
    last = next((r for r in reversed(rows) if r["event"] == "receipt" and r.get("kind") == "review" and r.get("subject") in mine
                 and r.get("onto") == ONTO), None)
    if not last or not last.get("ok") or not last.get("change") or last["change"] != change_of(base, head):
        return None
    if not is_ancestor(last["from"], base):
        return None
    mb = merge_base(base, head)
    folders = {os.path.dirname(n) for n in changed_paths(mb, head)}
    # Every commit between, so a change and its revert both count.
    moved = {n for rev in revision_ids(commit_range(last["from"], base))
             for parent in commit_parents(rev) for n in changed_paths(parent, rev)}
    def near(n):
        at = os.path.dirname(n)
        return at in folders or any(f and at.startswith(f + "/") for f in folders)
    return None if any(near(n) for n in moved) else last


def receipt_reasons(policy, rows, subject, head, base, guards=(), kinds=()):
    out = []
    for g in guards:
        r = receipt(rows, subject, head, base, "guard", file=g, checks=checks_id(policy))
        if r is None:
            out.append("guard-missing")
        elif not r.get("ok"):
            out.append("guard-failed")
    for kind in ("test", "review"):
        # A test under different checks is not a test under these.
        match = {"checks": checks_id(policy), **ran_for(policy, kinds)} if kind == "test" else {}
        r = receipt(rows, subject, head, base, kind, **match)
        if r is None and kind == "review":
            r = carried_review(rows, subject, head, base)
        if r is None:
            out.append(f"{kind}-missing")
        elif not r.get("ok"):
            out.append(f"{kind}-failed")
    for rule in judged(policy, kinds):
        r = receipt(rows, subject, head, base, "rule", rule=rule_id(rule))
        if r is None:
            out.append("rule-unjudged")
        elif not r.get("ok"):
            out.append("rule-denied")
    return out


def main_reasons(repo, motion, job, passed, head_state=None):
    state, failing, _ = checks_at(repo, repo.tip())
    if state in ("green", "not-run"):
        return []
    if state == "red" and motion == "main-red" and job and job.get("red_tip") == repo.tip() \
            and (set(failing) <= set(passed) or head_state == "not-run"):
        # When GitHub runs nothing for the repair, its test on this tip stands for the checks that fail there.
        return []
    return ["main-not-green"]


def job_landed(rows, job_id, events=("land",)):
    work = {r.get("sha") or r.get("pr") for r in rows if r["event"] == "adopt" and r["job"] == job_id}
    return any(r["event"] in events and (r.get("sha") or r.get("pr")) in work for r in rows)


def job_of(rows, job_id):
    return next((r for r in rows if r["event"] == "job" and r.get("job") == job_id), None)


def park_lookup(rows):
    """Compute park state once, only if an unfinished adoption needs it."""
    @lru_cache(maxsize=1)
    def current():
        return parked(rows)
    return current


def outcome_of(rows, job_id, current_parks):
    """What became of a job, for a reader who sets it beside the decision it was to change."""
    if job_landed(rows, job_id):
        return {"outcome": "landed"}
    if job_landed(rows, job_id, ("rejected",)):
        return {"outcome": "rejected"}
    end = next((r for r in reversed(rows) if r["event"] == "job-end" and r["job"] == job_id), None)
    if end:
        return {"outcome": "ended", "why": end["why"]}
    latest = next((r for r in reversed(rows) if r["event"] == "adopt" and r["job"] == job_id), None)
    if not latest:
        return {"outcome": "started"}
    item = f"pr:{latest['pr']}" if latest.get("pr") else f"commit:{latest.get('sha')}"
    return {"outcome": "parked" if item in current_parks() else "in flight"}


def motion_of(job, facts):
    """The caller never picks the motion: it is the recorded job's, or what the diff is."""
    return job["motion"] if job else "stack" if facts["only_dependencies"] else "backlog"


def on_the_team(repo, pr, author):
    """Whether this author can push here. Listing someone as trusted does not make them the team."""
    if author == repo.login or not pr["isCrossRepository"]:
        return True
    try:
        return gh_json("api", f"repos/{repo.name}/collaborators/{author}/permission").get("permission") in ("admin", "maintain", "write")
    except (Failure, AttributeError):
        return False


def gate(repo, policy, rows, number):
    """Everything that decides whether this PR may merge now."""
    if not policy["active"]:
        return [policy["reason"]], {}
    pr = pr_view(repo, number)
    head, base, reasons = pr["headRefOid"], repo.tip(), []
    if pr["state"] != "OPEN":
        return ["not-open"], {"pr": pr}
    trust, author, adoption = author_facts(repo, policy, rows, pr)
    job = job_of(rows, adoption["job"]) if adoption else None
    repo.fetch_pr(number, head)
    facts = diff_facts(repo, base, head, policy)
    motion = motion_of(job, facts)
    level = level_for(policy, motion, author, landed_count(repo, rows, motion))
    if policy["autonomous_landing"] == "direct":
        reasons.append("lands-directly")
    if trust not in ("own", "trusted"):
        reasons.append("author-not-trusted")
    if trust == "own" and not job:
        reasons.append("job-missing")
    if job and not work_trusted(repo, policy, rows, number):
        reasons.append("origin-not-trusted")
    if level != "merge":
        reasons.append(f"level-{level}")
    if pr["isDraft"]:
        reasons.append("draft")
    if pr["baseRefName"] != repo.onto:
        reasons.append("not-target-base" if ONTO else "not-default-base")
    if ONTO:
        # GitHub's merge and update-branch calls pin the head, never the base: a retarget just before either sends it to
        # a branch nobody approved. No later check undoes that, so the script never makes either write for a target.
        reasons.append("target-merge-unpinned")
    if gh_json("pr", "list", "-R", repo.name, "--base", pr["headRefName"], "--state", "open", "--json", "number"):
        reasons.append("stack-member")
    if pr["reviewDecision"] in ("CHANGES_REQUESTED", "REVIEW_REQUIRED"):
        reasons.append("review-required")
    if pr["mergeable"] != "MERGEABLE":
        reasons.append("not-mergeable")
    state, _, passed = checks_at(repo, head, ONTO)
    # Unstable means a check nothing requires failed, and which ones count is judged by name below.
    steady = ("CLEAN", "HAS_HOOKS", "BEHIND") + (("UNSTABLE",) if state in ("green", "not-run") else ())
    if pr["mergeStateStatus"] not in steady:
        reasons.append(f"merge-state-{pr['mergeStateStatus'].lower()}")
    rules = rules_on_default(repo)
    if rules is None:
        reasons.append("rules-unreadable")
    elif "merge_queue" in rules or has_merge_queue(repo):
        reasons.append("merge-queue")
    if state not in ("green", "not-run"):
        reasons.append(f"checks-{state}")
    _, main_failing, main_passed = checks_at(repo, base)
    judges = set(main_passed) | set(main_failing)
    if state == "green" and judges and not set(passed) & judges:
        # Something passed, but nothing that also judges the default branch.
        reasons.append("checks-unrelated")
    reasons += main_reasons(repo, motion, job, passed, state)
    if not is_ancestor(base, head):
        reasons.append("behind")
    stopped = stops(policy, facts, trust == "own")
    if stopped:
        reasons.append("hard-limit")
    if facts["major"]:
        reasons.append("major-update")
    reasons += receipt_reasons(policy, rows, f"pr:{number}", head, base, () if stopped else guards_of(facts), kinds_of(policy, job, motion))
    said, promised = contract_says(policy, job, motion, author, bool(policy.get("contract")) and on_the_team(repo, pr, author))
    reasons += said
    return reasons, {**({"promised": promised} if promised else {}),
                     "kind": (job or {}).get("kind"), "pr": number, "url": pr["url"], "head": head, "base": base, "level": level, "motion": motion,
                     "author": author, "trust": trust, "hard_limits": stopped, "guards": guards_of(facts), "branch": pr["headRefName"],
                     **({"landing_branch": ONTO} if ONTO else {})}


# --- commands ----------------------------------------------------------------

def cmd_policy(a, repo):
    p = load_policy(repo)
    if p["active"]:
        rows = ledger(repo)
        p["levels"] = {m: level_for(p, m, None, landed_count(repo, rows, m)) for m in p["autonomous_motions"]}
        p["rules"] = [{"id": rule_id(r), "text": r} for r in judged(p)]
        if p.get("contract"):
            p["kinds"] = {k: {"motion": w["motion"], "team": w["open_to"].get("team"), "rules": [rule_id(r) for r in [w["is"], *w["rules"]]], "examples": w["examples"]}
                          for k, w in p["contract"]["work"].items()}
        p["jobs_left"] = jobs_left(p, rows)
        p["landing"] = p["autonomous_landing"]
        p["allowance"] = {"enforced": True, **(allowance(repo) or {"state": "none"})}
    return emit(p)


def branch_tip(repo, branch, tips):
    """The fresh tip of a branch a ledger row names (None: the default branch), or None when it cannot be read."""
    if branch not in tips:
        if branch is None:
            tips[branch] = repo.policy_tip(fresh=True)
        elif branch == ONTO:
            tips[branch] = repo.tip(fresh=True)
        elif TARGET.fullmatch(branch):
            try:
                tips[branch] = repo.origin_tip(branch)
            except Failure:
                tips[branch] = None
        else:
            tips[branch] = None
    return tips[branch]


def settle(repo, rows):
    """Record how PRs ended: a merge this script asked for, or a person's verdict on an own PR.

    Each is judged against the branch recorded with it, never the one a later policy names.
    """
    ended = {(r.get("pr"), r.get("head")) for r in rows if r["event"] in ("land", "rejected") and r.get("pr")}
    heads = {}
    for r in rows:
        if r["event"] in ("land-intent", "adopt") and r.get("pr"):
            motion = r.get("motion") or (job_of(rows, r["job"]) or {}).get("motion")
            heads[r["pr"]] = {"head": r["head"], "motion": motion, "by": r["event"], "onto": r.get("onto")}
    closed = {r["item"] for r in rows if r["event"] == "close"}
    recorded = {r["pr"] for r in rows if r["event"] == "adopt" and r.get("pr") and f"pr:{r['pr']}" not in closed}
    tips = {}
    tip = branch_tip(repo, ONTO, tips)
    intents = {r["sha"]: r for r in rows if r["event"] == "land-intent" and r.get("sha")}
    landed = {r.get("merge_sha") for r in rows if r["event"] == "land"}
    confirmed = {r["sha"] for r in rows if r["event"] == "land" and r.get("sha") and r.get("by") == "script"}
    adoptions = {r["sha"]: r for r in rows if r["event"] == "adopt" and r.get("sha")}
    rows_of = {**adoptions, **intents}

    def on_branch(sha, branch):
        at = branch_tip(repo, branch, tips)
        return bool(at) and known_revision(sha) and is_ancestor(sha, at)

    reached = {sha for sha in (intents.keys() | adoptions.keys()) - landed if on_branch(sha, rows_of[sha].get("onto"))}
    included = joined_work(rows, confirmed | (reached & intents.keys()), reached)
    for sha in reached - included:
        if sha in intents:
            motion, by = intents[sha]["motion"], "script"
        else:
            job = job_of(rows, adoptions[sha]["job"]) or {}
            motion, by = job.get("motion"), "person"
        append(repo, "land", sha=sha, motion=motion, head=sha, by=by, merge_sha=sha, onto=rows_of[sha].get("onto"))
    for number, h in heads.items():
        if (number, h["head"]) in ended:
            continue
        try:
            pr = gh_json("pr", "view", str(number), "-R", repo.name, "--json", "state,mergeCommit,headRefOid,baseRefName")
        except Failure:
            continue  # one unreadable PR never stops a run; asked again next time
        meant = h["onto"] or repo.default
        if pr["state"] == "MERGED" and pr.get("baseRefName") != meant:
            # Merged into a branch it was not recorded for: never a clean landing, and the owner hears of a merge the script asked for.
            append(repo, "rejected", pr=number, motion=h["motion"], head=h["head"], why="landed-off-target",
                   landed_on=pr.get("baseRefName"), onto=h["onto"])
            if h["by"] == "land-intent":
                append(repo, "park", item=f"pr:{number}", updated=None, main=None, tip=tip, why="landed-off-target",
                       recommend=f"check what merged into {pr.get('baseRefName')} and revert it if it should not be there",
                       needs="authority", tried=f"the script merged it after reading its base as {meant}", instruction=None)
        elif pr["state"] == "MERGED" and pr["headRefOid"] == h["head"]:
            sha = (pr.get("mergeCommit") or {}).get("oid") or ""
            if not SHA.match(sha) or not on_branch(sha, h["onto"]):
                continue  # merged, but not visible on its branch yet; asked again next run
            append(repo, "land", pr=number, motion=h["motion"], head=h["head"],
                   by="script" if h["by"] == "land-intent" else "person", merge_sha=sha, onto=h["onto"])
        elif pr["state"] in ("MERGED", "CLOSED") and number in recorded:
            # Closed, or merged only after a person changed it: not a clean landing.
            append(repo, "rejected", pr=number, motion=h["motion"], head=h["head"], onto=h["onto"])


def not_the_maintainer(repo, policy):
    """Why this account only contributes here. Settings that come with a clone speak for whoever maintains it."""
    if not policy.get("contract") or repo.upstream:
        return None
    facts = gh_json("api", f"repos/{repo.name}")
    if (facts.get("permissions") or {}).get("push") is False:
        return "cannot-push"
    # A fork's own maintainer says so in a file the clone did not bring.
    return "fork" if facts.get("fork") and "config.local.yaml" not in policy["source"] else None


def one_answer_blocks(repo, rows):
    """The parked repair of the default branch that every landing waits for, once a run has come back with nothing because of it.

    One run a day still looks, and so does one after the tip moved, the owner answered, or anything landed.
    """
    for item, p in parked(rows).items():
        if p.get("needs") not in ("authority", "access") or p.get("tip") != repo.tip():
            continue
        kind, _, n = item.partition(":")
        jobs = [r["job"] for r in rows if r["event"] == "adopt" and (kind == "pr" and str(r.get("pr")) == n or kind == "commit" and r.get("sha") == n)]
        if kind != "main" and not any((job_of(rows, j) or {}).get("motion") == "main-red" for j in jobs):
            continue
        at = max(i for i, r in enumerate(rows) if r["event"] == "park" and r["item"] == item)
        since = rows[at:]
        runs = [r for r in since if r["event"] == "run"]
        if runs and parse_iso(runs[-1]["at"]) > now() - timedelta(days=1) and not any(r["event"] in ("land", "close", "answer", "rejected", "adopt") for r in since) \
                and (checks_at(repo, repo.tip())[0] not in ("green", "not-run") or fails_here(repo, rows)):
            return p
    return None


def cmd_begin(a, repo):
    policy = load_policy(repo)
    if not policy["active"] or a.dry_run:
        return emit({"token": None, "mode": "report-only", "reason": policy.get("reason", "dry-run"),
                     "detail": policy.get("detail")})
    stranger = not_the_maintainer(repo, policy)
    if stranger:
        return emit({"token": None, "mode": "contribute", "why": stranger})
    with locked(repo):
        if repo.upstream:
            upstream.mark(sys.modules[__name__], repo)
        state = read_state(repo)
        if state.get("corrupt"):
            return deny("state-corrupt")
        reclaimed = False
        if state.get("token"):
            if parse_iso(state["at"]) + LEASE_TTL >= now():
                # Never the token: whoever has it can act as that run.
                return deny("locked", last_renewed=state["at"], expires=iso(parse_iso(state["at"]) + LEASE_TTL),
                            holder={"began": state.get("began"), "worktree": state.get("worktree")})
            reclaimed = True
        token = secrets.token_hex(TOKEN_HEX // 2)
        settle(repo, ledger(repo))
        rows = ledger(repo)
        held = None if a.anyway or repo.upstream else one_answer_blocks(repo, rows)
        if held:
            first = not any(r["event"] == "blocked" and r["item"] == held["item"] and r["parked_at"] == held["at"] for r in rows)
            if first:
                append(repo, "blocked", item=held["item"], parked_at=held["at"])
            write_state(repo, {})
            return emit({"token": None, "mode": "blocked", "item": held["item"], "why": held["why"], "recommend": held["recommend"], "tell_owner": first})
        under_allowance = allowance(repo) is not None
        write_state(repo, {"token": token, "at": iso(now()), "began": iso(now()),
                           "worktree": workspace_root(), **(upstream.keep(repo) if repo.upstream else {})})
        try:
            append(repo, "run", token_hash=hashlib.sha256(token.encode()).hexdigest()[:12], reclaimed=reclaimed, under_allowance=under_allowance)
        except (Failure, OSError):
            # Still under the lock: only this unissued lease can be here.
            os.unlink(os.path.join(store_dir(repo), "state.json"))
            raise
    return emit({"token": token, "mode": "act", "reclaimed": reclaimed, "jobs_left": jobs_left(policy, ledger(repo))})


def worktrees():
    template = 'root ++ "\\0" ++ target.commit_id() ++ "\\0" ++ if(target.empty(), target.parents().map(|p| p.commit_id()).join(" "), "") ++ "\\0"'
    fields = jj("workspace", "list", "-T", template).split("\0")
    for path, head, parents in zip(fields[::3], fields[1::3], fields[2::3]):
        yield {"worktree": path, "HEAD": head, "parents": parents.split()}


def holders(sha, base):
    """What holds this commit now. For a merge, also what holds the branch it joins, which is where the work was done."""
    # Anyone's new worktree sits on what the default branch already has.
    joined = [p for p in commit_parents(sha)[1:] if not is_ancestor(p, base)]
    return {**held_by(sha), "joined": {p: held_by(p) for p in joined}}


def held_by(sha):
    fields = jj("bookmark", "list", "-r", exact_revision(sha), "-T",
                r'if(!remote && !conflict, name ++ "\0" ++ normal_target.commit_id() ++ "\0")').split("\0")
    refs = [f"refs/heads/{name}" for name, target in zip(fields[::2], fields[1::2]) if target == sha]
    return {"trees": [w["worktree"] for w in worktrees() if w["HEAD"] == sha or w["parents"] == [sha]], "refs": refs}


def cmd_clean(a, repo):
    """List retirement candidates and expire old test logs."""
    with locked(repo):
        require_lease(repo, a.token)
    note_worktrees(repo)
    rows, tip = ledger(repo), repo.tip()
    done = {r["job"] for r in rows if r["event"] == "adopt" and job_landed(rows, r["job"])}
    kept = {k.partition(":")[2] for k in parked(rows) if k.startswith("commit:")}
    mine = [r for r in rows if r["event"] == "adopt" and r.get("sha") and r["job"] in done and r["sha"] not in kept]
    ours = {(p, r["sha"]) for r in mine for p in r.get("trees", []) + r.get("refs", [])}
    ours |= {(p, sha) for r in mine for sha, h in r.get("joined", {}).items() if sha not in kept for p in h["trees"] + h["refs"]}
    protected = {f"refs/heads/{repo.default}", f"refs/heads/{repo.onto}"}
    left = [{"path": path, "head": sha, "why": "verify-ownership-and-retire-natively"}
            for path, sha in sorted(ours) if path not in protected]
    paths = []
    store = store_dir(repo)
    for name in os.listdir(store):
        path = os.path.join(store, name)
        if re.fullmatch(r"test-[0-9a-f]{12}\.log", name) and now().timestamp() - os.path.getmtime(path) > 7 * 86400:
            if not a.dry_run:
                os.unlink(path)
            paths.append(path)
    if a.dry_run:
        return emit({"candidates": paths, "removed": [], "left": left, "tip": tip})
    return emit({"removed": paths, "left": left, "tip": tip})


def cmd_end(a, repo):
    with locked(repo):
        require_lease(repo, a.token)
        write_state(repo, {})
    return emit({"ended": True})


def cmd_heartbeat(a, repo):
    with locked(repo):
        require_lease(repo, a.token)
    return emit({"held": True})


def was_owners(rows, item):
    """Neither an answer nor parking it again as unfinished work makes the owner's question the run's to settle."""
    return any(r["event"] == "park" and r["item"] == item and r.get("needs") != "later" for r in rows)


def owner_question(rows, item):
    """A question for the owner about this item that no answer has closed. Parking it again as `later` does not."""
    last = next((r for r in reversed(rows) if r["event"] == "answer" and r["item"] == item
                 or r["event"] == "park" and r["item"] == item and r.get("needs") != "later"), None)
    return last if last and last["event"] == "park" else None


def parked(rows):
    out, taken = {}, {}
    for n, r in enumerate(rows):
        if r["event"] == "park":
            out[r["item"]] = r
        elif r["event"] == "answer":
            out.pop(r["item"], None)
            taken.pop(r["item"], None)
        elif r["event"] in ("land", "rejected"):
            out.pop(f"pr:{r.get('pr')}", None)
            # Earlier attempts at the same job are settled with it.
            jobs = {x["job"] for x in rows if x["event"] == "adopt" and r.get("sha") and x.get("sha") == r["sha"]}
            for x in rows:
                if x["event"] == "adopt" and x.get("sha") and (x["job"] in jobs or x["sha"] == r.get("sha")):
                    out.pop(f"commit:{x['sha']}", None)
        elif r["event"] in ("close", "drop"):
            out.pop(r["item"], None)
            taken.pop(r["item"], None)
        elif r["event"] == "adopt":
            # Work on it exists now; a job that only started may end with nothing.
            origin = (job_of(rows, r["job"]) or {}).get("origin")
            if not (origin or "").startswith("idea:") or not was_owners(rows, origin):
                p = out.pop(origin, None)
                if p and origin.startswith("idea:"):
                    taken[origin] = n, p
    if not taken:
        return out
    over = {r["job"] for r in rows if r["event"] == "job-end"}
    for item, (n, p) in taken.items():
        # Every job that took the idea up since it was last parked is over, and none landed or was rejected since: it is work again.
        since = rows[n:]
        jobs = {r["job"] for r in since if r["event"] == "adopt" and (job_of(rows, r["job"]) or {}).get("origin") == item}
        if jobs <= over and not any(job_landed(since, j, ("land", "rejected")) for j in jobs):
            out.setdefault(item, p)
    return out


def wait_facts(repo, number):
    """(the PR, what about it would make it due again)"""
    p = gh_json("pr", "view", str(number), "-R", repo.name, "--json",
                "state,author,headRefOid,updatedAt,mergeable,reviewDecision,statusCheckRollup")
    checks = sorted(f"{c.get('name') or c.get('context')} {c.get('status')} {c.get('conclusion') or c.get('state')}" for c in p.get("statusCheckRollup") or [])
    return p, [p["state"], p["headRefOid"], p["updatedAt"], p.get("mergeable"), p.get("reviewDecision"), checks]


def still_to_come(repo, until):
    m = UNTIL.fullmatch(str(until))
    return bool(m) and (m[1] > iso(now())[:10] if m[1] else wait_facts(repo, m[2])[0]["state"] == "OPEN")


def wait_began(repo, rows, item):
    """When the wait this item is still in began, however often it was parked since; now when it is in none."""
    p = None
    for r in rows:
        if r.get("item") == item:
            p = r if r["event"] == "park" and r.get("until") else None if r["event"] in ("answer", "close", "drop") else p
    began = p and p.get("since", p["at"])
    return began if p and still_to_come(repo, p["until"]) else iso(now())


def lasts(began):
    return now() - timedelta(days=WAIT_DAYS) < parse_iso(began) <= now()


def until_facts(repo, a, kind, number, began):
    """What about the item would make it due again, or None when it may not wait for this."""
    m = UNTIL.fullmatch(a.until)
    if not m or a.needs != "later" or not (kind == "idea" or UNTIL.fullmatch(a.item)) or a.until == a.item or repo.upstream \
            or not lasts(began) or not still_to_come(repo, a.until) or m[1] and m[1] > iso(parse_iso(began) + timedelta(days=WAIT_DAYS))[:10]:
        return None
    pr, facts = wait_facts(repo, number) if kind == "pr" else (None, [])
    return None if pr and (pr["state"] != "OPEN" or canonical(pr["author"]) == repo.login or pr["updatedAt"] != a.updated) else facts


def waiting(repo, rows, main=None):
    """The parked items that nothing can move yet, for every listing. Whatever changed or cannot be read is due now."""
    out, held = set(), {k: p for k, p in parked(rows).items() if p.get("until") and k.startswith(("idea:", "pr:"))}
    if not held or repo.upstream:
        return out
    if main is None:
        load_policy(repo)
        main = checks_at(repo, repo.tip())[0]
    for item, p in held.items():
        try:
            if main in ("green", "not-run") and p["needs"] == "later" and not owner_question(rows, item) \
                    and lasts(p["at"]) and lasts(p.get("since", p["at"])) and still_to_come(repo, p["until"]) \
                    and (item.startswith("idea:") or wait_facts(repo, item[3:])[1] == p["facts"]):
                out.add(item)
        except (Failure, KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


def cmd_observe(a, repo):
    policy, rows = load_policy(repo), ledger(repo)
    if repo.upstream:
        return upstream.observe(sys.modules[__name__], repo, policy, rows)
    state, failing, _ = checks_at(repo, repo.tip())
    prs = gh_json("pr", "list", "-R", repo.name, "--state", "open", "--limit", "200", "--json",
                  "number,title,author,isDraft,headRefOid,headRefName,headRepositoryOwner,maintainerCanModify,baseRefName,isCrossRepository,updatedAt,mergeStateStatus,labels")
    issues = gh_json("issue", "list", "-R", repo.name, "--state", "open", "--limit", "200", "--json",
                     "number,title,author,updatedAt,labels")
    park, waits = parked(rows), waiting(repo, rows, state)

    def is_parked(item, updated):
        p = park.get(item)
        # Checks that have not finished, or never started, show nothing about whether main changed, and
        # finishing green is no news. Red is, and so is green where checks could not start.
        same = p and (p.get("main") == state or state in ("unknown", "not-run")
                      or p.get("main") == "unknown" and state == "green")
        return bool(p and p.get("needs") != "later" and p.get("updated") == updated and same
                    and parse_iso(p["at"]) > now() - timedelta(days=PARK_DAYS))

    for p in prs:
        p["parked"] = is_parked(f"pr:{p['number']}", p["updatedAt"])
        if f"pr:{p['number']}" in waits:
            # Both words mean skip it; one without the other reads as a fault.
            p["parked"] = p["waiting"] = True
        p["job"] = next((r["job"] for r in reversed(adopted(rows, p["number"]))), None)
        try:
            p["handling"], error = handling(repo, policy, rows, p), None
        except (Failure, KeyError, TypeError, ValueError) as e:
            p["handling"], error = "diff-only", str(e)
        p["author"] = canonical(p["author"])
        if error:
            p["error"] = error
    for i in issues:
        i["author"], i["parked"] = canonical(i["author"]), is_parked(f"issue:{i['number']}", i["updatedAt"])
    return emit({"repo": repo.name, "default_branch": repo.default, "landing_branch": repo.onto, "tip": repo.tip(), "main": state,
                 "main_failing": failing, "looked": looked_at(repo, rows), "prs": prs, "issues": issues, "unfinished_jobs": unfinished(rows),
                 "parked_other": [{**r, "waiting": True} if k in waits else r for k, r in park.items() if not k.startswith(("pr:", "issue:"))],
                 "truncated": len(prs) >= 200 or len(issues) >= 200})


def handling(repo, policy, rows, p):
    trust, who, adoption = author_facts(repo, policy, rows, p)
    if trust == "own":
        return "own"
    if trust == "own-unrecorded":
        return "own-moved" if p["job"] else "diff-only"
    if trust == "unlisted":
        return "diff-only"
    repo.fetch_pr(p["number"], p["headRefOid"])
    motion = motion_of(None, diff_facts(repo, repo.tip(), p["headRefOid"], policy))
    level = level_for(policy, motion, who, landed_count(repo, rows, motion))
    if LEVELS.index(level) < LEVELS.index("babysit"):
        return "diff-only"
    return "land" if trust == "trusted" and level == "merge" and not ONTO else "babysit"


def unfinished(rows):
    """Recent PR jobs whose PR was never recorded, such as after a crash."""
    done = {r["job"] for r in rows if r["event"] in ("adopt", "job-end")}
    recent = now() - timedelta(days=1)
    return [r for r in rows if r["event"] == "job" and r.get("opens_pr") and r["job"] not in done
            and parse_iso(r["at"]) > recent]


def open_own_prs(repo, rows):
    numbers = {r["pr"] for r in rows if r["event"] == "adopt" and r.get("pr")}
    live = gh_json("pr", "list", "-R", repo.name, "--state", "open", "--author", "@me", "--limit", "200", "--json", "number,author")
    if len(live) >= 200:
        raise Failure("too many open PRs to count")
    return [p["number"] for p in live if p["number"] in numbers and canonical(p["author"]) == repo.login]


def target_of(origin):
    """What a job works on, as the ledger names it: the parked idea it takes up. Work the run found itself has no name until it is parked."""
    return origin if origin.startswith("idea:") else None


def follow_ups(rows, motion, target):
    """The jobs of this motion that took the target up one after another, the latest last. The owner's answer on it starts the count again."""
    chain = []
    for r in rows:
        if r["event"] == "job" and r.get("motion") == motion:
            chain = chain + [r] if target_of(r.get("origin") or "") == target else []
        elif r["event"] == "answer" and r.get("item") == target:
            chain = []
    return chain


def untried_ideas(repo, rows, target, main):
    """Other ideas the run parked for itself that no job has ever taken up and that one could take up now."""
    taken = {r.get("origin") for r in rows if r["event"] == "job"}
    waits = waiting(repo, rows, main)
    return sorted(k for k in parked(rows) if k.startswith("idea:") and k not in taken | waits | {target} and not was_owners(rows, k))


def park_followed(repo, rows, main, target, jobs, untried):
    """Inside locked(): the refused idea is parked again with what its jobs learned, once for each account of them."""
    began = next(n for n, r in enumerate(rows) if r["event"] == "job" and r["job"] == jobs[0])
    learned = []
    current_parks = park_lookup(rows)
    for j in jobs:
        became = outcome_of(rows, j, current_parks)
        learned.append(f"{job_of(rows, j)['what']}: {became['outcome']}" + (f" ({became['why']})" if became.get("why") else ""))
    # What the run wrote down when it parked the idea between those jobs, and not an earlier refusal's account of them.
    learned += [r["tried"] for r in rows[began:] if r["event"] == "park" and r["item"] == target and r.get("tried") and "jobs" not in r]
    tried = "; ".join(learned)
    last = next((r for r in reversed(rows) if r.get("item") == target), None)
    if last and last["event"] == "park" and (last.get("jobs"), last.get("tried")) == (jobs, tried):
        return
    # Every listing shows an item's latest row, so this one carries what the run said of the idea when it parked it.
    parked_row = next(r for r in reversed(rows) if r["event"] == "park" and r["item"] == target)
    said = parked_row.get("parked_as") or {k: parked_row.get(k) for k in ("why", "recommend", "tried")}
    append(repo, "park", item=target, updated=None, main=main, tip=repo.tip(), why="follow-up-limit",
           recommend=f"take up {', '.join(untried)} first; {len(jobs)} jobs in a row have taken this one up",
           needs="later", tried=tried, instruction=None, jobs=jobs, parked_as=said)


def job_denials(a, repo, policy, rows, origin, state):
    """Every (reasons, facts) against this job now, in the order `job` asks. It records nothing, but none means yes only inside locked()."""
    given = allowance(repo) or {}
    if given.get("work") is not None and a.kind not in given["work"]:
        yield ["allowance-other-work"], allowance_facts(repo, rows)
    full, _ = place_reasons(repo, rows, a.motion)
    if "machine-busy" in full:
        yield ["machine-busy"], {}
    if origin.startswith("idea:") and not any(r["event"] == "park" and r["item"] == origin for r in rows):
        yield ["origin-unknown"], {}
    if origin.startswith("idea:") and owner_question(rows, origin):
        yield ["owner-decides"], {}
    if origin not in ("internal", "external") and any(r["origin"] == origin for r in unfinished(rows)):
        yield ["job-unfinished"], {}
    target = target_of(origin)
    if a.motion in DECIDES and target:
        chain = follow_ups(rows, a.motion, target)
        others = untried_ideas(repo, rows, target, state) if len(chain) >= FOLLOW_UPS else []
        if others:
            yield ["follow-up-limit"], {"target": target, "jobs": [r["job"] for r in chain], "untried": others}
    if jobs_left(policy, rows) == 0:
        yield ["hourly-cap"], {}
    reasons = upstream.job_reasons(sys.modules[__name__], repo, policy, rows, a) if repo.upstream else []
    if reasons:
        yield reasons, {}
    full = [x for x in full if x != "machine-busy"]
    if full:
        yield full, {"going": going_now(rows)} if full == ["jobs-at-once"] else allowance_facts(repo, rows)
    # With CI ignored the checks here say whether main is broken, and a repair gets no exception from them.
    local = policy["autonomous_landing"] == "direct" and policy["autonomous_ci"] == "ignored"
    if a.motion == "main-red" and state != "red" and not local and not fails_here(repo, rows):
        yield ["main-not-red"], {}
    if a.opens_pr:
        if level_for(policy, a.motion, repo.login, landed_count(repo, rows, a.motion)) == "report":
            yield ["level-report"], {}
        live = open_own_prs(repo, rows)
        # What waits for a person cannot be finished here, so it leaves its place to other work, up to as many again.
        waiting = {i for i, r in parked(rows).items() if r.get("needs") != "later"}
        movable = [n for n in live if f"pr:{n}" not in waiting]
        cap, begun = policy["autonomous_open_pr_cap"], len(unfinished(rows))
        if len(movable) + begun >= cap or len(live) + begun >= 2 * cap:
            repairs = [r for r in rows if r["event"] == "adopt" and r.get("pr") in live
                       and (job_of(rows, r["job"]) or {}).get("motion") == "main-red"]
            repairs += [r for r in unfinished(rows) if r["motion"] == "main-red"]
            if a.motion != "main-red" or repairs:
                yield ["open-pr-cap"], {}


def fails_here(repo, rows):
    """The saved checks, last run on this very tip, failed. Hosted checks can be older than what broke it."""
    last = next((r for r in reversed(rows) if r["event"] == "main-check"), None)
    return bool(last and last["tip"] == repo.tip() and not last["ok"] and last.get("checks") == checks_id(repo.policy) and parse_iso(last["at"]) > now() - timedelta(days=1))


def lasting(against, otherwise):
    """The first that waiting for a place does not lift (not in PASSING): it would refuse the job anyway."""
    return next((x for x in against if not set(x[0]) <= PASSING), otherwise)


def start_job(a, repo):
    """(reasons, facts): the job when nothing is against it, recorded under the lock that the last check was made in."""
    policy = load_policy(repo)
    if not policy["active"]:
        return [policy["reason"]], {}
    if a.motion not in policy["autonomous_motions"]:
        return ["motion-off"], {}
    if policy.get("contract"):
        listed = {k: w["motion"] for k, w in policy["contract"]["work"].items()}
        if a.kind is None:
            return ["kind-missing"], {"listed": listed}
        if listed.get(a.kind) != a.motion:
            return ["not-listed"], {"listed": listed}
        if contract.audience(policy["contract"], a.kind, repo.login, True) is None:
            return ["not-open-to-author"], {"listed": listed}
    refused = gap_denial(a, repo, policy)
    if refused:
        return refused
    if a.motion in ORIGIN_REQUIRED and (not a.origin or a.motion == "bugs" and (a.origin == "internal" or a.origin.startswith("idea:")) and not repo.upstream):
        return ["origin-missing"], {}
    if a.motion in DECIDES and not DECISION.match(a.decision or ""):
        return ["decision-missing"], {"form": DECISION_FORM}
    origin = a.origin or "internal"
    trusted = origin_trusted(repo, policy, origin)
    state, _, _ = checks_at(repo, repo.tip())
    if not a.wait and machine_busy() and a.motion != "main-red":
        # Asked before the lease, so asking again and again does not keep it. Refused whatever this reads: only the reason can differ.
        busy = ["machine-busy"], {}
        try:
            # The follow-up limit parks its idea, so it is told under the lock, where that can be recorded.
            return lasting((x for x in job_denials(a, repo, policy, ledger(repo), origin, state) if x[0] != ["follow-up-limit"]), busy)
        except UNREADABLE:
            return busy
    with locked(repo):
        require_lease(repo, a.token)
        rows = ledger(repo)
        against = job_denials(a, repo, policy, rows, origin, state)
        first = next(against, None)
        if first and a.wait and set(first[0]) <= PASSING:
            # Nobody waits for a place that what comes later would refuse anyway.
            first = lasting(against, first)
        if first:
            if first[0] == ["follow-up-limit"]:
                park_followed(repo, rows, state, **first[1])
            return first
        job = secrets.token_hex(6)
        append(repo, "job", job=job, motion=a.motion, origin=origin, origin_trusted=trusted,
               red_tip=repo.tip() if a.motion == "main-red" else None, what=a.what,
               opens_pr=a.opens_pr, **({"kind": a.kind} if a.kind else {}), **({"decision": a.decision} if a.decision else {}),
               **({"gap": a.gap} if a.gap else {}))
    return [], {"job": job, "motion": a.motion, "origin_trusted": trusted}


def cmd_job(a, repo):
    if not 0 <= a.wait <= MACHINE_WAIT:
        return deny("wait-invalid")
    end = now() + timedelta(seconds=a.wait)
    while True:
        reasons, facts = start_job(a, repo)
        if not reasons:
            return emit(facts)
        if not set(reasons) <= PASSING or now() >= end:
            return deny(*reasons, **facts)
        # Looked at without the lock. Trying again renews the lease and notices what no longer allows the job.
        again = min(end, now() + timedelta(seconds=300))
        while True:
            time.sleep(min(15, max(1, (end - now()).total_seconds())))
            if now() >= again or not set(place_reasons(repo, ledger(repo), a.motion)[0]) & PASSING:
                break
        repo, why = open_repo(a)
        if why:
            return deny(*why)


def cmd_looked(a, repo):
    """This motion was looked at on this tip and held nothing to do, so the next run need not read it all again."""
    with locked(repo):
        require_lease(repo, a.token)
        append(repo, "looked", motion=a.motion, tip=repo.tip(), what=a.what)
    return emit({"looked": a.motion, "tip": repo.tip()})


def looked_at(repo, rows):
    out = {}
    for r in rows:
        if r["event"] == "looked" and r["tip"] == repo.tip() and parse_iso(r["at"]) > now() - timedelta(days=PARK_DAYS):
            out[r["motion"]] = {"at": r["at"], "what": r["what"]}
    return out


def cmd_job_end(a, repo):
    """A job that will produce no PR stops counting toward the open PR cap."""
    with locked(repo):
        require_lease(repo, a.token)
        append(repo, "job-end", job=a.job, why=a.why)
    return emit({"ended": a.job})


def cmd_worker(a, repo):
    """A worker on work already in flight, such as a fix or babysitting, takes a place like a job."""
    with locked(repo):
        require_lease(repo, a.token)
        rows = ledger(repo)
        reasons = allowance_reasons(repo, rows)
        if reasons:
            return deny_allowance(repo, rows, reasons)
        worker = secrets.token_hex(6)
        append(repo, "worker", worker=worker, what=a.what)
    return emit({"worker": worker})


def cmd_worker_end(a, repo):
    with locked(repo):
        require_lease(repo, a.token)
        append(repo, "worker-end", worker=a.worker)
    return emit({"ended": a.worker})


def local_commits_own(repo, sha, beside=(), base=None):
    """A local commit on top of the tip, or of an earlier one, made by this account and published by nobody."""
    base = base or repo.tip()
    if not known_revision(sha) or not is_ancestor(base, sha) or sha == base:
        return False
    me = jj("config", "get", "user.email").strip().lower()
    lines = jj("log", "--no-graph", "-r", commit_range(base, sha, beside), "-T",
               r'commit_id ++ "\0" ++ author.email() ++ "\0" ++ committer.email() ++ "\0"').lower().split("\0")
    commits = [list(fields) for fields in zip(lines[::3], lines[1::3], lines[2::3])]
    if not me or not commits or any(c[1:] != [me, me] for c in commits):
        return False
    return all(unpublished(repo, c[0]) for c in commits)


def tended(repo, sha, job):
    """Published commits that work on an own PR may sit on. Only in upstream mode, where nothing is pushed to it."""
    return upstream.beside(sys.modules[__name__], repo, sha) if repo.upstream and job and job["motion"] == "tend" else ()


def unpublished(repo, sha):
    """GitHub says it has never seen this commit. Any other answer is a no."""
    result = gh_result("api", f"repos/{repo.name}/commits/{sha}", cwd=repo.root)
    return (result.returncode != 0
            and re.search(r"HTTP (404|422)|No commit found", result.stdout + result.stderr) is not None)


def cmd_adopt(a, repo):
    """Record exactly what a worker produced for a job."""
    if a.sha:
        if not SHA.match(a.sha):
            return deny("sha-invalid")
        if not local_commits_own(repo, a.sha, tended(repo, a.sha, job_of(ledger(repo), a.job))):
            return deny("author-not-trusted")
        job = job_of(ledger(repo), a.job)
        if repo.upstream and job and job["motion"] == "tend":
            why = upstream.message_reasons(sys.modules[__name__], repo.tip(), a.sha, None, tended(repo, a.sha, job))
            if why:
                return deny(*why)
        # Nobody else can have a commit that was never published, so what holds it now is this job's.
        what = {"sha": a.sha, "head": a.sha, **holders(a.sha, repo.tip())}
    else:
        pr = pr_view(repo, a.pr)
        for _ in range(5):
            if pr["headRefOid"] == a.head or os.environ.get("AFG_NO_WAIT"):
                break
            # GitHub can lag a push by a few seconds.
            time.sleep(3)
            pr = pr_view(repo, a.pr)
        if pr["headRefOid"] != a.head:
            return deny("head-moved")
        if canonical(pr["author"]) != repo.login or pr["isCrossRepository"]:
            return deny("author-not-trusted")
        commits = gh_list(repo.name, "pulls", a.pr, "commits")
        if not commits or len(commits) >= 250 or commits[-1].get("sha") != a.head:
            return deny("head-moved")
        who = {canonical(c.get("author") or {}) for c in commits}
        if who != {repo.login}:
            return deny("commit-not-attributed", authors=sorted(who))
        what = {"pr": a.pr, "head": a.head}
    with locked(repo):
        require_lease(repo, a.token)
        rows = ledger(repo)
        job = job_of(rows, a.job)
        if not job:
            return deny("job-missing")
        mine = [r for r in rows if r["event"] == "adopt" and r["job"] == a.job]
        callees = CALLEES.get(job["motion"], ["lfg"])
        named = {f"{plugin}:{c}": c for plugin in ("rocketclaw", upstream.LEGACY_BRAND) for c in callees}
        via = sorted({named.get(v, v) for v in a.via})
        if not mine and not set(via) & set(callees):
            # Asked once per job: a later head is a fix or a rebase of the same work.
            return deny("callee-missing", callees=callees)
        if any(r["event"] == "adopt" and (r.get("pr") or r.get("sha")) == (what.get("pr") or what.get("sha")) and (job_of(rows, r["job"]) or {}).get("kind") not in (None, job.get("kind")) for r in rows):
            # The same work does not become another kind because its terms are easier.
            return deny("kind-changed")
        if any(r.get("pr") != what.get("pr") for r in mine) or job_landed(rows, a.job):
            return deny("job-already-used")
        if a.sha and any(r["event"] == "adopt" and r.get("sha") == a.sha and r["job"] != a.job for r in rows):
            return deny("commit-already-used")
        append(repo, "adopt", job=a.job, via=via, **what)
        note_worktrees(repo)
    return emit({"job": a.job, **what})


def subject_of(a, repo, policy, rows):
    """(subject, head, why not) for a PR or a direct-landing commit."""
    if a.pr is not None:
        pr = pr_view(repo, a.pr)
        trust, _, _ = author_facts(repo, policy, rows, pr)
        repo.fetch_pr(a.pr, pr["headRefOid"])
        return f"pr:{a.pr}", pr["headRefOid"], [] if trust in ("own", "trusted") else ["author-not-trusted"]
    if not SHA.match(a.sha or ""):
        return None, None, ["sha-invalid"]
    recorded = next((r for r in rows if r["event"] == "adopt" and r.get("sha") == a.sha), None)
    if not recorded and local_commits_own(repo, a.sha):
        return None, None, ["not-adopted"]
    if not recorded or not local_commits_own(repo, a.sha, tended(repo, a.sha, job_of(rows, recorded["job"]))):
        # Refused either way. Its own work on a tip that has since moved is not a question of whose it is.
        return None, None, ["base-moved" if recorded and not repo.upstream and on_earlier_tip(repo, a.sha) else "author-not-trusted"]
    return f"direct:{a.sha}", a.sha, []


def on_earlier_tip(repo, sha):
    """Whether this is an own commit on a point of the default branch that its tip has moved past."""
    tip = repo.tip()
    if not known_revision(sha) or is_ancestor(tip, sha):
        return False
    return local_commits_own(repo, sha, base=merge_base(tip, sha))


def job_for_subject(a, rows):
    if a.pr is not None:
        found = adopted(rows, a.pr)
        return job_of(rows, found[-1]["job"]) if found else None
    row = next((r for r in reversed(rows) if r["event"] == "adopt" and r.get("sha") == a.sha), None)
    return job_of(rows, row["job"]) if row else None


def is_own(a, repo, policy, rows):
    return a.pr is None or author_facts(repo, policy, rows, pr_view(repo, a.pr))[0] == "own"


def local_temp_dir(prefix):
    """Allocate scratch under the current workspace; an invalid root never falls back to OS temp."""
    parent = os.path.join(workspace_root(), ".tmp")
    if os.path.islink(parent):
        raise Failure(f"scratch path is a symlink: {parent}")
    os.makedirs(parent, mode=0o700, exist_ok=True)
    return tempfile.mkdtemp(prefix=prefix, dir=parent)


def scrubbed_env(tmp):
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|API_?KEY|^GH_|^GITHUB_|^SSH_|^GIT_|^JJ_", k, re.I)
           # Nor anything that could point a test at a service in use or at its environment.
           and not re.search(r"DATABASE|REDIS|MONGO|(^|_)(DB|DSN)(_|$)|^PG[A-Z]+$|^MYSQL_|^(RAILS|RACK|NODE|APP)_ENV$|_(URL|URI)$", k, re.I)}
    subtmp = os.path.join(tmp, "t")
    os.makedirs(subtmp, exist_ok=True)
    env.update(TMPDIR=subtmp, TMP=subtmp, TEMP=subtmp, GH_CONFIG_DIR=os.path.join(tmp, "no-gh"), GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true",
               GIT_SSH_COMMAND="false", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", CI="1")
    return env


def workspace_registrations(cwd):
    fields = jj("workspace", "list", "-T", r'name ++ "\0" ++ root ++ "\0"', cwd=cwd).split("\0")
    return list(zip(fields[::2], fields[1::2]))


def check_tree_identity(repo, tree):
    name = os.path.basename(tree)
    registrations = workspace_registrations(repo.root)
    if ([pair for pair in registrations if name == pair[0] or tree == pair[1]] != [(name, tree)]
            or os.path.realpath(tree) != tree or workspace_root(tree) != tree
            or tree in (repo.main, repo.root)):
        raise Failure(f"cannot verify run-owned check workspace: {tree}")
    colocation = jj("git", "colocation", "status", cwd=tree)
    if f"Workspace '{name}' is currently colocated with Git." not in colocation.splitlines():
        raise Failure(f"check workspace is not colocated: {tree}")


def snapshot_check_tree(tree):
    if workspace_root(tree) != tree:
        raise Failure(f"check workspace moved: {tree}")
    # Checks can generate untracked files; retirement inspects those separately.
    result = run(["jj", "--color=never", "--no-pager", '--config=snapshot.auto-track="none()"', "status"],
                 cwd=tree, env=jj_env())
    if result.returncode:
        raise Failure(f"cannot inspect check workspace: {result.stderr.strip()}")
    revisions = revision_ids("@", tree)
    if len(revisions) != 1:
        raise Failure(f"cannot resolve check workspace commit: {tree}")
    return exact_revision(revisions[0], tree)


def still_at(tree, head):
    revision = snapshot_check_tree(tree)
    return commit_parents(revision, tree) == [head] and not diff_entries(head, revision, tree)


def add_check_tree(repo, tmp, head):
    tree = os.path.join(tmp, "afg-check-" + secrets.token_hex(12))
    jj('--config=snapshot.auto-track="none()"', "workspace", "add", "--colocate", "--sparse-patterns", "full",
       "--name", os.path.basename(tree), "-r", exact_revision(head, repo.root), tree,
       cwd=repo.root, update_working_copy=True)
    check_tree_identity(repo, tree)
    if not still_at(tree, head):
        raise Failure(f"check workspace does not match {head}: {tree}")
    return tree


def finish_check_tree(repo, tmp, trees, *, preserve=False):
    """Retire only verified disposable check workspaces; leave evidence on uncertainty."""
    if preserve or sys.exc_info()[0] is not None:
        print(f"check scratch retained at {tmp}", file=sys.stderr)
        return
    try:
        if os.path.realpath(tmp) != tmp or os.path.dirname(tmp) != os.path.join(repo.root, ".tmp"):
            raise Failure(f"cannot verify check scratch ownership: {tmp}")
        for tree, expected in trees.items():
            if os.path.dirname(tree) != tmp or not re.fullmatch(r"afg-check-[0-9a-f]{24}", os.path.basename(tree)):
                raise Failure(f"cannot verify check workspace ownership: {tree}")
            check_tree_identity(repo, tree)
            ensure_tree_idle(tree)
            at = snapshot_check_tree(tree)
            if at != expected and not still_at(tree, expected):
                raise Failure(f"check workspace changed: {tree}")
            modes = tree_modes(at, cwd=tree)
            directories = {parent for path in modes for parent in tree_ancestors(path)}
            for directory, subdirs, files in os.walk(tree, onerror=raise_walk_error):
                if directory == tree:
                    subdirs[:] = [name for name in subdirs if name != ".jj"]
                    files = [name for name in files if name != ".git"]
                for name in subdirs + files:
                    path = os.path.relpath(os.path.join(directory, name), tree)
                    if path not in modes and path not in directories:
                        raise Failure(f"check workspace contains extra evidence or artifacts: {tree}/{path}")
            name = os.path.basename(tree)
            jj('--config=snapshot.auto-track="none()"', "workspace", "remove", name,
               cwd=repo.root, update_working_copy=True)
            if os.path.lexists(tree) or any(n == name or p == tree for n, p in workspace_registrations(repo.root)):
                raise Failure(f"cleanup unverified: {tree}")
        temporary = os.path.join(tmp, "t")
        if os.path.isdir(temporary) and not os.listdir(temporary):
            os.rmdir(temporary)
        if os.listdir(tmp):
            print(f"check evidence retained at {tmp}", file=sys.stderr)
        else:
            os.rmdir(tmp)
    except (Failure, OSError) as error:
        print(f"check scratch retained at {tmp}: {error}", file=sys.stderr)


def tree_ancestors(path):
    parent = os.path.dirname(path)
    while parent:
        yield parent
        parent = os.path.dirname(parent)


def raise_walk_error(error):
    raise error


def ensure_tree_idle(tree):
    """Leave a workspace in use by a shell or any process still running there."""
    if os.path.commonpath((os.getcwd(), tree)) == tree:
        raise Failure(f"cleanup is running in the check workspace: {tree}")
    if not os.path.isdir("/proc/self"):
        return
    with os.scandir("/proc") as processes:
        for process in processes:
            if not process.name.isdigit():
                continue
            try:
                cwd = os.readlink(os.path.join(process.path, "cwd"))
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            if os.path.isabs(cwd) and os.path.commonpath((cwd, tree)) == tree:
                raise Failure(f"process {process.name} is still using {tree}")


PATCH_HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?\n?$")
PATCH_INDEX = re.compile(r"index [0-9a-f]+\.\.[0-9a-f]+(?: 100(?:644|755))?\n?")
PATCH_SIMILARITY = re.compile(r"(?:dis)?similarity index \d+%\n?")


def probe_path(name, prefix=""):
    name = name.removesuffix("\n")
    if name.startswith('"') and name.endswith('"'):
        escapes = {"\\": 92, '"': 34, "a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13}
        unquoted = bytearray()
        for part in re.findall(r"\\[0-7]{3}|\\.|[^\\]", name[1:-1], re.S):
            if len(part) == 4 and part.startswith("\\"):
                unquoted.append(int(part[1:], 8))
            elif part.startswith("\\"):
                if part[1:] not in escapes:
                    raise Failure("invalid quoted probe path")
                unquoted.append(escapes[part[1:]])
            else:
                unquoted.extend(part.encode("utf-8"))
        name = unquoted.decode("utf-8", "surrogateescape")
    if name == "/dev/null":
        return None
    if not name.startswith(prefix) or any(c in name for c in "\t\r\0\\"):
        raise Failure("unsupported probe path")
    name = name[len(prefix):]
    if any(part.lower() in ("", ".", "..", ".git", ".jj") for part in name.split("/")):
        raise Failure("invalid probe path")
    return name


def probe_header_paths(header):
    if header and header.startswith('"'):
        quoted = re.match(r'("(?:\\.|[^"\\])*") (.+)\n?$', header)
        if quoted:
            return probe_path(quoted[1], "a/"), probe_path(quoted[2], "b/")
    if header:
        a, sep, b = header.rpartition(" b/")
        if sep:
            old, new = probe_path(a, "a/"), probe_path(b, "")
            if old == new:
                return old, new
    raise Failure("cannot identify probe paths without unified file headers")


def apply_probe(tree, probe, head):
    """Apply exact unified hunks to regular files, with no offsets or fuzzy matching."""
    patch = lf_lines(probe)
    changes = {}
    i = 0
    while i < len(patch):
        header, metadata = None, {}
        if patch[i].startswith("diff --git "):
            header = patch[i][len("diff --git "):]
            i += 1
            while i < len(patch):
                current = patch[i]
                meta = re.fullmatch(r"(old mode|new mode|new file mode|deleted file mode|rename from|rename to|copy from|copy to) (.+)\n?", current)
                if meta:
                    if meta[1] in metadata:
                        raise Failure("duplicate probe metadata")
                    metadata[meta[1]] = meta[2]
                elif not PATCH_INDEX.fullmatch(current) and not PATCH_SIMILARITY.fullmatch(current):
                    break
                i += 1
        if i + 1 < len(patch) and patch[i].startswith("--- ") and patch[i + 1].startswith("+++ "):
            old, new = probe_path(patch[i][4:], "a/"), probe_path(patch[i + 1][4:], "b/")
            i += 2
        elif "rename from" in metadata or "copy from" in metadata:
            kind = "rename" if "rename from" in metadata else "copy"
            old, new = probe_path(metadata[kind + " from"]), probe_path(metadata.get(kind + " to", ""))
        else:
            old, new = probe_header_paths(header)
            if "new file mode" in metadata:
                old = None
            if "deleted file mode" in metadata:
                new = None
        if not old and not new:
            raise Failure("probe patch section has no file")
        paths = {path for path in (old, new) if path is not None}
        for path in paths:
            local = os.path.join(tree, path)
            if path in changes or os.path.realpath(local) != local:
                raise Failure("duplicate or linked probe path")
        modes = tree_modes(head, *paths, cwd=tree)
        mode = modes.get(old)
        if (old and mode not in ("100644", "100755")) or (new and new != old and new in modes):
            raise Failure("probe path has an incompatible mode")
        if new and new != old and os.path.lexists(os.path.join(tree, new)):
            raise Failure("probe would overwrite an existing file")
        if any(metadata.get(field, mode) != mode for field in ("old mode", "deleted file mode")):
            raise Failure("probe original mode does not match")
        target_mode = metadata.get("new file mode", metadata.get("new mode", mode or "100644"))
        if target_mode not in ("100644", "100755") or (target_mode == "100755" and mode != "100755"):
            raise Failure("probe introduces a non-regular or executable file")
        copying = bool(old and new and old != new and "copy from" in metadata)
        moving = bool(old and new and old != new and "rename from" in metadata)
        if old and new and old != new:
            kind = "copy" if copying else "rename"
            if (not (copying or moving) or probe_path(metadata.get(kind + " from", "")) != old
                    or probe_path(metadata.get(kind + " to", "")) != new):
                raise Failure("probe paths do not match its rename or copy metadata")
        if old:
            with open(os.path.join(tree, old), encoding="utf-8", newline="", errors="surrogateescape") as fh:
                original = lf_lines(fh.read())
        else:
            original = []
        result, offset, hunks = [], 0, 0
        while i < len(patch) and (hunk := PATCH_HUNK.fullmatch(patch[i])):
            old_start, old_count, new_start, new_count = (int(v) if v else 1 for v in hunk.groups())
            at = old_start - bool(old_count)
            if at < offset or at > len(original):
                raise Failure("probe hunk is outside the original file")
            result.extend(original[offset:at])
            if len(result) != new_start - bool(new_count):
                raise Failure("probe hunk has inconsistent output coordinates")
            offset = at
            i += 1
            hunks += 1
            while old_count or new_count:
                if i >= len(patch) or patch[i][:1] not in (" ", "-", "+"):
                    raise Failure("incomplete probe hunk")
                sign, line = patch[i][0], patch[i][1:]
                i += 1
                if i < len(patch) and patch[i].rstrip("\n") == r"\ No newline at end of file":
                    line = line.removesuffix("\n")
                    i += 1
                if sign != "+":
                    old_count -= 1
                    if old_count < 0 or offset >= len(original) or original[offset] != line:
                        raise Failure("probe hunk does not match the original file")
                    offset += 1
                if sign != "-":
                    new_count -= 1
                    if new_count < 0:
                        raise Failure("probe hunk adds too many lines")
                    result.append(line)
        result.extend(original[offset:])
        if (not hunks and not metadata) or (not new and result):
            raise Failure("probe has no applicable hunks or an incomplete deletion")
        if old and old != new and not copying:
            changes[old] = None
        if new:
            changes[new] = ("".join(result), target_mode)
    if not changes:
        raise Failure("probe patch is empty")
    for name, change in changes.items():
        path = os.path.join(tree, name)
        if change is None:
            os.unlink(path)
        else:
            content, mode = change
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="", errors="surrogateescape") as fh:
                fh.write(content)
            os.chmod(path, 0o755 if mode == "100755" else 0o644)
    return set(changes)


def lf_lines(text):
    parts = text.split("\n")
    return [line + "\n" for line in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def kill_group(proc):
    """End whatever the command left running."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    proc.wait()


def cmd_test(a, repo):
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    rows, base = ledger(repo), repo.tip()
    subject, head, why = subject_of(a, repo, policy, rows)
    if why:
        return deny(*why)
    facts = diff_facts(repo, base, head, policy)
    stopped = stops(policy, facts, is_own(a, repo, policy, rows))
    if stopped:
        # Code that could rewrite its own judge is not run unattended.
        return deny("hard-limit", hard_limits=stopped)
    if a.pr is not None:
        pr = pr_view(repo, a.pr)
        if handling(repo, policy, rows, {**pr, "job": None}) == "diff-only" or pr["headRefOid"] != head:
            return deny("level-below-babysit")
    named = job_for_subject(a, rows)
    motion = motion_of(named, facts)
    commands = applying_checks(policy, facts["names"]) + contract_runs(policy, kinds_of(policy, named, motion))
    if not commands:
        return deny("no-check-applies")
    if a.dry_run:
        shape = [shape_reason(policy, base, head)] if a.sha and policy["autonomous_landing"] == "direct" else []
        return emit({"would_run": commands, "head": head, "base": base, "guards": guards_of(facts),
                     "landing": [r for r in shape if r]})
    with locked(repo):
        require_lease(repo, a.token)
    with machine_turn(repo, a.token, MACHINE_WAIT):
        if repo.tip(fresh=True) != base:
            # Nothing tested on the old tip could land.
            return deny("base-moved", base=base)
        tmp = local_temp_dir("afg-test-")
        log, proc, code = os.path.join(store_dir(repo), f"test-{head[:12]}.log"), None, "interrupted"
        trees = {}
        ran = []
        for sig in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, interrupted)
        try:
            env = scrubbed_env(tmp)
            print(f"log: {log}", file=sys.stderr, flush=True)
            with open(log, "wb") as out:
                deadline = now() + timedelta(seconds=a.timeout)
                first = []
                for attempt in (1, 2):
                    if attempt == 2:
                        calm = min(deadline, now() + timedelta(seconds=600))
                        while not machine_calm() and now() < calm:
                            time.sleep(5)
                        if now() >= deadline:
                            break
                    # Recreate the entire ordered sequence in a fresh workspace.
                    tree = add_check_tree(repo, tmp, head)
                    trees[tree] = head
                    ran = []
                    code, failed_at = 0, None
                    for command in commands:
                        start = out.tell()
                        out.write(f"\n$ {command}  (attempt {attempt})\n".encode())
                        out.flush()
                        proc = subprocess.Popen(command, shell=True, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                                stderr=subprocess.STDOUT, start_new_session=True)
                        try:
                            one = proc.wait(timeout=max(1, (deadline - now()).total_seconds()))
                        except subprocess.TimeoutExpired:
                            one = "timeout"
                        kill_group(proc)
                        proc = None
                        if one != "timeout" and not still_at(tree, head):
                            one = "changed-the-tree"
                        ran.append({"run": command, "exit": one, "attempts": attempt, "load": load_now()})
                        out.seek(0, os.SEEK_END)
                        if one != 0 and code == 0:
                            code, failed_at = one, (start, out.tell())
                        if one in ("timeout", "changed-the-tree"):
                            break
                    if attempt == 1:
                        first = ran
                    if code == 0 or any(r["exit"] in ("timeout", "changed-the-tree") for r in ran):
                        break
                flaky = [r["run"] for original, r in zip(first, ran) if original["exit"] != 0 and r["exit"] == 0]
            tail = ""
            if failed_at:
                start, end = failed_at
                with open(log, "rb") as f:
                    f.seek(max(start, end - 3000))
                    tail = f.read(min(3000, end - start)).decode("utf-8", "replace")
        finally:
            if proc is not None:
                kill_group(proc)
            finish_check_tree(repo, tmp, trees, preserve=code != 0)
    with locked(repo):
        require_lease(repo, a.token)
        append(repo, "receipt", kind="test", subject=subject, head=head, base=base, ok=code == 0, exit=code,
               checks=checks_id(policy), ran=ran, **ran_for(policy, kinds_of(policy, named, motion)))
    return emit({"ok": code == 0, "exit": code, "ran": ran, "log": log, "guards": guards_of(facts), "flaky": flaky, "head": head, "base": base, "tail": tail if code != 0 else ""}, 0 if code == 0 else 1)


def cmd_room(a, repo):
    """Wait until a job could start here. Run in the background, its end wakes whoever waits."""
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    end, beat = now() + timedelta(seconds=a.timeout), now()
    while True:
        rows = ledger(repo)
        reasons, left = place_reasons(repo, rows)
        if not reasons:
            return emit({"room": left})
        if not set(reasons) <= PASSING:
            return deny_allowance(repo, rows, [x for x in reasons if x not in PASSING])
        if now() > end:
            return deny("no-room-yet", going=len(active_work(rows)))
        time.sleep(min(15, max(1, a.timeout)))
        if a.token and (now() - beat).total_seconds() > 300:
            with locked(repo):
                require_lease(repo, a.token)
            beat = now()


def cmd_turn(a, repo):
    """Run one heavy command here, in this machine's turn, without credentials. For a worker's own checks."""
    tmp, proc = local_temp_dir("afg-turn-"), None
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupted)
    try:
        with machine_turn(repo, None, MACHINE_WAIT, a.alone):
            proc = subprocess.Popen(a.run, shell=True, env=scrubbed_env(tmp), stdin=subprocess.DEVNULL, stdout=sys.stderr,
                                    start_new_session=True)
            try:
                code = proc.wait(timeout=a.timeout)
            except subprocess.TimeoutExpired:
                code = "timeout"
    finally:
        if proc is not None:
            kill_group(proc)
        shutil.rmtree(tmp, ignore_errors=True)
    return emit({"ok": code == 0, "exit": code}, 0 if code == 0 else 1)


def cmd_check(a, repo):
    """Run candidate checks on the default branch tip exactly as `test` would. Records nothing, except with --saved."""
    if bool(a.run) == a.saved:
        return deny("run-or-saved")
    if a.saved:
        policy = load_policy(repo)
        if not policy["active"]:
            return deny(policy["reason"])
        if repo.upstream:
            return deny("upstream-refuses")
        a.run = [c["run"] for c in policy["autonomous_checks"]]
        if not a.run:
            return deny("no-check-applies")
        with locked(repo):
            require_lease(repo, a.token)
    head, tmp, proc, ran = repo.tip(), local_temp_dir("afg-check-"), None, []
    trees = {}
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupted)
    try:
        with machine_turn(repo, a.token if a.saved else None, MACHINE_WAIT):
            env = scrubbed_env(tmp)
            tree = add_check_tree(repo, tmp, head)
            trees[tree] = head
            # A recorded failure decides something, so it is tried once more first.
            for index, (command, last) in enumerate((c, n == 1) for c in a.run for n in range(2 if a.saved else 1)):
                if ran and ran[-1]["run"] == command and last:
                    if ran[-1]["exit"] == 0:
                        continue
                    if ran[-1]["exit"] in ("timeout", "changed-the-tree"):
                        continue
                    ran.pop()
                    tree = add_check_tree(repo, tmp, head)
                    trees[tree] = head
                if a.saved:
                    with locked(repo):
                        require_lease(repo, a.token)
                log = os.path.join(tmp, f"log-{index + 1}")
                with open(log, "wb") as out:
                    proc = subprocess.Popen(command, shell=True, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                            stderr=subprocess.STDOUT, start_new_session=True)
                    try:
                        code = proc.wait(timeout=a.timeout)
                    except subprocess.TimeoutExpired:
                        code = "timeout"
                    kill_group(proc)
                    proc = None
                if code != "timeout" and not still_at(tree, head):
                    code = "changed-the-tree"
                with open(log, encoding="utf-8", errors="replace") as f:
                    ran.append({"run": command, "exit": code, "tail": "" if code == 0 else f.read()[-1500:]})
                if code in ("timeout", "changed-the-tree"):
                    break
    finally:
        if proc is not None:
            kill_group(proc)
        finish_check_tree(repo, tmp, trees, preserve=not ran or any(item["exit"] != 0 for item in ran))
    ok = all(x["exit"] == 0 for x in ran)
    if a.saved:
        with locked(repo):
            require_lease(repo, a.token)
            # A check that never finished says nothing about the code.
            if not any(x["exit"] == "timeout" for x in ran):
                append(repo, "main-check", tip=head, ok=ok, checks=checks_id(policy), failed=[x["run"] for x in ran if x["exit"] != 0])
    return emit({"ok": ok, "head": head, "ran": ran}, 0 if ok else 1)


def cmd_review(a, repo):
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    try:
        review = json.load(sys.stdin)
        scope = review["scope"]
        severities = [f.get("severity") for f in review["findings"]]
    except (ValueError, KeyError, TypeError, AttributeError):
        return deny("review-unreadable")
    rows, base = ledger(repo), repo.tip()
    subject, head, why = subject_of(a, repo, policy, rows)
    facts = diff_facts(repo, base, head, policy) if head else None
    if review.get("status") != "complete":
        why.append("review-not-complete")
    if review.get("verdict") != "Ready to merge":
        why.append("review-not-ready")
    if "P0" in severities or "P1" in severities:
        why.append("review-open-findings")
    if scope.get("head_sha") != head:
        why.append("head-moved")
    if facts and (scope.get("base") not in (facts["merge_base"], f"base:{base}", base)
                  or scope.get("files_changed") != facts["files"]):
        why.append("review-scope-mismatch")
    recordable = head is not None and "head-moved" not in why and "author-not-trusted" not in why
    if recordable and not a.dry_run:
        with locked(repo):
            require_lease(repo, a.token)
            append(repo, "receipt", kind="review", subject=subject, head=head, base=base, ok=not why,
                   change=change_of(base, head), **{"from": facts["merge_base"]},
                   run_id=str(review.get("run_id")))
    return deny(*why) if why else emit({"ok": True, "head": head, "base": base})


def cmd_guard(a, repo):
    """Record an independent verdict on one guard file, and prove the check still catches a planted violation."""
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    try:
        v = json.load(sys.stdin)
        said = all(isinstance(v[k], str) and v[k].strip() for k in ("reviewer", "reason", "probe", "expect")) and \
            isinstance(v["narrow"], bool) and isinstance(v["probe_is_real"], bool)
    except (ValueError, KeyError, TypeError):
        said = False
    if not said:
        return deny("guard-unreadable")
    rows, base = ledger(repo), repo.tip()
    subject, head, why = subject_of(a, repo, policy, rows)
    if why:
        return deny(*why)
    facts = diff_facts(repo, base, head, policy)
    if a.file not in guards_of(facts):
        return deny("not-a-guard", guards=guards_of(facts))
    stopped = stops(policy, facts, is_own(a, repo, policy, rows))
    if stopped:
        return deny("hard-limit", hard_limits=stopped)
    if v.get("head_sha") != head:
        return deny("head-moved")
    reasons = [r for k, r in (("narrow", "guard-not-narrow"), ("probe_is_real", "probe-not-real")) if not v[k]]

    def record(*more, **extra):
        why = reasons + list(more)
        with locked(repo):
            require_lease(repo, a.token)
            append(repo, "receipt", kind="guard", subject=subject, head=head, base=base, file=a.file, ok=not why,
                   checks=checks_id(policy), reviewer=v["reviewer"], why=v["reason"], probe=v["probe"],
                   expect=v["expect"], reasons=why)
        return deny(*why, **extra) if why else emit({"ok": True, "file": a.file, **extra})
    if reasons:
        return record()
    if v.get("check") not in applying_checks(policy, facts["names"]):
        return deny("check-unknown", checks=applying_checks(policy, facts["names"]))
    passed = receipt(rows, subject, head, base, "test", checks=checks_id(policy))
    if not passed or not passed["ok"]:
        return deny("test-missing")
    with locked(repo):
        require_lease(repo, a.token)
    log = os.path.join(store_dir(repo), f"test-{head[:12]}.log")
    with open(log, encoding="utf-8", errors="replace") as f:
        # The log also names each command, which is not what it printed.
        if v["expect"] in "\n".join(x for x in f.read().split("\n") if not re.match(r"\$ .*\(attempt \d\)$", x)):
            return record("probe-text-not-new")
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupted)
    tmp, proc = local_temp_dir("afg-guard-"), None
    patch, out_path = (os.path.join(tmp, n) for n in ("patch", "log"))
    missed, trees = [], {}
    preserve = True
    try:
        env = scrubbed_env(tmp)
        tree = add_check_tree(repo, tmp, head)
        trees[tree] = head
        with open(patch, "w", encoding="utf-8", newline="") as f:
            f.write(v["probe"])
        try:
            requested = apply_probe(tree, v["probe"], head)
            additions = [f"root-file:{json.dumps(name, ensure_ascii=False)}" for name in sorted(requested)
                         if os.path.isfile(os.path.join(tree, name)) and name not in tree_modes(head, name, cwd=tree)]
            if additions:
                jj('--config=snapshot.auto-track="none()"', "file", "track", "--include-ignored", "--", *additions,
                   cwd=tree, update_working_copy=True)
        except (Failure, OSError, ValueError) as error:
            return record("probe-does-not-apply", error=str(error))
        probe_head = snapshot_check_tree(tree)
        entries = diff_entries(head, probe_head, tree)
        names = {name for old, new, status, *_ in entries for name in ((new,) if status == "copied" else (old, new))}
        if requested != names:
            return record("probe-does-not-apply", error="actual paths differ from the probe")
        if any(conflict or (new_mode not in ("100644", "000000")
                            and (new_mode != "100755" or old_mode != "100755" or old != new))
               for old, new, _, old_mode, new_mode, conflict in entries):
            return record("probe-changes-a-mode")
        bad = [n for n in sorted(names) if n and (TEST_FILE.search(n.lower()) or n == a.file or judge_hits(policy, [n]) or is_guard(n)
                                          or any(re.search(p, n.lower()) for k, p in HARD_PATHS if k == "judge")
                                          or MANIFEST.search(n.lower()) or LOCKFILE.search(n.lower()))]
        if bad:
            # The violation goes where work goes. Editing a check to fail proves nothing about it.
            return record("probe-touches-a-judge", files=bad)
        with machine_turn(repo, a.token, MACHINE_WAIT), open(out_path, "wb") as out:
            proc = subprocess.Popen(v["check"], shell=True, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = proc.wait(timeout=a.timeout)
            except subprocess.TimeoutExpired:
                code = "timeout"
            kill_group(proc)
            proc = None
        with open(out_path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        if code in (0, "timeout") or v["expect"] not in text:
            missed.append("probe-not-caught")
        if snapshot_check_tree(tree) != probe_head:
            missed.append("probe-changed-the-tree")
        trees[tree] = probe_head
        preserve = bool(missed)
    finally:
        if proc is not None:
            kill_group(proc)
        finish_check_tree(repo, tmp, trees, preserve=preserve)
    return record(*missed, exit=code, tail=text[-3000:])


def interrupted(*_):
    raise Failure("the test run was interrupted")


def cmd_rule(a, repo):
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    if not set(a.rule) <= {rule_id(r) for r in judged(policy)}:
        return deny("rule-unknown")
    rows, base = ledger(repo), repo.tip()
    subject, head, why = subject_of(a, repo, policy, rows)
    if why:
        return deny(*why)
    if a.head != head:
        return deny("head-moved")
    with locked(repo):
        require_lease(repo, a.token)
        for rule in a.rule:
            append(repo, "receipt", kind="rule", subject=subject, head=head, base=base, rule=rule,
                   ok=a.verdict == "pass", why=a.why)
    return emit({"recorded": a.verdict, "head": head})


def cmd_page(a, repo):
    """What the person who decides reads. It lands nothing and counts as no receipt."""
    policy = load_policy(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    shots = []
    for s in a.shot:
        name, sep, path = s.partition("=")
        if not sep or not os.path.isfile(path) or not path.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
            return deny("shot-invalid")
        shots.append((name, "file://" + os.path.realpath(path)))
    p, why = page.build(sys.modules[__name__], repo, policy, ledger(repo), a.pr, a.sha, shots)
    if why:
        return deny(*why)
    result = {k: p[k] for k in ("title", "why_you", "waiting_for", "due", "decider", "undo")}
    if a.inline:
        result["html"] = page.render(p)
    else:
        result["page"] = page.write(sys.modules[__name__], repo, p)
    return emit(result)


def cmd_gate(a, repo):
    reasons, facts = gate(repo, load_policy(repo), ledger(repo), a.pr)
    return deny(*reasons, **facts) if reasons else emit({"allowed": True, **facts})


def cmd_update(a, repo):
    """Bring a PR that is otherwise next to land up to date, voiding its receipts."""
    policy, rows = load_policy(repo), ledger(repo)
    reasons, facts = gate(repo, policy, rows, a.pr)
    remade = {"behind", "checks-unknown", "checks-red", "checks-unrelated", "merge-state-unstable"}
    if {"checks-red", "checks-unknown"} & set(reasons) and "review-required" not in reasons:
        remade.add("merge-state-blocked")
    if facts.get("motion") == "main-red" and checks_at(repo, repo.tip())[0] == "red":
        # The repair is rebound to the new tip once it is up to date.
        remade.add("main-not-green")
    blocking = [r for r in reasons if r not in remade and not r.startswith(("test-", "review-missing", "review-failed", "rule-", "guard-"))]
    if blocking or "behind" not in reasons:
        return deny(*(blocking or ["not-behind"]), **facts)
    if ONTO:
        return deny("target-merge-unpinned", **facts)  # gate says so too; this is the write it protects
    if a.dry_run:
        return emit({"would_update": a.pr, **facts})
    with locked(repo):
        require_lease(repo, a.token)
        gh("api", "-X", "PUT", f"repos/{repo.name}/pulls/{a.pr}/update-branch", "-f", f"expected_head_sha={facts['head']}")
        append(repo, "update", pr=a.pr, head=facts["head"])
    # GitHub moves the head a moment later. Without it the caller reads the PR again, often too early.
    head = None
    for _ in range(1 if os.environ.get("AFG_NO_WAIT") else 15):
        try:
            head = pr_view(repo, a.pr)["headRefOid"]
        except (Failure, KeyError, TypeError):
            # The update is made and recorded. Not seeing its head does not undo that.
            break
        if head != facts["head"]:
            break
        head = None
        if not os.environ.get("AFG_NO_WAIT"):
            time.sleep(1)
    return emit({"updated": a.pr, "was": facts["head"], **({"head": head} if head else {})})


def merge_method(repo, policy):
    if policy["autonomous_merge_method"]:
        return "--" + policy["autonomous_merge_method"]
    d = gh_json("api", f"repos/{repo.name}")
    for flag, key in (("--squash", "allow_squash_merge"), ("--rebase", "allow_rebase_merge"), ("--merge", "allow_merge_commit")):
        if d.get(key):
            return flag
    raise Failure("no readable merge method")


def cmd_land(a, repo):
    policy = load_policy(repo)
    reasons, facts = gate(repo, policy, ledger(repo), a.pr)
    if facts.get("head") and facts["head"] != a.head:
        reasons.append("head-moved")
    if reasons:
        return deny(*reasons, **facts)
    if ONTO:
        return deny("target-merge-unpinned", **facts)  # gate says so too; this is the write it protects
    if a.dry_run:
        return emit({"would_merge": a.pr, **facts})
    method = merge_method(repo, policy)
    with locked(repo):
        require_lease(repo, a.token)
        if repo.tip(fresh=True) != facts["base"]:
            return deny("base-moved", **facts)
        append(repo, "land-intent", pr=a.pr, motion=facts["motion"], head=a.head, base=facts["base"])
        gh("pr", "merge", str(a.pr), "-R", repo.name, method, "--match-head-commit", a.head)
        settle(repo, ledger(repo))
        done = [r for r in ledger(repo) if r["event"] == "land" and r.get("pr") == a.pr and r["head"] == a.head]
    if not done:
        return deny("not-confirmed-merged", **facts)
    return emit({"landed": a.pr, "merge_sha": done[-1]["merge_sha"]})


def shape_reason(policy, base, head):
    """Why these commits cannot be fast-forwarded onto the tip as one, or None."""
    if not is_ancestor(base, head) or head == base:
        return "not-fast-forward"
    if policy["autonomous_merge_method"] == "merge":
        # One commit, joined by a merge that adds nothing of its own.
        parents = commit_parents(head)
        if len(parents) != 2 or parents[0] != base or commit_parents(parents[1]) != [base] \
                or diff_entries(parents[1], head):
            return "not-one-merged-commit"
    elif revision_ids(commit_range(base, head)) != [head]:
        return "not-one-commit"
    return None


def direct_gate(a, repo, policy, rows):
    """(everything that refuses this commit, facts about it)"""
    if not policy["active"]:
        return [policy["reason"]], {}
    subject, head, why = subject_of(argparse.Namespace(pr=None, sha=a.sha), repo, policy, rows)
    if why:
        return why, {}
    job, base, reasons = job_of(rows, a.job), repo.tip(), []
    if policy["autonomous_landing"] != "direct":
        reasons.append("direct-off")
    if not job:
        return [*reasons, "job-missing"], {}
    if not any(r["event"] == "adopt" and r["job"] == a.job and r.get("sha") == head for r in rows):
        reasons.append("job-mismatch")
    if job_landed(rows, a.job):
        reasons.append("job-already-used")
    if {r["job"] for r in rows if r["event"] == "adopt" and r.get("sha") == head} != {a.job}:
        reasons.append("commit-already-used")
    if not job.get("origin_trusted") or not origin_trusted(repo, policy, job["origin"]):
        reasons.append("origin-not-trusted")
    if level_for(policy, job["motion"], repo.login, landed_count(repo, rows, job["motion"])) != "merge":
        reasons.append("level-below-merge")
    branch = gh_json("api", f"repos/{repo.name}/branches/{repo.default}")
    if branch.get("protected") is not False or rules_on_default(repo) != []:
        reasons.append("default-branch-protected")
    shape = shape_reason(policy, base, head)
    if shape:
        reasons.append(shape)
    facts = diff_facts(repo, base, head, policy)
    stopped = stops(policy, facts, True)
    if stopped:
        reasons.append("hard-limit")
    if facts["major"]:
        reasons.append("major-update")
    if policy["autonomous_ci"] in ("required", "if-running"):
        state = checks_at(repo, base)[0]
        if state not in ("green", "not-run") and not (state == "red" and job["motion"] == "main-red" and job.get("red_tip") == base):
            # An unpublished repair has no hosted checks; its test on this tip stands for them.
            reasons.append("main-not-green")
    # With CI ignored the checks here are the gate: the test receipt is for this commit on this tip, which is what the default
    # branch becomes. So a red main neither blocks a tested commit nor excuses an untested one.
    reasons += receipt_reasons(policy, rows, subject, head, base, () if stopped else guards_of(facts), kinds_of(policy, job, job["motion"]))
    said, promised = contract_says(policy, job, job["motion"], repo.login, True)
    reasons += said
    return reasons, {"job": job, "head": head, "base": base, "hard_limits": stopped, "guards": guards_of(facts), **({"promised": promised} if promised else {})}


def publish_direct(repo, base, head, token, motion):
    """Push only the authorized update, using an isolated JJ remote-tracking state."""
    tmp = local_temp_dir("afg-publication-")
    destination = os.path.join(tmp, "repo")
    pin = "afg-publication-" + secrets.token_hex(16)
    root = repo.root
    jj('--config=snapshot.auto-track="none()"', "bookmark", "create", pin,
       "-r", exact_revision(head, root), cwd=root, update_working_copy=True)
    try:
        result = run(["jj", "--no-pager", "--color=never", "git", "clone", "--no-colocate",
                      "--remote", "source", "--branch", f"exact:{pin}", "--", repo.common, destination],
                     cwd=root, env=jj_env(), timeout=600)
        if result.returncode:
            raise Failure(f"cannot prepare direct publication: {result.stderr.strip()}")
        if revision_ids(f"{pin}@source", destination) != [head]:
            raise Failure("isolated publication did not fetch the authorized head")
        jj("git", "remote", "add", "origin", origin_url(root), cwd=destination)
        if remote_branch(repo.default, cwd=destination) != base:
            raise Failure("base moved while preparing direct publication")
        if not is_ancestor(base, head, destination):
            raise Failure("direct publication would not be a fast-forward")
        # JJ checks the fetched remote tip again at push, so concurrent updates
        # to the original working repository cannot change the expected tip.
        jj("bookmark", "track", f"{repo.default}@origin", cwd=destination)
        jj("bookmark", "move", f"exact:{repo.default}", "--from", base, "--to", head, cwd=destination)
        if revision_ids(json.dumps(repo.default), destination) != [head]:
            raise Failure("isolated publication bookmark did not reach the authorized head")
        require_lease(repo, token)
        append(repo, "land-intent", sha=head, motion=motion, head=head, base=base)
        jj("git", "push", "--remote", "exact:origin", "--bookmark", f"exact:{repo.default}", cwd=destination)
    finally:
        if revision_ids(f"present({pin})", root) == [head]:
            jj('--config=snapshot.auto-track="none()"', "bookmark", "delete", f"exact:{pin}",
               cwd=root, update_working_copy=True)
        else:
            print(f"publication bookmark changed; inspect {pin}", file=sys.stderr)
        if sys.exc_info()[0] is None and workspace_root(destination) == destination:
            shutil.rmtree(tmp)
        else:
            print(f"publication scratch retained at {tmp}", file=sys.stderr)


def cmd_direct(a, repo):
    """Fast-forward the default branch to one tested, reviewed commit of its own."""
    reasons, facts = direct_gate(a, repo, load_policy(repo), ledger(repo))
    if reasons:
        return deny(*reasons, **{k: v for k, v in facts.items() if k in ("hard_limits", "guards", "promised")})
    job, head, base = facts["job"], facts["head"], facts["base"]
    if a.dry_run:
        return emit({"would_push": head, "base": base})
    with locked(repo):
        require_lease(repo, a.token)
        if repo.tip(fresh=True) != base:
            return deny("base-moved")
        publish_direct(repo, base, head, a.token, job["motion"])
        settle(repo, ledger(repo))
        if not any(r["event"] == "land" and r.get("merge_sha") == head for r in ledger(repo)):
            return deny("not-confirmed-landed")
    return emit({"landed": head})


def evidence_reasons(repo, item, how, ref):
    kind, _, value = ref.partition(":")
    if how in ("fixed", "replaced") and kind == "commit" and SHA.match(value):
        known = known_revision(value)
        # Closing says the default branch has it, wherever work lands.
        if known and is_ancestor(value, repo.policy_tip()):
            return []
    elif how in ("fixed", "replaced") and kind == "pr" and value.isdigit() and int(value) != item["number"]:
        pr = gh_json("pr", "view", value, "-R", repo.name, "--json", "state,baseRefName")
        if pr["state"] == "MERGED" and pr["baseRefName"] == repo.default:
            return []
    elif how == "duplicate" and kind == "issue" and value.isdigit() and int(value) < item["number"]:
        other = gh_json("api", f"repos/{repo.name}/issues/{value}")
        if other.get("state_reason") not in ("duplicate", "not_planned") and "pull_request" not in other:
            return []
    return ["evidence-unproven"]


def cmd_close(a, repo):
    policy, rows = load_policy(repo), ledger(repo)
    if not policy["active"]:
        return deny(policy["reason"])
    item = gh_json("api", f"repos/{repo.name}/issues/{a.number}")
    reasons = []
    level = level_for(policy, "backlog", canonical(item.get("user") or {}), landed_count(repo, rows, "backlog"))
    if LEVELS.index(level) < LEVELS.index("babysit"):
        reasons.append(f"level-{level}")
    if item.get("state") != "open":
        reasons.append("not-open")
    is_pr = "pull_request" in item
    if is_pr != (a.kind == "pr"):
        reasons.append("wrong-kind")
    if len(a.comment.strip()) < 20:
        reasons.append("comment-missing")
    reasons += evidence_reasons(repo, item, getattr(a, "as"), a.evidence)
    if reasons:
        return deny(*reasons)
    if a.dry_run:
        return emit({"would_close": f"{a.kind}:{a.number}", "evidence": a.evidence})
    with locked(repo):
        require_lease(repo, a.token)
        gh(a.kind, "close", str(a.number), "-R", repo.name)
        if gh_json("api", f"repos/{repo.name}/issues/{a.number}").get("state") != "closed":
            return deny("not-confirmed-closed")
        gh(a.kind, "comment", str(a.number), "-R", repo.name, "--body", f"{a.comment.strip()}\n\nEvidence: {a.evidence}")
        append(repo, "close", item=f"{a.kind}:{a.number}", how=getattr(a, "as"), evidence=a.evidence)
    return emit({"closed": f"{a.kind}:{a.number}"})


# What a run supplies itself, by testing, reviewing, judging, fixing, updating or waiting. Only its own PR is its to fix.
RUN_FIXES = re.compile(r"-failed$|^(not-mergeable|checks-red|merge-state-dirty)$")
RUN_SUPPLIES = re.compile(r"^((test|review|guard)-(missing|failed)|rule-unjudged|behind|not-mergeable|main-not-green|checks-(red|unknown)|merge-state-(unknown|unstable|dirty))$")


def cmd_park(a, repo):
    if not a.tried.strip():
        return deny("nothing-tried")
    if a.instruction is not None and len(a.instruction.strip()) < 20:
        return deny("instruction-missing")
    kind, _, number = a.item.partition(":")
    if kind not in ITEM_KINDS:
        return deny("item-invalid")
    updated = None
    if kind in ("pr", "issue"):
        updated = gh_json("api", f"repos/{repo.name}/issues/{number}")["updated_at"]
    if updated is not None and a.updated != updated:
        return deny("item-moved", updated=updated)
    began = wait_began(repo, ledger(repo), a.item) if a.until is not None else None
    facts = until_facts(repo, a, kind, number, began) if began else []
    if facts is None:
        return deny("until-invalid", waits_since=began)
    promised = None
    if a.needs == "authority" and kind == "commit":
        policy, rows = load_policy(repo), ledger(repo)
        named = job_for_subject(argparse.Namespace(pr=None, sha=number), rows)
        if policy["active"] and named:
            promised = contract_says(policy, named, named["motion"], repo.login, True)[1]
    if a.needs == "authority" and kind == "pr" and not a.instruction:
        try:
            refused, facts = gate(repo, load_policy(repo), ledger(repo), int(number))
            promised = facts.get("promised")
            if facts.get("trust") != "own" and any(RUN_FIXES.search(r) for r in refused):
                refused = None
        except (Failure, OSError, KeyError, TypeError, ValueError, AttributeError):
            # A gate that cannot be read shows nothing about who must decide.
            refused = None
        if refused is not None and all(RUN_SUPPLIES.match(r) for r in refused):
            return deny("nothing-refuses", gate=refused)
    # Read under the same settings as observe, or the two name one main differently.
    load_policy(repo)
    state, _, _ = checks_at(repo, repo.tip())
    with locked(repo):
        require_lease(repo, a.token)
        if a.until and owner_question(ledger(repo), a.item):
            return deny("owner-decides")
        # What waits is never waited for, so no two can wait for each other.
        if a.until and parked(ledger(repo)).get(a.until, {}).get("until"):
            return deny("until-waits")
        # An answer ends what was promised before it.
        before = next((r for r in reversed(ledger(repo)) if r["event"] == "answer" and r["item"] == a.item or r["event"] == "park" and r["item"] == a.item and r.get("due")), None)
        due = promised and {"due": (before or {}).get("due") or iso(now() + timedelta(days=promised["days"])), "promised": promised}
        append(repo, "park", item=a.item, updated=updated, main=state, tip=repo.tip(), why=a.why, **(due or {}), recommend=a.recommend,
               needs=a.needs, tried=a.tried, instruction=a.instruction, **({"until": a.until, "since": began, "facts": facts} if a.until else {}))
    return emit({"parked": a.item})


def cmd_drop(a, repo):
    """Clear an idea a run parked for itself once a recorded landing finished it. The owner's questions stay."""
    if not a.item.startswith("idea:"):
        return deny("item-invalid")
    with locked(repo):
        require_lease(repo, a.token)
        rows = ledger(repo)
        if a.item not in parked(rows):
            return deny("not-parked")
        parks = [(n, r) for n, r in enumerate(rows) if r["event"] == "park" and r["item"] == a.item]
        if was_owners(rows, a.item):
            return deny("owner-decides")
        # Parked after a landing means that landing did not finish it.
        # A digest prints the first characters of a hash; only those of a single recorded landing name one.
        named = {h for r in rows if r["event"] == "land" for h in (r.get("sha"), r.get("merge_sha"))
                 if h and (h == a.landed or len(a.landed) >= DIGEST_HASH and h.startswith(a.landed))}
        landed = named.pop() if len(named) == 1 else None
        if not landed or not any(r["event"] == "land" and landed in (r.get("sha"), r.get("merge_sha")) and n > parks[-1][0]
                                 for n, r in enumerate(rows)) \
                or not known_revision(landed) or not is_ancestor(landed, repo.tip()):
            return deny("landing-unrecorded")
        append(repo, "drop", item=a.item, landed=landed, why=a.why)
    return emit({"dropped": a.item})


def decisions(rows):
    """Answers that still apply. A retired or replaced one stops applying."""
    gone = {r["id"] for r in rows if r["event"] == "retire"}
    gone |= {r["replaces"] for r in rows if r["event"] == "answer" and r.get("replaces")}
    return [r for r in rows if r["event"] == "answer" and r["id"] not in gone]


def cmd_answer(a, repo):
    """Record what a person decided. Nothing that allows or denies a landing reads this."""
    if a.reason_from != "none" and not (a.reason or "").strip():
        return deny("reason-missing")
    with locked(repo):
        rows = ledger(repo)
        if a.replaces and a.replaces not in [r["id"] for r in decisions(rows)]:
            return deny("decision-unknown")
        key = secrets.token_hex(4)
        append(repo, "answer", id=key, item=a.item, situation=a.situation, options=a.option, choice=a.choice,
               reason=a.reason if a.reason_from != "none" else None, reason_from=a.reason_from,
               scope=a.scope, replaces=a.replaces)
    return emit({"id": key, "item": a.item})


def cmd_retire(a, repo):
    with locked(repo):
        if a.id not in [r["id"] for r in decisions(ledger(repo))]:
            return deny("decision-unknown")
        append(repo, "retire", id=a.id, why=a.why)
    return emit({"retired": a.id})


def cmd_decisions(a, repo):
    # A one-time answer settled its own item and is not a precedent.
    return emit({"decisions": [r for r in decisions(ledger(repo)) if r["scope"] == "future"]})


def cmd_digest(a, repo):
    cutoff = now() - timedelta(hours=a.hours)
    history = ledger(repo)
    rows = [r for r in history if parse_iso(r["at"]) > cutoff]
    lands = counted_landings(history, rows)

    def brief(r, *names):
        return {k: r[k] for k in names if k in r}

    def of(*kinds):
        return [r for r in rows if r["event"] in kinds]

    def clip(v):
        return v[:DIGEST_TEXT] + "..." if isinstance(v, str) and len(v) > DIGEST_TEXT else [clip(x) for x in v] if isinstance(v, list) else v

    out = {k: of(k) for k in ("rejected", "close", "update", "answer", "drop")}
    seen = trail(history)
    out["chose"] = [{k: v for k, v in r.items() if v is not None and k != "event"}
                    for r in seen["live"] + (seen["replaced"] if a.full else []) if parse_iso(r["at"]) > cutoff]
    # A few facts each, because every landing is printed, with the start of the hash, which `drop --landed` takes.
    out["land"] = lands if a.full else [{**brief(r, "pr", "motion", "by"), "merge_sha": (r.get("merge_sha") or r.get("sha") or "")[:DIGEST_HASH]} for r in lands]
    # Ledgers from before the hash hold a run's token, which lets whoever reads it act as that run.
    out["run"] = [brief(r, "at", "reclaimed", "under_allowance") for r in of("run")]
    out["job"] = [brief(r, "at", "job", "motion", "what", "origin") for r in of("job")]
    current_parks = park_lookup(history)
    out["decided"] = [{**brief(r, "at", "job", "motion", "what", "origin", "decision"), **outcome_of(history, r["job"], current_parks)} for r in of("job") if r.get("decision")]
    skills = {r["job"]: r["via"] for r in of("adopt") if r.get("via")}
    # What the owner must decide or be told is never left out or cut.
    left_out, told = {}, ("land", "close", "rejected", "answer", "drop", "decided")
    if not a.full:
        left_out = {k: len(v) - DIGEST_RECENT for k, v in {**out, "skills": skills}.items() if k not in told and len(v) > DIGEST_RECENT}
        out = {k: v if k in told else [{n: clip(x) for n, x in r.items()} for r in v[-DIGEST_RECENT:]] for k, v in out.items()}
        skills = dict(list(skills.items())[-DIGEST_RECENT:])
    # Adopted work no audit covers: the latest few here, as with the other kinds; the board names more.
    waits = seen["unchecked_jobs"]
    if not a.full:
        if len(waits) > DIGEST_RECENT:
            left_out["unchecked_jobs"] = len(waits) - DIGEST_RECENT
        waits = [{"job": j["job"], "head": j["head"][:DIGEST_HASH]} for j in waits[-DIGEST_RECENT:]]
    return emit({"since": iso(cutoff), **out, "left_out": left_out, "skills": skills,
                 # Guards changed without a person, told afterward.
                 "guards": [r for r in rows if r["event"] == "receipt" and r.get("kind") == "guard" and r["ok"]],
                 # The window never narrows what no audit covered, what was corrected, or the last audit. A reader's flags are whole.
                 "trail": {**{k: seen[k] for k in ("unchecked", "corrected", "audit")}, "unchecked_jobs": waits,
                           "flags": [f for f in seen["flags"] if parse_iso(f["at"]) > cutoff]},
                 "prepared": upstream.waiting(sys.modules[__name__], repo, ledger(repo)) if repo.upstream and "problem" not in repo.upstream else [],
                 "parked": [brief(r, "at", "item", "needs", "why", "recommend")
                            for r in sorted(parked(rows).values(), key=lambda r: r["at"])]})


# --- the trail: what a run chose, what the script could check, what a reader flagged ---

def trail(rows):
    """The state of the trail, for the digest and the board alike, so the two cannot disagree about one ledger.

    Lenient about rows: the board hands over ledgers that this script did not validate.
    """
    cutoff = now() - timedelta(days=TRAIL_DAYS)

    def recent(r):
        try:
            return parse_iso(r["at"]) > cutoff
        except (KeyError, TypeError, ValueError, AttributeError):
            return False

    chose = [r for r in rows if r.get("event") == "chose" and r.get("id")]
    audits = [r for r in rows if r.get("event") == "audit" and r.get("id")]
    replaced = {r["replaces"] for r in chose if r.get("replaces")}
    found = {c["id"]: c.get("found") for a in audits for c in a.get("choices") or [] if isinstance(c, dict) and c.get("id")}
    heads = {(j.get("job"), j.get("head")) for a in audits for j in a.get("jobs") or [] if isinstance(j, dict)}
    live = [{**r, "found": found.get(r["id"])} for r in chose if r["id"] not in replaced]
    last = {}
    for r in rows:
        if r.get("event") == "adopt" and r.get("job") and r.get("head"):
            last[r["job"]] = r
    return {
        "live": live,
        "choices": sum(recent(r) for r in live),
        "replaced": [r for r in chose if r["id"] in replaced],
        # One bound for every reader: a choice or an adopted head older than this is neither checked nor called unchecked.
        "unchecked": [r["id"] for r in live if recent(r) and r["found"] in (None, "unchecked")],
        "unchecked_jobs": [{"job": j, "head": r["head"]} for j, r in last.items() if recent(r) and (j, r["head"]) not in heads],
        "corrected": [{"id": r["id"], "what": r.get("what"), "replaces": r["replaces"]}
                      for r in live if recent(r) and found.get(r.get("replaces")) == "missing"],
        "audit": ({k: audits[-1].get(k) for k in ("id", "at", "result")} if audits else None),
        "flags": [{k: r.get(k) for k in ("at", "audit", "reviewer", "read", "why", "flags")}
                  for r in rows if r.get("event") == "flags" and recent(r)],
    }


def clean(text):
    return without_token(text) if isinstance(text, str) else text


def cmd_chose(a, repo):
    """Record a choice the ledger would otherwise miss: a fork taken, an approach dropped, a step skipped."""
    if a.evidence and not EVIDENCE.match(a.evidence):
        return deny("evidence-invalid")
    # An item names something, so one holding what looks like a token is refused instead of rewritten.
    if a.item and (a.item.partition(":")[0] not in ITEM_KINDS or without_token(a.item) != a.item):
        return deny("item-invalid")
    with locked(repo):
        require_lease(repo, a.token)
        rows = ledger(repo)
        about = {"job": a.job, "item": a.item}
        if a.replaces:
            # History is never edited: the earlier row stays, and this one stands in its place for the same work.
            old = next((r for r in trail(rows)["live"] if r["id"] == a.replaces), None)
            if not old:
                return deny("choice-unknown")
            kept = {k: old.get(k) for k in about}
            if any(about.values()) and about != kept:
                return deny("choice-moved")
            about = kept
        elif a.job and not job_of(rows, a.job):
            return deny("job-missing")
        key = secrets.token_hex(4)
        append(repo, "chose", id=key, what=clean(a.what), why=clean(a.why), evidence=a.evidence, result=clean(a.result),
               by=a.by, replaces=a.replaces, **about)
    return emit({"id": key})


def github_has(path):
    """(whether GitHub has it, what it answered). None when it could not say, which is not a no."""
    try:
        p = gh_result("api", path)
    except Failure:
        return None, {}
    if p.returncode != 0:
        return (False if re.search(r"HTTP (404|410|422)|No commit found", p.stdout + p.stderr) else None), {}
    try:
        data = json.loads(p.stdout)
    except ValueError:
        return None, {}
    return True, data if isinstance(data, dict) else {}


def evidence_found(repo, ref):
    """Whether what a choice points at exists. That it supports the choice is for a reader to say."""
    if not ref:
        return {"found": "none"}
    kind, _, value = ref.partition(":")
    try:
        if kind == "commit" and known_revision(value):
            return {"found": "exists", "where": "local"}
        name = repo.name
    except UNREADABLE:
        # Git or GitHub not answering at all is this choice unread, never the audit refused.
        return {"found": "unchecked"}
    has, data = github_has(f"repos/{name}/{'commits' if kind == 'commit' else 'pulls' if kind == 'pr' else 'issues'}/{value}")
    if has is None:
        return {"found": "unchecked"}
    if not has:
        return {"found": "missing"}
    state = "merged" if data.get("merged") else data.get("state")
    return {"found": "exists", **({"state": state} if kind != "commit" and state else {})}


def job_report(repo, rows, job_id, head):
    """What the ledger holds for an adopted head. The skills are the run's word; the receipts are the script's."""
    adopts = [r for r in rows if r["event"] == "adopt" and r["job"] == job_id]
    subject = f"pr:{adopts[-1]['pr']}" if adopts[-1].get("pr") else f"direct:{adopts[-1]['sha']}"
    job = job_of(rows, job_id) or {}

    def passed(kind):
        # On whatever base it was made: a base that has since moved does not unmake a check of this head.
        r = next((r for r in reversed(rows) if r["event"] == "receipt" and r.get("kind") == kind and r.get("subject") == subject
                  and r.get("head") == head and r.get("ok")), None)
        if not r and kind == "review":
            try:
                r = carried_review(rows, subject, head, repo.tip())
            except UNREADABLE:
                r = None
            return {"base": r["base"], "carried_from": r["head"]} if r else None
        return {"base": r["base"]} if r else None

    out = {"job": job_id, "head": head, "subject": subject, "motion": job.get("motion"), "what": job.get("what"),
           "named_by_run": sorted({v for r in adopts for v in r.get("via") or []}),
           "choices": sum(1 for r in rows if r["event"] == "chose" and r.get("job") == job_id)}
    if repo.upstream:
        verdict = next((r for r in reversed(rows) if r["event"] == "upstream-verdict" and r["job"] == job_id and r["sha"] == head), None)
        return {**out, "reproduce": passed("reproduce"), "verdict": {"ok": verdict["ok"], "no": verdict["no"]} if verdict else None}
    return {**out, "test": passed("test"), "review": passed("review")}


def cmd_audit(a, repo):
    """Check what can be checked about the choices and adopted work no earlier audit covered. It reports; it never refuses."""
    rows = ledger(repo)
    t = trail(rows)
    # Read before the lock, and one at a time: what cannot be read is unchecked for that choice alone.
    choices = [{**r, **evidence_found(repo, r.get("evidence"))} for r in t["live"] if r["id"] in t["unchecked"]]
    jobs = [job_report(repo, rows, j["job"], j["head"]) for j in t["unchecked_jobs"]]
    done = {r["job"] for r in rows if r["event"] in ("adopt", "job-end")}
    cutoff = now() - timedelta(days=TRAIL_DAYS)
    going = [{"job": r["job"], "what": r.get("what")} for r in rows
             if r["event"] == "job" and r["job"] not in done and parse_iso(r["at"]) > cutoff]
    with locked(repo):
        require_lease(repo, a.token)
        if not choices and not jobs:
            return emit({"result": "nothing-new", "still_going": going})
        states = {c["found"] for c in choices}
        result = "missing" if "missing" in states else "unchecked" if "unchecked" in states else "clean"
        key = secrets.token_hex(4)
        append(repo, "audit", id=key, result=result, jobs=jobs,
               choices=[{k: c[k] for k in ("id", "found", "where", "state") if k in c} for c in choices])
    return emit({"audit": key, "result": result, "choices": choices, "jobs": jobs, "still_going": going})


def cmd_flags(a, repo):
    """What a reader that did not do the work says the owner should look at, or that no such reader ran."""
    d = None
    if a.none:
        if not (a.why or "").strip():
            return deny("why-missing")
    else:
        d = upstream.stdin_json(sys.modules[__name__])
        flags = (d or {}).get("flags")

        def said(v):
            return isinstance(v, str) and v.strip() and len(v) <= FLAG_TEXT

        if d is None or not said(d.get("reviewer")) or not isinstance(d.get("audit"), str) or not isinstance(flags, list) \
                or len(flags) > FLAG_MAX or not all(isinstance(f, dict) and said(f.get("about")) and said(f.get("why")) for f in flags):
            return deny("flags-unreadable")
    with locked(repo):
        require_lease(repo, a.token)
        audits = [r["id"] for r in ledger(repo) if r["event"] == "audit"]
        if d is None:
            append(repo, "flags", audit=audits[-1] if audits else None, read=False, why=clean(a.why))
            return emit({"read": False})
        if d["audit"] not in audits:
            return deny("audit-unknown")
        # Who read it, and that it read apart from the run, is the run's word.
        append(repo, "flags", audit=d["audit"], read=True, reviewer=clean(d["reviewer"]),
               flags=[{"about": clean(f["about"]), "why": clean(f["why"])} for f in flags])
    return emit({"read": True, "flags": len(flags)})


def open_repo(a):
    """(the repository with nothing read yet, why this command may not run in it)"""
    repo, why = Repo(), []
    if upstream.wanted(sys.modules[__name__], repo):
        gh.read_only = True
        os.environ["GH_HOST"] = "github.com"
        repo.beginning = a.cmd == "begin"
        why = upstream.refuse(a)
    return repo, why


def without_token(text):
    """The text with nothing shaped like a run's token in it."""
    # A longer run can hold the token with other text beside it. A whole commit hash is not one.
    return re.sub(r"(?i)(?<![0-9a-f])(?![0-9a-f]{40}(?![0-9a-f]))[0-9a-f]{%d,}" % TOKEN_HEX, "<token>", text)


class Parser(argparse.ArgumentParser):
    """Subcommands inherit it."""

    def error(self, message):
        super().error(without_token(message))


def main():
    ap = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, token=True, dry=False):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn, dry_run=False, token=None)
        if token:
            p.add_argument("--token")
        if dry:
            p.add_argument("--dry-run", action="store_true")
        return p

    def subject(p):
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("--pr", type=int)
        g.add_argument("--sha")

    add("policy", cmd_policy, token=False)
    add("begin", cmd_begin, token=False, dry=True).add_argument("--anyway", action="store_true", help="a person is here: run although one answer blocks every landing")
    add("end", cmd_end)
    add("clean", cmd_clean, dry=True)
    add("heartbeat", cmd_heartbeat)
    add("observe", cmd_observe, token=False)
    p = add("job", cmd_job)
    p.add_argument("--motion", required=True, choices=MOTIONS + ["tend"])
    p.add_argument("--origin")
    p.add_argument("--kind", help="the kind of work the contract lists; required where compound.yaml holds a welcome: block")
    p.add_argument("--what", required=True)
    p.add_argument("--decision", help=f"what the result changes, as one sentence: \"{DECISION_FORM}\"; required for climb and create")
    p.add_argument("--opens-pr", action="store_true")
    p.add_argument("--wait", type=int, default=0, help="seconds to wait for a place, up to two hours; any other denial answers at once")
    p.add_argument("--gap", help="the open gap this job takes, where its kind fits a map (references/map.md)")
    p = add("looked", cmd_looked)
    p.add_argument("--motion", required=True, choices=MOTIONS)
    p.add_argument("--what", required=True, help="what was read")
    p = add("adopt", cmd_adopt)
    p.add_argument("--job", required=True)
    subject(p)
    p.add_argument("--head", help="the PR head the worker reported; required with --pr")
    p.add_argument("--via", action="append", default=[], help="each skill the work went through, from the session that ran it")
    p = add("job-end", cmd_job_end)
    p.add_argument("--job", required=True)
    p.add_argument("--why", required=True)
    add("worker", cmd_worker).add_argument("--what", required=True)
    add("worker-end", cmd_worker_end).add_argument("--worker", required=True)
    p = add("test", cmd_test, dry=True)
    subject(p)
    p.add_argument("--timeout", type=int, default=3600)
    add("room", cmd_room).add_argument("--timeout", type=int, default=3600)
    p = add("turn", cmd_turn, token=False)
    p.add_argument("--run", required=True)
    p.add_argument("--alone", action="store_true", help="for a measurement: no other check runs beside it")
    p.add_argument("--timeout", type=int, default=1200)
    p = add("check", cmd_check)
    p.add_argument("--run", action="append", default=[])
    p.add_argument("--saved", action="store_true", help="run every saved check on the tip and record it; takes the token")
    p.add_argument("--timeout", type=int, default=3600)
    subject(add("review", cmd_review, dry=True))
    p = add("guard", cmd_guard)
    subject(p)
    p.add_argument("--file", required=True)
    p.add_argument("--timeout", type=int, default=3600)
    p = add("rule", cmd_rule)
    subject(p)
    p.add_argument("--rule", required=True, action="append", help="repeat for rules that one reason covers")
    p.add_argument("--head", required=True)
    p.add_argument("--verdict", required=True, choices=["pass", "fail"])
    p.add_argument("--why", required=True)
    p = add("page", cmd_page, token=False)
    subject(p)
    p.add_argument("--inline", action="store_true", help="return the HTML in the JSON response without saving a page")
    p.add_argument("--shot", action="append", default=[], help="<before or after>=<image file>")
    for name, fn in (("gate", cmd_gate), ("update", cmd_update), ("land", cmd_land)):
        p = add(name, fn, token=name != "gate", dry=name != "gate")
        p.add_argument("--pr", type=int, required=True)
        if name == "land":
            p.add_argument("--head", required=True)
    p = add("direct", cmd_direct, dry=True)
    p.add_argument("--sha", required=True)
    p.add_argument("--job", required=True)
    p = add("close", cmd_close, dry=True)
    p.add_argument("--kind", required=True, choices=["issue", "pr"])
    p.add_argument("--number", type=int, required=True)
    p.add_argument("--as", required=True, choices=["fixed", "duplicate", "replaced"])
    p.add_argument("--evidence", required=True, help="commit:<sha>, pr:<n> or issue:<n>")
    p.add_argument("--comment", required=True)
    p = add("park", cmd_park)
    p.add_argument("--item", required=True)
    p.add_argument("--updated", help="updatedAt of the pr or issue as this run read it")
    p.add_argument("--why", required=True)
    p.add_argument("--recommend", required=True)
    p.add_argument("--needs", required=True, choices=["authority", "access", "fact", "later"],
                   help="what only a person can supply; later: unfinished work the next run continues")
    p.add_argument("--until", help="with later, for an idea or another author's PR: date:<YYYY-MM-DD>, at most 30 days after this wait began, or pr:<n> while that PR is open")
    p.add_argument("--tried", required=True, help="how this run tried to settle it, and what that showed")
    p.add_argument("--instruction", help="with authority: the project instruction, quoted, that reserves this for a person")
    p = add("answer", cmd_answer, token=False)
    p.add_argument("--item", required=True)
    p.add_argument("--situation", required=True)
    p.add_argument("--option", action="append", default=[])
    p.add_argument("--choice", required=True)
    p.add_argument("--reason")
    p.add_argument("--reason-from", required=True, choices=["stated", "confirmed", "none"])
    p.add_argument("--scope", required=True, choices=["once", "future"])
    p.add_argument("--replaces")
    p = add("retire", cmd_retire, token=False)
    p.add_argument("--id", required=True)
    p.add_argument("--why", required=True)
    add("decisions", cmd_decisions, token=False)
    p = add("drop", cmd_drop)
    p.add_argument("--item", required=True)
    p.add_argument("--landed", required=True, help="the recorded landing that finished or replaced it: its hash, or the start a digest prints")
    p.add_argument("--why", required=True)
    p = add("chose", cmd_chose)
    p.add_argument("--what", required=True, help="what was chosen")
    p.add_argument("--why", required=True)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--job", help="the job it was made in")
    g.add_argument("--item", help="or what it is about, as park names it")
    p.add_argument("--evidence", help="commit:<sha>, pr:<n> or issue:<n>")
    p.add_argument("--result", help="what came of it")
    p.add_argument("--by", choices=["run", "worker"], default="run", help="worker: a worker made it and reported it")
    p.add_argument("--replaces", help="the id of an earlier choice this one corrects")
    add("audit", cmd_audit)
    p = add("flags", cmd_flags)
    p.add_argument("--none", action="store_true", help="no reader apart from the run could read it")
    p.add_argument("--why", help="with --none: why")
    p = add("digest", cmd_digest, token=False)
    p.add_argument("--hours", type=int, default=24)
    p.add_argument("--full", action="store_true", help="every entry of the window, untrimmed")

    upstream.add_commands(sys.modules[__name__], add)

    a = ap.parse_args()
    try:
        repo, why = open_repo(a)
        return deny(*why) if why else a.fn(a, repo)
    except UNREADABLE as e:
        return emit({"allowed": False, "reasons": ["unreadable"], "error": without_token(f"{type(e).__name__}: {e}")}, 3)


if __name__ == "__main__":
    sys.exit(main())
