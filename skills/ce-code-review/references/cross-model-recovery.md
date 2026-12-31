# Native cross-model recovery

Keep all attempts inside the original deadline and account for each native launch. Use trusted native terminal outcomes, never a progress receipt or the worker's own identity claim.

- **Did not run:** if model discovery or a specific recipient fails before dispatch, try at most one separately authorized, disclosed, attestably different recipient when no fixed recipient/model was specified. Shared delegation/depth/model-override denial is not recipient-specific. If still unavailable, dispatch one permitted inherited-model `adversarial-reviewer`; record `in-process-fallback` on usable return, otherwise `not-run` with the reason. An explicit fixed recipient is never silently substituted.
- **Started and overloaded or rate limited:** retry the same authorized model and variant once within the remaining deadline, after collecting the failed launch. If the retry also fails, use one permitted inherited-model adversarial reviewer. Do not retry a successful empty findings array.
- **Other post-launch timeout, failure, malformed return, or receipt failure:** stop unfinished work through native controls. Record `failed` or `no-usable-output`. On focused depth, run one permitted inherited-model adversarial fallback because that path needs a usable independent read; if it also fails, mark Not ready and explain the missing lens. The full path keeps the rest of the roster and names the gap. Never fold incomplete, untrusted, or duplicated artifacts.

Keep the native terminal attribution and the normalized artifacts in the private run directory. On any exit, collect or stop launched work; preserve the review receipt and its Coverage rather than deleting evidence.
