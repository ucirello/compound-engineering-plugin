# Routes, server, and reporting

Read this before determining test scope (workflow step 2).

## Determine the test scope

Use the absolute JJ workspace root as `workspace_root`. Run repository commands from that directory so paths are relative to the project root. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) for comparisons.

- **PR number:** use the PR file list and head ID from `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "$pr" --json files,headRefOid)`. Take paths from `.files[].path`.
- **`current` or empty:** resolve `@` to its full commit ID with `(cd "$workspace_root" && jj log --no-graph -r @ -T 'commit_id ++ "\n"')`. This includes working-copy changes.
- **Named branch:** resolve the exact local or explicitly remote-qualified JJ bookmark to one full commit ID. Check the bookmark exists; a similarly named change ID or different remote bookmark is not a substitute.

For the two JJ comparison paths, verify the repository's default bookmark and use its tracked remote target when one exists, otherwise its local target. Use a verified `trunk()` as a candidate or confirm the default against the project's instructions or the intended remote; do not assume the bookmark name or accept a fallback root as the default. For a GitHub remote, `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh repo view "$repo" --json defaultBranchRef -q '.defaultBranchRef.name')` can confirm its default bookmark name; use the intended repository's `OWNER/REPO` as `repo`. Resolve the common ancestor of the verified default and selected head with `(cd "$workspace_root" && jj log --no-graph -r "heads(::($default) & ::($head))" -T 'commit_id ++ "\n"')`, using full commit IDs for `default` and `head`. Require exactly one result, then list changed files with `(cd "$workspace_root" && jj diff --from "$base" --to "$head" --name-only)`. Inspect the summary as needed to map old and new paths for renames and deletions.

If a head or comparison base cannot be verified, report the preflight blocker. For a named bookmark or PR, confirm the served source matches the selected head before testing; report a blocker if the server would exercise another revision. Do not switch or overwrite the user's workspace. For `current`, test the server serving the current workspace.

## Map changed files to routes

Map each changed file to the route(s) that render it, then build the list of URLs to test. Read the mapping from the project's own router and directory layout, whatever its framework.

A file that many pages share, such as a layout, a stylesheet, a helper, a shared component, or a client-side controller, maps to the pages that use it. When that is more pages than the run can visit, the affected routes are the homepage and one page of each distinct kind that uses the file. Say in the summary that the others were not visited.

## Find what existing tests already cover

The goal is a short list, per affected route or flow, of the expectations the project's automated tests prove for real and the ones they leave open. The live run spends its checks on the open ones.

- **Find the tests from the project itself.** Its test configuration, scripts, and directory layout show where tests live and which runners they use. Look at every kind that can exercise these pages: unit, component, request or integration, and end-to-end specs. Tests that import the changed files, render the affected components, or request the affected routes are the starting set.
- **Read what each test asserts.** A test named for a page may assert only that it renders. Count an expectation as covered only when you can name the input the test gives and the outcome it checks.
- **A mock marks where coverage stops.** A test that replaces a real dependency, such as the network, the backend, the database, auth, or a third-party service, with a mock, stub, or fake proves the code up to that boundary. Seeded test data is not a mock. Whether the real call across it works is still open, and a live check is often the only thing that reaches it.
- **Open by default.** An expectation no test asserts is open. In a project with no tests for these pages, every expectation is open, and the run proceeds as it would have without this step.

## Determine the port and verify the dev server is running

`scripts/resolve-port.sh` resolves the port and prints it alone on stdout, so the shell call that needs it captures the value instead of a later step re-typing a printed number. Append the explicit port as an argument when you have one.

Its order: an explicit port argument; else a `--port` flag in a `package.json` dev/start script; else `PORT=` in `.env`, `.env.local`, or `.env.development`; else `3000`. Pass an explicit port when the user gave `--port N`, or when your active project instructions already in context state the dev-server port. Do not grep instruction files for one: prose mentions in docs, examples, and troubleshooting are unreliable and false-positive-prone, while config files and `.env` are trustworthy. Manual mode uses that port as-is: the user controls their own server, so do not scan for alternatives.

Run this in OpenCode's shell with the absolute tested workspace root as the working directory:

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>"
PORT=$(bash "$SKILL_DIR/scripts/resolve-port.sh") || exit 1
if lsof -i ":${PORT}" -sTCP:LISTEN -t >/dev/null 2>&1; then
  echo "Server running on port ${PORT}";
else
  echo "Server not running on port ${PORT}";
  echo "Start your dev server, then re-run:";
  echo "  Rails: bin/dev  or  rails server -p ${PORT}";
  echo "  Node/Next.js: npm run dev";
  echo "  Custom port: run this skill again with --port <your-port>";
  exit 0;
fi
```

## Test each affected page

For each affected route, use the selected driver to navigate and capture fresh rendered or interactive state.

Every affected route gets the render checks below, whatever the tests cover. Spend the interactions on the expectations the coverage read left open.

**Verify key elements:**
- Page title/heading present
- Primary content rendered
- No error messages visible
- Forms have expected fields
- No new console errors attributable to the tested flow

**Test the open interactions:** perform the action, then inspect the resulting state. A check counts only when that state was read.

**Take screenshots:** capture viewport and full-page evidence when the selected driver supports it. Materialize screenshots as local artifacts when a later workflow or report needs file paths; otherwise in-app evidence is sufficient. Put screenshot files in an ignored run directory under the tested workspace's `.tmp/rocketclaw/ce-test-browser/`.

## Human verification (when required)

| Flow Type | What to Ask |
|-----------|-------------|
| OAuth | "Please sign in with [provider] and confirm it works" |
| Email | "Check your inbox for the test email and confirm receipt" |
| Payments | "Complete a test purchase in sandbox mode" |
| SMS | "Verify you received the SMS code" |

Ask the user with OpenCode's question tool, or present numbered options in chat and wait:

```
Human Verification Needed

This test touches [flow type]. Please:
1. [Action to take]
2. [What to verify]

Did it work correctly?
1. Yes - continue testing
2. No - describe the issue
```

## Handle failures

1. **Document the failure:**
   - Capture a screenshot of the error state with the selected driver
   - Note the exact reproduction steps

2. **Ask the user how to proceed:**

   ```
   Test Failed: [route]

   Issue: [description]
   Console errors: [if any]

   How to proceed?
   1. Fix now - debug and fix the failing test
   2. Skip - continue testing other pages
   ```

3. **If "Fix now":** investigate, propose a fix, apply, re-run the failing test
4. **If "Skip":** log as skipped, continue

## Recommend regression tests

Recommend a regression test for each live finding about behavior this change added or altered that no automated test would catch breaking. A finding can be a live failure. It can also be an open expectation that passed live, since nothing would notice if it broke later. For each one, the summary names where the test belongs in the project's existing suite, at the cheapest level that exercises the real behavior, and what it would assert. When an existing test asserts the behavior that failed live, usually because a mock hid the break, also recommend `ce-compound`. The tests encoded a wrong belief, and `ce-compound` can hold that lesson as a test. These recommendations are text in the summary. This skill does not write the tests.

## Test summary

```markdown
## Browser Test Results

**Test Scope:** PR #[number] / [branch name]
**Server:** http://localhost:<port>

### Existing Coverage
- `/users`: create-form validation asserted by `[test file]`
- `/checkout`: payment submission tested only against a mocked payment client, live check needed

### Pages Tested: [count]

| Route | Status | Notes |
|-------|--------|-------|
| `/users` | Pass | |
| `/settings` | Pass | |
| `/dashboard` | Fail | Console error: [msg] |
| `/checkout` | Skip | Requires payment credentials |

### Console Errors: [count]
- [List any errors found]

### Human Verifications: [count]
- OAuth flow: Confirmed
- Email delivery: Confirmed

### Failures: [count]
- `/dashboard` - [issue description]

### Recommended Regression Tests: [count]
- `/dashboard` - [where it belongs in the suite] - [what it would assert]
- `/checkout` - [where it belongs in the suite] - [what it would assert]; the mocked test hid [what broke], so recommend `ce-compound`

### Result: [PASS / FAIL / PARTIAL]
```
