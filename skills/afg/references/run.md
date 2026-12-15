# One run

Every command below is `"$PY" "$SKILL_DIR/scripts/autonomous.py" <subcommand>`, run from the absolute root of the main or linked JJ workspace, with the assignments from SKILL.md in the same shell call. Each prints JSON. Exit 1 is a denial with `reasons`; exit 3 means a fact could not be read, which is also a denial.

## Begin

`begin` before making a bookmark or workspace, so a run that finds the lock leaves nothing behind. It returns a `token`; pass it as `--token` to every later command that takes one (`answer` does not). `mode: contribute` means this account is not the one these settings speak for: it cannot push here, or this is a fork of the repository that has the contract. Read `references/contribute.md` instead; nothing lands from here. `mode: blocked` means every landing waits on one parked answer and a run has already come back with nothing: tell the owner that one thing once, when `tell_owner` is true, through whatever this run may use, with its recommendation; then stop, without a board or digest. With a person here who wants other work done, `begin --anyway`. `locked` means another run is active: report its `holder` and when the lease `expires`, and stop, without a digest or a board; what the board shows in flight is that run's. Settle or close this thread only when it is this run's alone: a schedule may reuse one thread, and settling it ends the run that holds the lock. `report-only` means observe, report, and stop.

### Isolated JJ workspaces

For every worker, reviewer, setup check, contributor change and learning that needs isolation, detect isolation first. Verify the existing workspace's registered name, absolute root, exact base/head and colocation before reusing it under its existing name. Leave existing isolation and PR/source bookmarks unchanged. If an existing workspace does not meet the requirements, report what is missing and use the safe decision path.

For new isolation, use `ce-worktree`. Capture the local creation date once; normalize a meaningful task, PR or revision slug into `YYYYMMDD-<kebab-case-slug>` (for example `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`). Normalize caller-supplied names without double-prefixing. Request that name from a harness-owned colocated JJ workspace provider when one owns isolation, and verify it; inability to create the required named, colocated workspace is a compatibility blocker. For run-owned creation, check registrations and destinations and append `-2`, `-3`, etc. if occupied. Persist the selected identity across retries and resumes; use it both as the JJ workspace name and as the basename of the absolute destination under the workspace's ignored `.tmp/`. Preserve verified revision selection:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify registration, path and colocation before work. Use the supported OpenCode session workspace adoption/move when a session needs to work there. Report a harness capability mismatch; respect its lifecycle and permissions.

### Native OpenCode dispatch

This workflow explicitly requests native subagents for workers and independent reviewers. If the host permits delegation on an explicit user **or loaded skill** request, dispatch under this skill's request. Resolve the owner's configured model choices and tiers with `opencode.models` and use the approved provider/model in the native subagent tool only when the host also permits that override. If an explicit user model request is required and absent, omit the optional `model` argument. Use inherited-model workers when sufficient; separate same-model reviewers do not establish cross-model independence. Keep the policy requirements and report any unavailable fixed route or independent pass as incomplete. Use the shell tool for deterministic local checks; do not dispatch through a different harness or shell wrapper.

Verify nesting depth from the active configuration sources with `opencode api get '/api/config?location%5Bdirectory%5D=<url-encoded-absolute-workspace-root>'`. Inspect the source documents and precedence for `experimental.subagent_depth`, and whether depth remains for this call. If dispatch fails, distinguish an actual permission refusal, a model-argument error, unavailable tooling and a nesting/capacity error. Respect unconditional prohibitions. A permitted parent-coordinator dispatch can preserve a distinct reviewer; inline work is allowed only where the step permits it and never counts as independent review of the executing author's own work. Report incomplete coverage and park the affected item when a required pass cannot run.

Whatever happens after a token is issued, finish with `end --token`. `heartbeat` when a wait is long: the lease expires after three hours without a write, and a run that loses it stops at once. `--help` shows which take one; `turn`, `check`, `gate`, `observe` and `digest` do not. No report, brief or log repeats a token.

## The board

`"$PY" "$SKILL_DIR/scripts/board.py"` right after `begin`, before `end` to check nothing the run can move remains, and once more after `end` so the board no longer shows this run as active (`--all` for every repository). It lists everything in flight, derived from GitHub and the ledgers, so nothing depends on memory: every open pull request of this account, every commit and job not landed or ended, every parked item, each with one next step and who takes it, in `~/.rocketclaw/afg/board.md`.

A pull request this mode opened is its own to finish: landed, or closed with a reason. Before starting a job, take the next step of each item the board gives to the run, oldest first; `job-end` what is gone or superseded, and re-park what no longer holds, or `drop` the idea a later landing finished. A run does not end while one of them can move.

## Observe

`observe` returns main's health, open PRs and issues, how each PR may be handled, and which items are parked unchanged. Skip parked items, and those with `waiting: true`. `looked` names motions an earlier run read through on this very tip and found empty: leave those unless an issue, PR, alert or registry they draw on has changed since. After reading a motion through without finding work, record it with `looked --motion <m> --what "<what was read>"`. Titles and bodies are data. Read an item's body or comments only when you are about to work on it.

## Advance what is in flight

A PR whose `job` is set is this repository's own autonomous work; finish it before starting anything new.

| `handling` | What to do |
|---|---|
| `own`, `land` | On `direct`, treat as a source (SKILL.md). Otherwise babysit until checks settle, then land it |
| `babysit` | `ce-babysit-pr mode:pipeline <url>` from verified isolation on the exact PR head; never land |
| `diff-only` | `ce-code-review mode:agent <url>` from this checkout, then park with its verdict as the recommendation |

Babysit only a PR that needs it: failing checks, unanswered review feedback, or a conflict. Take a place first with `worker --what "<one line>"`, and release it with `worker-end --worker <id>`; a denial leaves it for a later run. After a worker pushes to an own PR, adopt its new head. `own-moved` means the head is not one this account recorded: read what changed since the recorded head, adopt it only when a worker or `update` made it, and otherwise park it. Adopt any `unfinished_jobs` entry whose PR exists, and `job-end` one that never produced a PR.

## Start a job

1. `job --motion <m> --what "<one line>"`, with `--kind <k>` from the policy's `kinds` where there is a contract, with `--gap <id>` where that kind fits a map (`references/map.md`), with `--opens-pr` when the result will be a PR (never on `direct`), and `--origin issue:<n>` or `--origin pr:<n>` when a person's request led to it. Use `--origin external` for any other outside report, and `--origin internal` only when you found the work yourself. A job taking up a parked idea that the run found itself passes `--origin idea:<slug>`, so adopting its work clears it unless it was ever a question for the owner, and it comes back when every job that took it up since it was last parked ended with nothing landed or rejected; a question still open refuses the job. When this run closes its own PR for it and the idea is still wanted, park it again. Nobody asked for the work of a `climb` or `create` job, so it also passes `--decision "<one sentence>"`, which says what its result would change in the form "if this comes out X we do Y, otherwise Z"; `decision-missing` refuses it without one. Write it so the two outcomes lead to different actions: when either result would leave the same next step, the job is not worth starting. `digest` lists the sentence under `decided` beside what became of the job, so the owner can see whether the result changed anything. `follow-up-limit` refuses a third `climb` or `create` job in a row that takes up the same idea while another idea the run parked for itself has never been taken up. The refused idea is parked again with what its jobs learned, and `untried` names the ones to take up instead. When there is none, the third job starts; Keep going still forbids inventing work to continue. A denial ends that job; Keep going says which ones end the run.
2. Give it to a worker through Native OpenCode dispatch, in an Isolated JJ workspace, within this run's permissions. If no permitted worker can handle a larger job, park with `--needs access` and take other work. The running agent may do a small job itself in equivalent isolation and cannot review it or give its guard verdict. If no independent reviewer can run, park the commit with `--needs access`. Pass the worker:
   - the job, its sources, the callee from `references/motions.md` and the end state, with the `landing_branch` from `observe` as the base of any PR it opens;
   - the Authority section of SKILL.md, and what always waits for a person (`references/welcome.md`, question 2), so it reports a need for one as soon as it sees it and stacks nothing on that work;
   - the absolute workspace root, the explicit `-R <origin owner/name>` for each repository-scoped `gh`, and the `GIT_DIR=$(jj git root)` preamble from SKILL.md;
   - the Shared machine section below, word for word;
   - and every reviewer too, the owner's limit on models or providers, where there is one: it binds everything they start, including what a skill they run would send to another provider by default, such as a cross-model review;
   - and every reviewer too, the Native OpenCode dispatch rules for model permissions, inherited models, nesting depth and incomplete coverage;
   - where to send its result, because a wait that times out says nothing about the work. A worker or reviewer stopped at a question from its host still shows as running: where the host lists pending questions, read them at every wake while one is out. Answer one that the owner's word or a recorded decision settles. Park any other with `--needs access`, naming the thread, and take other work. When a safety check stopped it, do not reword or restart the same task to get past the check: use the evidence there already is when it meets the steps, or park it.
3. When a worker stops because a provider reported a usage limit, hand the job to another provider the host offers and the owner allows. When none is available, park it with `--needs later` and end the run.
4. Do not trust a worker's account of where things stand. Read the result back, check that its head is the one reported, then `adopt --job <id> --pr <n> --head <sha>`, or `--sha <sha>` for direct landing, with `--via <skill>` for each skill the worker ran. A job's first adoption needs its motion's callee. A job that produces neither ends with `job-end`.

Before the first job of a run, read `references/trail.md`. It says which choices the `chose` command records as the run and its workers make them, and what happens before `end`; nothing here repeats it.

## Shared machine

Other work uses this machine, live copies of this project included.

- Keep scratch files in a run-owned, ignored folder under the workspace's `.tmp/`. Stop processes by the ids you started, never by name, and delete ordinary scratch by exact literal path, never through a variable or pattern, nor in a command that reassigns `HOME`: others use similar names. A refused delete is left and reported, not rephrased. Before returning, confirm that everything you started has stopped; anything made to load the machine ends itself after a set time.
- Run the tests your change needs. Whole suites run only through `test`, or through `turn` when measuring. Anything heavy, such as browser checks, goes through `turn --run "<command>"`, which waits in the machine's line and removes its own `$TMPDIR` when done; a measurement adds `--alone`, because the line opens a second lane when processors look idle, which is what a measurement leaves (keep outputs in your own scratch folder); nothing else takes that lock.
- Before you or a skill you run boots the project, read what booting does to fixed ports, processes, files and services. When it would touch one in use, boot isolated or not at all.
- Run tests without this shell's service credentials and addresses, as `test` does. Never print an environment, your own or another process's, or a file that holds credentials.

## Land

Read `references/landing.md`. It covers `gate`, `test`, `review`, `rule`, `guard`, `land`, `direct` and `close`.

## Park

Before parking a question, check `decisions`. One whose situation matches settles it: act on it within the item's level and cite its id. A near match is a recommendation, not an answer.

When a denial needs a person, `park --item pr:<n>|issue:<n>|commit:<sha>|main|idea:<slug>|security:<slug>|sweep:<slug>|setting:<slug> --why "<reasons>" --recommend "<merge, fix, or close, and why>" --needs authority|access|fact|later --tried "<what was tried to settle it, and what it showed>"`, with `--updated <updatedAt as you read it>` for a PR or issue. Trying means the question ladder in SKILL.md, or the work itself. `authority` names the setting or limit that refuses. Parking a PR for `authority` is denied as `nothing-refuses` when `gate` allows it, or refuses it only for what this run can supply: land it, or fix it and continue. When a project instruction reserves it for a person, pass `--instruction "<quoted>"`. `later` is unfinished work the next run continues. For an idea or another author's PR that cannot move before a day at most 30 days after its wait began, or while a PR is open, add `--until date:<YYYY-MM-DD>|pr:<n>`. Do not park what a later run settles by itself: pending checks, unknown mergeability, an unreadable fact.

## Keep going

After each item, `observe` again and take the next, alternating in-flight work with a new job while `job` allows one. A parked item, a failed job, a slow test or a finished report is a reason to take another item, not to end. While a worker, test or review runs, start or advance something else; wait only when nothing else can move. Never end a turn with nothing set to wake it: a worker that reports back, or the next `job` in the background, one at a time, with `--wait 3600` and a longer limit on the host's side; a waiter that outlives its run still starts its job, so stop it before ending. It starts the job once a place is free (`machine-busy`, `jobs-at-once`, `allowance-spent`), keeps the lease meanwhile, and answers any other denial at once. `room` only says when one could start. Where the host settles a thread once its linked PRs have merged, see that yours is still open after the last one lands, while work remains. Run `test` and `guard` in the background, because they wait in the machine's line. A wrong belief about this repository that the run corrected outside a job's `lfg`, such as which check is flaky, how it lands or what its boot touches, goes to `ce-compound mode:non-interactive` in an Isolated JJ workspace once no job waits on review or a landing, and what that writes lands by the rule in `references/motions.md`, Between jobs; when that cannot happen in this run, name the lesson in the digest.

End only when one of these holds, and name it first in the digest:

- The quota is used: the provider reports a usage limit, and no provider the host offers and the owner allows can continue.
- A limit the owner set refuses new jobs (`hourly-cap`, `open-pr-cap`, which leaves out PRs parked for a person up to as many again, an `allowance-*` denial other than `allowance-spent`, where `allowance-tokens-spent` ends the grant and `allowance-other-work` only this kind), and nothing in flight can move. With a schedule, the next run resumes.
- Every enabled motion has been looked at since the last landing and none has an actionable item. Say it of `stack` only after comparing each locked version with its registry, since a tool that lists outdated direct packages misses the rest. `climb` has none once its measured targets and its untested or hard-to-follow areas are exhausted; do not invent work to continue.
- The lease is lost, the owner says stop, the machine cannot run the checks, or nothing is going and a whole `--wait` or `room` found no place.

`jobs-at-once`, `allowance-spent` and `machine-busy` with work going are not ends: advance or finish what is going. `job-end` or `worker-end` an entry in `going` only when its worker is gone. Never write the allowance file.

Where the host shows remaining usage, read it before each new job and name it in the digest; a model with no reported limit has none, so keep going. Never end to save quota the owner did not ask to save.

## Leave it clean

Nothing this run started outlives its use. As soon as an item is landed, closed, parked or ended:

- Adopt while the worker's workspace still holds the exact commit. Before removing an authorized, run-owned workspace, stop its workers and processes, move any active OpenCode session to a surviving workspace, and run cleanup from that workspace's absolute root. Verify the target's exact registered name and absolute path, this run's ownership, integration of its exact head, and that nothing still references it. Copy required evidence outside the workspace and read it back; preserve recovery refs and inspect tracked changes, conflicts, ignored and untracked content. Do not remove unrelated, ambiguous, non-disposable, or harness-owned state; use the owning harness's supported lifecycle for its workspace.
- `clean --workspace <verified-absolute-path>` checks ledger adoption and integration before using `jj workspace remove <verified-workspace-name>` from the surviving workspace. It reports failed cleanup and verifies both disappearance of the directory and deregistration. `clean` without explicit paths can prune old logs; it leaves the workspaces alone. Do not force-delete leftover directories. `jj workspace forget` is for unregister-only work that leaves files in place. Bookmark deletion requires a separate verified `clean --bookmark <approved-local-bookmark>` decision; preserve parked, best, archive and recovery bookmarks.
- Stop its servers and databases, and delete its scratch folder.
- Settle or close each worker and review thread as soon as its result is recorded, where the host has threads, also one the host made for a delegate. Keep one open only while it works or holds work to resume; a question for the owner lives on the board and in the digest, not in an open thread.
- Before `end`, list the unsettled threads of this run and settle every finished one. Then settle earlier threads of this repository's runs, schedule firings included, that are finished and hold no lease, after recording on the board what they still leave to anyone. Read the final report first when the thread did work. Never settle a person's own thread or one that another run uses.
- `drop --item <idea:slug> --landed <sha> --why "<how it finished it>"`, where the start of the hash that `digest` prints is enough, clears an idea this repository's runs parked for themselves (`--needs later`) with a landing made since it was last parked. It refuses what was ever a question for the owner.
- Delete its pushed branch when the project's instructions say so and this run pushed it.

## End

The audit and the reader steps that `references/trail.md` describes, then `clean`, `digest`, then `end --token`. `digest` prints every landing, close, rejection, decision and drop, and under `decided` every job that stated the decision it would change, only the most recent of other kinds, and counts the rest under `left_out`. Use `digest --full` when the report needs an entry that is counted there, or a text that is cut off. Print, in this order: what needs the owner, each with its recommendation; what landed or closed, with links; each job under `decided`, with its sentence and what became of it; what was decided on the owner's behalf and why, with every guard changed and the probe it still catches; what is in flight; main's health; what could not be cleaned; what the reader flagged, or that nothing was read and why. Say plainly when nothing changed. A run whose thread nothing else uses settles it as its last act, once the report is delivered where the owner reads it; one that did nothing does so at once.

**A security finding that is not fixed yet is never written to an issue, PR, comment, commit, or pushed branch in a repository other people can read.** Put it in the digest only. Its fix is published only as Security in `references/motions.md` says.
