# Implementation Loop

Read this before the first implementation write. It decides what gets built, what proves it, and how it is committed. Work the tasks in dependency order.

## Before a unit

**Check whether it is already done.** If any part of a unit's completion depends on out-of-repo state (a console setting, DNS record, CMS object, live-system rows), that part has no JJ-derived completion signal. Decide it from the observed state of the deliverable, never from a clean tree or a tracker write, and re-apply it only when that is safe or the user has authorized it; otherwise ask or block. If the unit's entire completion signal is repository-derived and the current code already satisfies it, verify that, mark the task complete, and move on.

**Check what the plan says about existing code before relying on it.** When a claim is wrong and correcting it stays within the agreed scope, do what the plan is trying to achieve and report the correction. Report a blocker only when correcting it would change a settled decision, needs authority the run lacks, or needs input only the user can give.

**Settled decisions.** A KTD or Product Contract Key Decision carrying a `session-settled:` annotation records a decision the user already made; it is not yours to improve. A product decision's label arrives through the Key Decision whose `Governs R…` links name your unit's Rs. Still report a real defect inside a settled approach at full strength. If the decision turns out to be unworkable, that is a blocker: report it instead of working around it.

## What to build

**Build what was asked.** The plan's units and scope, or the request itself when there is no plan, define what gets built. Add a mechanism neither asked for, such as a guard, retry, fallback, validation layer, option, mode, abstraction, or support on another interface, only when an existing contract requires it or one of these holds:

- Leaving it out lets harm land before anyone catches it. Trace that the failure can actually happen here; something that notices the failure counts, while an instruction asking a person to avoid it, or to clean up by hand afterward, does not.
- Adding it later would be expensive, because it concerns stored data or its format, a public or shared interface, money, or security.

Give a mechanism that passes its smallest form. One that fails is not built: report it with the task's outcome as considered and not built, with one line on why. When you cannot tell, build it. An item the plan already lists as a non-goal stays unbuilt unless implementation turns up evidence the plan did not have; then build it and say what that evidence was. Never narrow requested behavior to fit a safeguard by delaying, gating, capping, or skipping part of what was asked. When a needed safeguard truly conflicts with requested behavior, check whether the plan or request already specified the design that carries the risk. If it did, that trade-off is decided: build it as specified and report the risk. Only a conflict the plan and request leave open is the requester's decision; stop before building either side and ask, or return it as a blocker.

When the work replaces a function, type, or module whose callers are all in this repository, update those callers and remove the old version in the same change instead of keeping it as a wrapper or alias. An interface used outside this repository, or one the plan says to keep, is an existing contract and keeps working.

**Code the plan does not mention may depend on what you change.** Before a unit is done, find the callers, hooks, and other interfaces that already use or expose the changed behavior, including ones the plan's `Files` leave out, and keep what worked through them working.

**Plan IDs stay out of written files.** U-, R-, A-, F-, AE-, and KTD-IDs mean something only to a reader who has the plan open. Keep them out of the files the work writes, including code, comments, docs, scripts, and skills. Where an ID would go, write what the requirement or decision says instead: `# allowlist read-only tools`, not `# (R7)`. In task summaries, blockers, and the final report, use the IDs the plan supplies.

## Proof

**Prove each behavior with a test that would fail without it.** Start from the existing tests for the code you will change, and prefer updating or strengthening one of them to adding a duplicate. Follow the unit's `Execution note` when it has one. Otherwise, when the behavior changes and there is a practical place to test it, write or update the test first and see it fail for the expected reason before changing production code. Capture current behavior first when you are changing code nobody has tested.

- When the behavior rests on more than one guard, also confirm after implementing that the test fails when each guard alone is removed, restoring each one afterward.
- A test must keep passing when only the implementation changes. It proves nothing when its expected value comes from the code under test, when a mock or fixture supplies the result the code should produce, or when it asserts calls between internal parts instead of what the code returns, stores, or sends across its boundary.
- Do not add a production export, flag, wrapper, or hook that only tests use when the real entry point can drive the behavior.
- Test the behavior the unit builds. Do not add scenarios for failure handling, validation, or edge cases it does not build, and do not build handling so that such a scenario can exist.
- When a test is the wrong proof, as for a rename, configuration, styling, or generated output, say why and run a check that does prove it.

If two fixes for the same failing check have not worked, stop patching: name the assumption both fixes relied on and check it.

**Record verification evidence for each unit as you go**, because the failing test cannot be observed afterward: whether behavior changed, the existing tests inspected, the tests added, changed, or used unchanged, the failure or baseline seen first, the verification run and its result, and the reason for any exception.

## UI work

This session does this check, not a worker. For UI built from a Figma design, read `references/agents/figma-design-sync.md` and dispatch a generic subagent seeded with that local prompt to compare the implementation against the design. Apply the reported fixes that hold up against the project's conventions, then compare again until only intentional differences remain. For other user-visible UI changes, check the result in a browser at desktop and mobile widths, or record that no browser tooling was available.

## Commits

Commit each unit once its tests pass. Split a unit, or join small related ones, when that makes a commit describe one complete change. Never commit while its tests fail.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and several recent subjects and bodies from the actual task's verified history head, from the absolute target workspace:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Explicit user and repository instructions and the established repository syntax take precedence; apply compatible Go guidance for clarity and structure. If there is no history, use explicit instructions and the Go guidance without inventing a repository pattern. Describe what the unit changes and why, and include relevant issue references according to the established convention.

Go source guidance (illustrative, subordinate to the repository's conventions):

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Pass the resolved message as a single argument and pass only the unit's workspace-relative literal filesets (`file:` prefixes prevent pattern interpretation). For example:

```bash
(cd "$workspace_root" && jj commit -m "$message" -- 'file:src/example.py')
```

Verify the resulting commit contains only the owned paths and that remaining WIP is still in `@`. Advance the authorized target bookmark only from its expected previous target to the verified clean commit, never onto `@` containing WIP. In PowerShell, use the workspace's absolute shell working directory and pass the full message as one string argument to the same command.

## Report

**Report the decisions that change the result.** Most choices you make where the plan or request is silent need no mention. Report a choice with the task's outcome when a reasonable implementer could have gone the other way and the other way would have changed behavior that someone using the finished work could observe. Say what your choice does, what you considered instead, and why you rejected the alternative. Write it so the requester can judge it without reading the code. Report it as a decision already made, not as a question or a blocker. A mechanism you considered and did not build keeps its one-line report under **Build what was asked**.
