# Routes, server, and reporting

Read this before mapping changed files to routes (workflow step 3). It carries how to map files to routes, how to read existing test coverage, the port and server commands, what to check on each page, the two human-facing prompts, and the summary format.

## Determine the changed files

For a PR, query the PR from the target JJ workspace's absolute root:

```bash
(cd "$workspace_root" &&
  GIT_DIR=$(jj git root) &&
  GIT_DIR="$GIT_DIR" gh pr view "$pr_number" --json files -q '.files[].path')
```

For `current`, no scope argument, or `--port` alone, use `head_rev='@'`. For a supplied bookmark, resolve the exact bookmark and set `head_rev` to its full commit ID. The diff runs from the common ancestor to the selected head, excluding changes only on `main`:

```bash
(
  cd "$workspace_root" || exit 1
  main_id=$(jj log --no-graph -r 'exactly(main, 1)' -T 'commit_id ++ "\n"') || exit 1
  head_id=$(jj log --no-graph -r "exactly($head_rev, 1)" -T 'commit_id ++ "\n"') || exit 1
  jj diff --from "exactly(fork_point($main_id | $head_id), 1)" --to "$head_id" --name-only
)
```

If the PR query fails, a revision cannot be resolved uniquely, or there is no unique merge base, report the scope blocker rather than substituting a different ref or reporting an empty test scope.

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

```bash
cd "$workspace_root" || exit 1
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

**Take screenshots:** capture viewport and full-page evidence when the selected driver supports it. Materialize screenshots as local artifacts when a later workflow or report needs file paths; otherwise in-app evidence is sufficient. Put screenshot files under the target workspace's ignored `.tmp/` directory using absolute paths.

## Human verification (when required)

| Flow Type | What to Ask |
|-----------|-------------|
| OAuth | "Please sign in with [provider] and confirm it works" |
| Email | "Check your inbox for the test email and confirm receipt" |
| Payments | "Complete a test purchase in sandbox mode" |
| SMS | "Verify you received the SMS code" |

Ask the user with OpenCode's blocking question capability, or present numbered options and wait if that capability is unavailable or errors:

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

**Test Scope:** PR #[number] / [bookmark or current change]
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
