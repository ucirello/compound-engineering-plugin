# Native cross-model recovery

Keep the original native session ID, scope, authorized provider/model/effort and shared wall-clock deadline in working state. Each fresh attempt gets its own receipt. No retry rewinds the deadline or bypasses a tool denial.

| Outcome | Recovery and Coverage |
| --- | --- |
| Conditions not met, provider disabled, or route not discovered | Record `not-run` and the actual reason. If independent delegation is available, run the native adversarial fallback on the same brief. |
| Delegation denied, depth exhausted, override forbidden, or native collector unavailable | Record the specific blocker. Use the inherited model only if independent delegation and collection are still allowed and the lens does not require a specific route. Name missing cross-model coverage. |
| Correctable invocation or provider preflight error | Correct once for the same verified route and scope; stop on a repeated error or deadline. A denied permission is not a correctable invocation error. |
| Explicitly unavailable model or effort | Report the refused value. For default routing only, one discovered compatible replacement within the already approved route is allowed, with a new disclosure before launch. Never replace a user/configured pin. |
| Transient transport failure, rate limit, or overload | One retry if the same route and remaining deadline allow it; stop or reap the failed launch first. Never conceal a different recipient behind a retry. |
| Started, but invalid/incomplete artifact, error, or timeout | Stop any active child and report `no-usable-output` or `failed` as applicable; an acknowledgment or empty malformed response is not a pass. If no usable independent artifact exists and native fallback can still be bounded, dispatch it once. |

When a fallback returns a valid result, record `in-process-fallback` and put its output in the normal reviewer returns. It supplies an independently dispatched context, not cross-model corroboration. If neither route returns usable evidence, mark the adversarial lens incomplete; a required lens or explicitly required cross-model route that did not run prevents a Ready verdict and a complete agent-mode result. A valid peer result with unverified model independence is attributed evidence only; report unverified independence, and treat an explicit independent cross-model requirement as unmet. Never run a second completed review of the same adversarial brief to manufacture agreement.
