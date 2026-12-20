# One run

Every command below is `"$PY" "$SKILL_DIR/scripts/autonomous.py" <subcommand>`, run with the absolute target JJ workspace as its working directory and the assignments from SKILL.md in the same shell call. Each prints JSON. Exit 1 is a denial with `reasons`; exit 3 means a fact could not be read, which is also a denial. Use current JJ and keep local receipts and scratch beneath `.tmp/rocketclaw/afg/` in the registered default workspace; confirm the path is ignored before writing there. For commands sent to repository `gh`, set `GIT_DIR=$(jj git root)` at the absolute workspace root and specify the repository explicitly.

## Begin

Before the first unattended `begin` after changing AFG's state location, verify whether the repository has run AFG before. Inspect the previous and current state locations without modifying them. If AFG has run before, require the owner's confirmation that the previous scheduler and workers are stopped, any active lease or lock has been resolved by its holder, and the existing ledger, allowance (including expiry and remaining limits), and outstanding work have been preserved and reconciled in the current store. Read back the reconciled state in `.tmp/rocketclaw/afg/` before starting. An empty current store does not prove a fresh start. If previous state or the migration cannot be verified, report the blocker to the owner and stop before `begin`, including `begin --anyway`. Do not move, merge, clear, or recreate state automatically.

`begin` before making a branch or worktree, so a run that finds the lock leaves nothing behind. It returns a `token`; pass it as `--token` to every later command that takes one (`answer` does not). `mode: contribute` means this account is not the one these settings speak for: it cannot push here, or this is a fork of the repository that has the contract. Read `references/contribute.md` instead; nothing lands from here. `mode: blocked` means every landing waits on one parked answer and a run has already come back with nothing: tell the owner that one thing once, when `tell_owner` is true, through whatever this run may use, with its recommendation; then stop, without a board or digest. With a person here who wants other work done, `begin --anyway`. `locked` means another run is active: report its `holder` and when the lease `expires`, and stop, without a digest or a board; what the board shows in flight is that run's. Settle or close this thread only when it is this run's alone: a schedule may reuse one thread, and settling it ends the run that holds the lock. `report-only` means observe, report, and stop.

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
| `babysit` | `ce-babysit-pr mode:pipeline <url>` from a verified JJ workspace at the current PR head; never land |
| `diff-only` | `ce-code-review mode:agent <url>` from this checkout, then park with its verdict as the recommendation |

Babysit only a PR that needs it: failing checks, unanswered review feedback, or a conflict. Take a place first with `worker --what "<one line>"`, and release it with `worker-end --worker <id>`; a denial leaves it for a later run. After a worker pushes to an own PR, adopt its new head. `own-moved` means the head is not one this account recorded: read what changed since the recorded head, adopt it only when a worker or `update` made it, and otherwise park it. Adopt any `unfinished_jobs` entry whose PR exists, and `job-end` one that never produced a PR.

## Start a job

1. `job --motion <m> --what "<one line>"`, with `--kind <k>` from the policy's `kinds` where there is a contract, with `--gap <id>` where that kind fits a map (`references/map.md`), with `--opens-pr` when the result will be a PR (never on `direct`), and `--origin issue:<n>` or `--origin pr:<n>` when a person's request led to it. Use `--origin external` for any other outside report, and `--origin internal` only when you found the work yourself. A job taking up a parked idea that the run found itself passes `--origin idea:<slug>`, so adopting its work clears it unless it was ever a question for the owner, and it comes back when every job that took it up since it was last parked ended with nothing landed or rejected; a question still open refuses the job. When this run closes its own PR for it and the idea is still wanted, park it again. Nobody asked for the work of a `climb` or `create` job, so it also passes `--decision "<one sentence>"`, which says what its result would change in the form "if this comes out X we do Y, otherwise Z"; `decision-missing` refuses it without one. Write it so the two outcomes lead to different actions: when either result would leave the same next step, the job is not worth starting. `digest` lists the sentence under `decided` beside what became of the job, so the owner can see whether the result changed anything. `follow-up-limit` refuses a third `climb` or `create` job in a row that takes up the same idea while another idea the run parked for itself has never been taken up. The refused idea is parked again with what its jobs learned, and `untried` names the ones to take up instead. When there is none, the third job starts; Keep going still forbids inventing work to continue. A denial ends that job; Keep going says which ones end the run.
2. Use native OpenCode delegation when allowed by the user or this skill and by applicable instructions. Give each worker a distinct colocated JJ workspace. Check whether OpenCode already supplied isolation and who owns it; adopt it when compatible. Otherwise use `ce-worktree` from the absolute target root to select the name, create with `jj workspace add --colocate`, and verify `jj git colocation status`. Incompatible isolation is a blocker. If there is no permitted route for larger work, park with `--needs access`. The running agent may do small work in a separate JJ workspace, but may not review its own work or provide its guard verdict. Pass the worker:
   - the job, its sources, the callee from `references/motions.md` and the end state, with the `landing_branch` from `observe` as the base of any PR it opens;
   - the Authority section of SKILL.md, and what always waits for a person (`references/welcome.md`, question 2), so it reports a need for one as soon as it sees it and stacks nothing on that work;
   - the absolute workspace, the repository for every `gh` command (`GIT_DIR=$(jj git root)` and `-R <origin owner/name>` for commands that take the repository flag), and `references/commit.md` for all commit composition;
   - the Shared machine section below, word for word;
   - the permitted delegation depth and model/provider limits, which bind every worker and reviewer. Delegation permission does not grant permission to change models or delegate again. Use the inherited model when suitable; a required fixed cross-model route that is unavailable or unauthorized leaves that coverage incomplete. Report it and park when the gate requires it. Preserve the required depth and independence of review;
   - where to send its result, because a wait that times out says nothing about the work. A worker or reviewer stopped at a question from its host still shows as running: where the host lists pending questions, read them at every wake while one is out. Answer one that the owner's word or a recorded decision settles. Park any other with `--needs access`, naming the thread, and take other work. When a safety check stopped it, do not reword or restart the same task to get past the check: use the evidence there already is when it meets the steps, or park it.
3. When a worker stops because a provider reported a usage limit, hand the job to another provider the host offers and the owner allows. When none is available, park it with `--needs later` and end the run.
4. Do not trust a worker's account of where things stand. Read the result back, check that its head is the one reported, then `adopt --job <id> --pr <n> --head <sha>`, or `--sha <sha>` for direct landing, with `--via <skill>` for each skill the worker ran. A job's first adoption needs its motion's callee. A job that produces neither ends with `job-end`.

Before the first job of a run, read `references/trail.md`. It says which choices the `chose` command records as the run and its workers make them, and what happens before `end`; nothing here repeats it.

## Shared machine

Other work uses this machine, live copies of this project included.

- Keep scratch files in a folder of your own. Stop processes by the ids you started, never by name, and delete by exact literal path, never through a variable or pattern, nor in a command that reassigns `HOME`: others use similar names. A refused delete is left and reported, not rephrased. Before returning, confirm that everything you started has stopped; anything made to load the machine ends itself after a set time.
- Run the tests your change needs. Whole suites run only through `test`, or through `turn` when measuring. Anything heavy, such as browser checks, goes through `turn --run "<command>"`, which waits in the machine's line and removes its own `$TMPDIR` when done; a measurement adds `--alone`, because the line opens a second lane when processors look idle, which is what a measurement leaves (keep outputs in your own scratch folder); nothing else takes that lock.
- Before you or a skill you run boots the project, read what booting does to fixed ports, processes, files and services. When it would touch one in use, boot isolated or not at all.
- Run tests without this shell's service credentials and addresses, as `test` does. Never print an environment, your own or another process's, or a file that holds credentials.

## Land

Read `references/landing.md`. It covers `gate`, `test`, `review`, `rule`, `guard`, `land`, `direct` and `close`.

## Park

Before parking a question, check `decisions`. One whose situation matches settles it: act on it within the item's level and cite its id. A near match is a recommendation, not an answer.

When a denial needs a person, `park --item pr:<n>|issue:<n>|commit:<sha>|main|idea:<slug>|security:<slug>|sweep:<slug>|setting:<slug> --why "<reasons>" --recommend "<merge, fix, or close, and why>" --needs authority|access|fact|later --tried "<what was tried to settle it, and what it showed>"`, with `--updated <updatedAt as you read it>` for a PR or issue. Trying means the question ladder in SKILL.md, or the work itself. `authority` names the setting or limit that refuses. Parking a PR for `authority` is denied as `nothing-refuses` when `gate` allows it, or refuses it only for what this run can supply: land it, or fix it and continue. When a project instruction reserves it for a person, pass `--instruction "<quoted>"`. `later` is unfinished work the next run continues. For an idea or another author's PR that cannot move before a day at most 30 days after its wait began, or while a PR is open, add `--until date:<YYYY-MM-DD>|pr:<n>`. Do not park what a later run settles by itself: pending checks, unknown mergeability, an unreadable fact.

## Keep going

After each item, `observe` again and take the next, alternating in-flight work with a new job while `job` allows one. A parked item, a failed job, a slow test or a finished report is a reason to take another item, not to end. While a worker, test or review runs, start or advance something else; wait only when nothing else can move. Never end a turn with nothing set to wake it: a worker that reports back, or the next `job` in the background, one at a time, with `--wait 3600` and a longer limit on the host's side; a waiter that outlives its run still starts its job, so stop it before ending. It starts the job once a place is free (`machine-busy`, `jobs-at-once`, `allowance-spent`), keeps the lease meanwhile, and answers any other denial at once. `room` only says when one could start. Where the host settles a thread once its linked PRs have merged, see that yours is still open after the last one lands, while work remains. Run `test` and `guard` in the background, because they wait in the machine's line. A wrong belief about this repository that the run corrected outside a job's `lfg`, such as which check is flaky, how it lands or what its boot touches, goes to `ce-compound mode:non-interactive` in a worktree once no job waits on review or a landing, and what that writes lands by the rule in `references/motions.md`, Between jobs; when that cannot happen in this run, name the lesson in the digest.

End only when one of these holds, and name it first in the digest:

- The quota is used: the provider reports a usage limit, and no provider the host offers and the owner allows can continue.
- A limit the owner set refuses new jobs (`hourly-cap`, `open-pr-cap`, which leaves out PRs parked for a person up to as many again, an `allowance-*` denial other than `allowance-spent`, where `allowance-tokens-spent` ends the grant and `allowance-other-work` only this kind), and nothing in flight can move. With a schedule, the next run resumes.
- Every enabled motion has been looked at since the last landing and none has an actionable item. Say it of `stack` only after comparing each locked version with its registry, since a tool that lists outdated direct packages misses the rest. `climb` has none once its measured targets and its untested or hard-to-follow areas are exhausted; do not invent work to continue.
- The lease is lost, the owner says stop, the machine cannot run the checks, or nothing is going and a whole `--wait` or `room` found no place.

`jobs-at-once`, `allowance-spent` and `machine-busy` with work going are not ends: advance or finish what is going. `job-end` or `worker-end` an entry in `going` only when its worker is gone. Never write the allowance file.

Where the host shows remaining usage, read it before each new job and name it in the digest; a model with no reported limit has none, so keep going. Never end to save quota the owner did not ask to save.

## Leave it clean

Nothing this run started outlives its use. As soon as an item is landed, closed, parked or ended:

- `clean` reports landed workspaces for retirement and expires old check logs. Test, reproduction and preview workspaces are retained with their printed paths for evidence and safe retirement. Stop workers and their processes, move any session to a surviving absolute workspace root, and follow `ce-worktree` retirement: confirm authorization, identity, ownership, and required integration; preserve recoverable revisions and copy/read back evidence outside the target. Inspect tracked changes, conflicts, ignored and untracked files before `jj workspace remove`; verify both deregistration and path absence. Retain and report any failure. Use `jj workspace forget` only when the intended outcome is unregistering while keeping the files. Leave source and PR bookmarks intact.
- Stop its servers and databases, and delete its scratch folder.
- Settle or close each worker and review thread as soon as its result is recorded, where the host has threads, also one the host made for a delegate. Keep one open only while it works or holds work to resume; a question for the owner lives on the board and in the digest, not in an open thread.
- Before `end`, list the unsettled threads of this run and settle every finished one. Then settle earlier threads of this repository's runs, schedule firings included, that are finished and hold no lease, after recording on the board what they still leave to anyone. Read the final report first when the thread did work. Never settle a person's own thread or one that another run uses.
- `drop --item <idea:slug> --landed <sha> --why "<how it finished it>"`, where the start of the hash that `digest` prints is enough, clears an idea this repository's runs parked for themselves (`--needs later`) with a landing made since it was last parked. It refuses what was ever a question for the owner.
- Delete its pushed branch when the project's instructions say so and this run pushed it.

## End

The audit and the reader steps that `references/trail.md` describes, then `clean`, `digest`, then `end --token`. `digest` prints every landing, close, rejection, decision and drop, and under `decided` every job that stated the decision it would change, only the most recent of other kinds, and counts the rest under `left_out`. Use `digest --full` when the report needs an entry that is counted there, or a text that is cut off. Print, in this order: what needs the owner, each with its recommendation; what landed or closed, with links; each job under `decided`, with its sentence and what became of it; what was decided on the owner's behalf and why, with every guard changed and the probe it still catches; what is in flight; main's health; what could not be cleaned; what the reader flagged, or that nothing was read and why. Say plainly when nothing changed. A run whose thread nothing else uses settles it as its last act, once the report is delivered where the owner reads it; one that did nothing does so at once.

**A security finding that is not fixed yet is never written to an issue, PR, comment, commit, or pushed branch in a repository other people can read.** Put it in the digest only. Its fix is published only as Security in `references/motions.md` says.
