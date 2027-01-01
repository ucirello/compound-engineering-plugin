# Working With Subagents

Read this before dispatching any worker. `SKILL.md` settles who writes the code. This file decides when a worker helps, what to tell it, and how its work gets back into the branch.

## When to use workers

**Run units in parallel when they are independent and each is large enough that working on them together finishes sooner.** That spends more tokens to save time, which is the intended trade. Run every other unit inline in this context: a chained unit gains no time from a worker, and a small one costs more to brief than to build. When this context is crowded enough that a clean window would materially help a chained unit, give it a fresh worker.

Units are independent only when nothing they need is still being built and nothing they write is shared. Look past the plan's `Files`: shared types and interfaces, migrations, lockfiles, generated output, registries, config, and a single dev server, database, or browser all count. Settle a doubt by reading the code. Hold back only the units that contend, and dispatch the rest together in one response, at most about 5 at a time.

**Workspaces.** Use the detection, naming, creation, and adoption rules in `references/workspace-setup.md`. Give isolated workers the absolute workspace root and exact verified base ID. A worker checks its JJ registration, colocation, and `@-` before touching files, and blocks on mismatch. Uncommitted work never reaches an isolated copy. Without isolation, and only if isolation was not required, dispatch from a verified committed base and assign each file and shared surface to one owner. Shared workers must not run JJ mutations or change shared state. Wait for the entire batch before integrated tests or commits.

## Which model a worker runs on

Prefer an OpenCode agent configured with a mid-tier model for a unit whose plan leaves no design choice open and changes no shared contract. Mid-tier means one general-purpose tier below this session's, never its smallest or fastest. Otherwise inherit the session model. When an optional model choice is refused, retry once with inheritance. If the mid-tier worker cannot finish or its code fails verification, give the unit, changes so far, and its report to a fresh worker on the session model for one recovery attempt.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

## Dispatch

Use OpenCode's listed generic implementation or read-only research subagent as appropriate. Verify model assignments against the native catalog and set model or reasoning only when the interface supports it and its rules permit; otherwise prefer the configured worker or inherit. An unavailable mandatory assignment blocks the unit. Permission to delegate is separate from model and reasoning settings or configured delegation depth. Give each worker one unit and keep its session ID for recovery on that unit. Correct a rejected call once; retry a capacity refusal once after a completion event. Run inline only for a logistical failure and when the assignment permits. Record the session ID, actual model if reported, assigned base and paths, result, and evidence gaps; failed or unverified coverage stays open.

A worker does not see this conversation. Give each worker:

- The plan path and a **bounded unit packet**: the unit's section, the Goal Capsule, the Definition of Done, the Verification Contract entries that apply, the R/F/AE/KTD text it cites, and any Product Contract Key Decision whose `Governs R…` links name the unit's cited R-IDs. Do not send "read the whole plan". A downstream worker may narrow that unit and authority, never broaden either.
- The user's stated limits from this run that bear on the unit, in the user's words, including limits the plan does not record. Where the plan and a user limit conflict, the limit wins and the worker reports the conflict.
- Include the active unit's prototype source citations with their qualifications about locality, availability, and the authority of requirements. Instruct the worker to inspect accessible, explicitly cited prototype decisions and selected screens or states before implementing the affected behavior, including when those sources are in another worktree. Keep edits and tests inside the assigned workspace.
- The text and citation of each RocketClaw pack rule matched to its files, with the resolver's `citation_rule` and the `extends` of every root that has one, given as team rules to honor that never widen the unit.
- The **What to build** and **Proof** sections of `references/implementation-loop.md`, verbatim.
- The answer to any question about the unit already settled in this run.
- What to do when a step is blocked. When the harness refuses an action or the environment cannot run a step, the worker holds that step and whatever depends on it, does not reach the same result by another route, keeps its finished edits in place, finishes the rest of the unit, and reports.
- No canonical commits: this session makes the commits and runs the authoritative tests. A worker may run its own unit's focused tests. It may commit only on its own branch, when the host hands results back that way.
- What to report: the files it changed, the unit's verification evidence, and whatever did not go as briefed, meaning each action refused, step held, thing left unverified, or change outside the unit's files. The evidence cannot be recovered from the tree afterward.

## Bringing work back

Integrate one unit at a time, in dependency order. Inspect actual changes using `jj diff --from <verified-base> --to <worker-result>` from the canonical workspace when both revisions are available there. Check ownership and actual paths, run tests on the integrated result, commit, then reassess pending results. A clean integration does not prove compatibility. When results collide or a worker edits outside its unit, stop parallel dispatch and finish the affected units serially.

Retire a workspace only when authorized, owned by this run, and integrated. Follow `ce-worktree` retirement: stop workers, move sessions to the surviving workspace, preserve receipts and recovery evidence, and inspect JJ status and the on-disk inventory for untracked and ignored files. Block on unaccounted data or unsure ownership. Run `jj workspace remove` from the verified absolute surviving workspace root, then check that the registration and directory are gone. `jj workspace forget` only unregisters and keeps the files.

Commit or revert only changes you can attribute to a worker. A change no worker accounts for may be the user's: preserve it and stop to reconcile.

A step a worker reported as held, refused, or unverified keeps the unit open. Retry it yourself only when your permissions and the user's limits allow, and not by a route the worker was told to avoid. Otherwise report it as a blocker. When a worker omits its evidence, recover what the tree allows and mark the rest unverified.
