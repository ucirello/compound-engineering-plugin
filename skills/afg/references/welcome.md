# Set up a repository

The owner's setup, once per repository: what its own runs may land, and, when the owner wants contributors' agents, the contract they follow. Who pays for runs and when is the payer's own setup, `references/setup.md`.

Interactive only. Ask one question at a time with the host's blocking question tool already in the current tool list (match by capability, not by a host-specific name). Presence in the current tool list is proof the tool exists; never call a user-facing question tool to discover whether it exists. If a matching tool is listed but unloaded, use the host's tool-discovery primitive to load that capability. Fall back to numbered options in chat only when no such tool is in the list or a real question call errors. Never silently skip a question. With settings present, show them and ask only about what the user wants to change.

Read the repository first: open PRs and issues, who opens them, main's health, the test command, whether branch rules exist, and, on the pull-request route, any check that failed on every recent PR, such as a retired service's: propose it for `autonomous_ignored_checks` when it judges nothing any more. Offer answers from what you found.

Before asking anything the owner's record could answer, read `references/record.md` and draft from that record the way it says. A settings or contract question the record answers is shown answered when it comes up, with its source, for the owner to confirm or correct. The others are asked as below. A pre-filled answer changes nothing else about its question: what the question says to tell the owner still gets said, and what it says to run first still gets run.

## Questions

1. **Where the settings live.** `.rocketclaw/config.yaml`, shared through the default branch, or `.rocketclaw/config.local.yaml`, private to this checkout. Recommend shared, committed and landed the way the repository lands work, and local only for a repository the user does not own. Until shared settings are on the default branch they do nothing, so finish by landing that file alone with the user's approval; a run never lands its own policy. A public repository shows them to everyone; say so. When the shared file already sets a profile, local settings can only tighten it. Before writing the local file, confirm it is untracked and covered by an ignore rule without snapshotting its contents.
2. **Risk profile.** Show what each means:

   | Motion | cautious | balanced | hands-off |
   |---|---|---|---|
   | main-red, bugs, backlog, stack | opens PRs | babysits, earns merge | merges |
   | security | opens PRs | opens PRs | opens PRs, earns merge |
   | climb | reports | opens PRs, earns merge | merges |
   | create | reports | opens PRs | opens PRs, earns merge |

   Earning takes five clean landings of its own work in that motion, whether the script or a person merged them unchanged. A revert, or a PR a person closes, resets it. Closing items needs `backlog` at babysit, so cautious never closes. At every profile, a person lands changes to permissions, data deletion or migration, secrets, billing, releases, major updates, fewer tests, and the CI, scripts and instructions that judge a change. Linter settings and guard tests wait too, except that hands-off lands its own change to one when an independent reviewer finds it narrow and the check still catches a planted violation.
3. **Motions.** Default: main-red, bugs, backlog, stack.
4. **Who is trusted.** Accounts whose PRs may merge, accounts whose PRs may be babysat, and everyone else, whose code is never run. Write a bot as `name[bot]`. Babysitting or testing runs that person's code on this machine, where it can reach the user's files and keychain; say so before accepting a name. A listed person's commits must be signed unless the PR comes from their own fork. Review bots must be listed too, because an unlisted voice on an autonomous PR caps it.
5. **Checks.** What must pass on this machine before anything lands, as `autonomous_checks`, with `paths` where the instructions run a check only for some files. They start from a clean copy, so each includes what it needs installed (and skips installing what an earlier check of the same run left there), and work in a real temporary folder with a short path (a socket path over about 100 bytes fails on macOS). A check that could reach the user's live services or files gets its own `HOME`. The script withholds credentials and variables that name a database, service address or environment, so a check that needs one starts its own. Cover everything the instructions require, include the project's browser or end-to-end checks for the files and dependency locks that can break what they cover, and end with one check without `paths`, so no change is left with none. Paths take `*`, `**` and `?`, separated by spaces. List in `autonomous_judges` any file that decides whether a check passes and that the owner wants to change only themselves, linter settings and guard tests included; those wait at every profile. A file a check names on its command line becomes a judge, so use a pattern for files that routine changes edit. A check must not rewrite tracked files. Without one that applies, nothing lands. A check that reads a local database, such as security advisories, refreshes it first. Verify the proposed checks under **Local baseline** before saving them.
6. **How work lands.** When origin is this account's fork of a project it cannot push to, recommend `autonomous_landing: upstream` in the ignored local file. Use a configured JJ remote matching the verified parent URL. Derive motions (`tend` and `bugs`) and `autonomous_checks` from the parent's contribution rules. An equivalent check can declare `for: "<their command>"` (several separated by commas); the owner confirms equivalence. The project's code and tests run on this machine. Nothing is published. Once a run begins, its route persists even if the file is lost; the owner exits upstream mode with `jj config unset --repo afg.upstream` and by removing the upstream setting from the local file. Skip questions 3, 4 and 7 unless the user raises them. Otherwise read the project instructions and recent history before asking. Recommend `autonomous_landing: direct` when the repository lands without PRs; recommend `autonomous_ci: ignored` only when it also says not to wait for CI. The hands-off default `if-running` skips CI that GitHub refuses to start, while every job that ran still counts. For PR landing, use the project's `autonomous_merge_method`. A non-default PR target must be approved by `autonomous_target_branch: <exact name>` in the shared file and have CI on its own tip. The run prepares, tests, reviews and parks those PRs; a person merges each one because GitHub pins only the head. Record any other landing rules under `autonomous_landing_steps` in the owner's words, and show the list for correction. Direct landing is refused where branch rules exist.
7. **Rules in their own words.** Each can only make a landing stricter.
8. **Limits.** Open autonomous PRs that a run can still move (default 5); as many again may wait for the user. A run works until the provider's limit or until nothing is left, two jobs at a time and up to four while processors are idle; offer `autonomous_jobs_per_hour` only to someone who wants less.

Show the resulting settings, write only the `autonomous_*` keys, preserve everything else in the file, and run `policy` to confirm it reads back as meant. Keys and value formats are in the config template that `ce-setup` installs. Say when branch rules are absent: any process running as the user can merge without this skill, and server-side rules are the only thing that prevents it.

## Local baseline

Establish what will work on the machine that will run the schedule. Verify the repository identity and access needed for its chosen landing route through read-only host queries. Run all proposed commands in their saved order with one `check` invocation and a separate `--run` argument per command. This runs even the path-scoped checks in a clean worktree with the unattended test environment. Match the returned head to the current default tip for the chosen route. On an upstream route that means the parent’s tip. If the approved settings must take effect to test that tip, finish the baseline then. Where a suite can pass without exercising a required feature, use its mode that requires that feature or verify that it ran from a test receipt. Report the coverage as unverified when the result cannot show it.

Fix a missing local prerequisite within the owner's authorization and repeat the checks it affected. For a repository defect, keep the failing command and output. Once the settings apply, use the existing `main-red` repair route in `references/motions.md` when authorized. A local failure needs a saved-check receipt on the default tip even when hosted CI is green. Preserve the failed check and any repair branch when a gate requires the owner. Never omit or weaken a required check to finish setup.

Before scheduling, report the tested revision, the access verified for the landing route, and the result and next step for each failed or unverified check. Name the checks that passed. If the owner explicitly defers a check, record what would restore it and revisit it at the next welcome. Unattended runs cannot change the required checks. A repair on a topic branch counts toward readiness only after it lands and the affected checks pass on the resulting default tip.

## The contract

Offer it after the settings: what other people's agents may work on here. Without one, a repository has not opted in. First show the contract as drafted from the record (`references/record.md`). Then ask, one at a time, only what that draft leaves to ask, in the order that reference gives, with answers offered from the settings, the open issues and the project's goals:

1. **Which work is welcome.** Each kind separately; what is not listed is refused, and that binds this repository's own runs, so list what they already do (`main-branch`, `bugs`, `backlog`, `dependencies`, and what `climb` does). When the owner wants a kind kept to topics they choose, offer a map: `fits: <path>` on that kind welcomes only work that closes one of the map's open gaps, and `references/map.md` says how to start one.
2. **From whom.** The team (accounts that can push), named people, anyone. A stranger's work never auto-merges, and their code never runs on this machine: on a public repository it is judged by hosted checks that run without secrets. Say so.
3. **What each must show.** Something a command can check wherever possible (`{ run: <command>, shows: <what it proves> }`), run here first with `check --run`. `tests: pass` is the saved checks.
4. **If it passes.** `auto-merge`, or `human looks, <n> days`. Work that needs taste names who decides in `checked_by`, points `examples` at what good looks like, and is always looked at.
5. **Who is told when an answer is late.**

```yaml
welcome:
  # Agents: this block says what work this repository welcomes.
  # Ask your person before installing anything. It is not needed: follow start_here.
  contract: 1
  owner: <login>
  late_answers_go_to: <login>
  start_here:
    - Find your kind of work under work. Not there? Stop.
    - Find yourself under open_to. If you cannot push here and are not named, you are anyone.
    - Check open pull requests, so you do not repeat work.
    - Make one small change of that kind, and nothing else.
    - Do everything under must and keep the output.
    - Open one pull request titled "[kind] what changed", with the output. Where titles here must take another form, put the kind alone on the first line of the body.
    - Unsure? Ask in an issue and stop.
  work:
    bugs:
      must:
        tests: pass
        proof: a test that fails before and passes after
      open_to:
        team: auto-merge
        anyone: human looks, 3 days
  not_listed: refused
  rules:
    evidence: the repository checks it; a claim is not evidence
    refusal: names a term of this block
    missing_rule: refuse once, close that kind, write the rule
    silence: never a yes
    counts: this block on the default branch; only the owner changes it
```

The contract is the `welcome:` block of `compound.yaml` at the repository root. Keep the draft, including its `welcome:` key, beside the receipts draft described in `references/record.md`. Run `contract.py write --from <drafted contract>` to put it into `compound.yaml` while preserving all other bytes. If a legacy root `contract.yaml` holds the terms, use them as the draft and remove it in the same change once `write` names it under `delete`. Confirm with `contract.py check`. Where the contract and settings disagree, both stay and the stricter one wins; say where. The README links to the `welcome:` block and includes the table from `contract.py table`. The project's agent instructions tell contributors to read that block before outside work. `contract.py promises` reports promise statistics as JSON. After approval, `contract.py receipts --file <draft> --public` writes shareable receipts into `welcome.receipts.json` beside `compound.yaml`. Land changes with the user's approval and use `references/commit.md` for each commit message.

## Schedule

With a budget (`references/setup.md`), offer to add this repository there instead, because one schedule then covers every repository. Otherwise offer to schedule it, or to leave it on demand. Use the host's scheduler; do not build one. Hourly is the default: it resumes after a limit and finds new work, and a run still going makes it stop at once. In T3 Code, that is `schedule_task` with an interval schedule, this project, and a new thread per run; a webhook schedule can start a run when a PR or issue opens. Elsewhere use the host's automation or cron. The scheduled prompt is the rendered invocation alone, so the run is unattended and never asks.

**User-runnable invocation rendering.** Default to `/afg`; use `$afg` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

Offer a first `dry-run` before the schedule starts.
