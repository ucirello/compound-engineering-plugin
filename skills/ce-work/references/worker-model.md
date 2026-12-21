# OpenCode model and delegation routing

Use this reference to check actual OpenCode capability against the intent resolved in `execution-engines.md`.

Use OpenCode's model catalog (`opencode.models`, or the supported `opencode models` shell command) to verify exact configured identifiers and the native subagent tool's advertised options. The catalog does not grant override permission. For ordinary delegated work without a requested route, pick the configured role model or tier first; otherwise choose a balanced mid-tier worker for fully specified independent units, and inherit the session model for ambiguous, investigative or cross-subsystem units and when the parent is already on mid-tier or cheaper. Carry configured reasoning requirements and only pass supported authorized options. If no exact identifier or variant can be verified, record it as unresolved; don't infer identity from a prompt.

Check three separate conditions before launching:

1. **Delegation permission.** This skill requests a native subagent for units requiring a worker and for safe parallel waves. This satisfies a user-or-skill rule. An unconditional higher-priority prohibition, permission denial or missing tool still applies. Shell is for model discovery and JJ/checks only; never bypass a restriction with another launcher.
2. **Model-override permission.** Use the native `model` argument only when authorized. Inherit the session model when permitted and suitable. Inherited execution can satisfy a required exact model only when that serving identity is verified and the other requirements (including any independence requirement) hold. An independent context alone does not prove different-model coverage.
3. **Effective depth/capacity.** Consult discovered OpenCode configuration sources for this workspace and their precedence, and account for current nesting. Distinguish nesting/capacity, a disabled or missing tool, a denial, and an invalid model argument by actual evidence. Do not retry a denial or evade a depth limit. Leave temporary capacity waits queued within the run's bound. An optional invalid model argument can be corrected once to an allowed inherited route before launch.

