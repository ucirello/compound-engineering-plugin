# Capture depth

An interactive capture defaults to **Full**. When the current context is near its limit, keep Full by handing the capture to one fresh native OpenCode reviewer. Do not ask the user to choose depth.

## Interactive Full under context pressure

1. Discover the native OpenCode subagent tool and select a fresh general-purpose reviewer able to load skills and write the capture. Read the source session ID with the shell (`printenv OPENCODE_SESSION_ID`). Resolve the intended absolute workspace root with `jj workspace root`. Pass the source session's known title, the absolute path to the existing learning if known (otherwise `none`), and one sentence naming the topic. Do not construct or pass a transcript digest.
2. Launch one reviewer, with that workspace as its working directory if the tool supports it. Tell it to load `ce-compound` and run `mode:non-interactive depth:full`, using the supplied source session ID, title, workspace root, existing learning path, and topic. The supplied session is its primary evidence; it must export it through OpenCode as described in `references/session-history.md`. The reviewer owns the capture through validation and returns its terminal report and written paths plus any details needed for the interactive consent steps. It must neither ask questions nor delegate another capture.
3. Relay the reviewer's report and paths, and handle the usual interactive consent steps in `references/report.md`. Do not run Full again or re-edit the learning. A completed reviewer report of `Documentation skipped` is a valid result; relay its reason.

Use **Lightweight** under interactive context pressure only if the native OpenCode subagent tool is unavailable, the reviewer launch is actually denied, or OpenCode rejects the launch because subagent nesting depth is exhausted. Say which occurred and advise retrying from the same originating session. Do not infer denial from an unloaded tool or infer exhaustion from being a subagent. Correct a pre-launch argument error once.

If the source session cannot be identified before launch, report that Full is blocked. If a reviewer starts, wait for its result and relay any Full blocker, including failure to read the source session through supported interfaces. Neither source-session failure permits Lightweight. Do not start a second capture or re-edit the reviewer's learning.

## Non-interactive depth

`mode:non-interactive depth:lightweight` runs Lightweight directly. `mode:non-interactive depth:full`, or non-interactive with no depth token, runs Full, including session history. Non-interactive calls never use the interactive delegation route and never ask questions. Honor the requested depth; report any degraded coverage or blocker. Unknown or multiple `depth:` tokens, or any `depth:` token without non-interactive intent, produce the non-interactive failure report ending with `Documentation skipped`.
