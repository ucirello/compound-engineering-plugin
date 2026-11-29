# Warm the optional ACP compatibility cache

This is only for separate ACP tooling. RocketClaw's OpenCode V2 peers use `opencode.models` and native subagents. They do not require acpx or adapters. The optional cache warmer preserves npm's release-age and date-cutoff policies and downloads an eligible transport and the adapters associated with the newest validated release. An older policy-selected transport may fetch different adapters when used by that separate tooling.

Use this only when explicitly requested. Say what it does: it downloads acpx and the Codex and Claude adapters into the user's npm cache, before separate ACP tooling uses them. npm runs any install scripts those packages declare. Run only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache without starting the package itself, using working storage under the workspace's `.tmp/` (local `.tmp/` if outside a workspace). It prints one line per package. Show those lines. In the summary, say whether every package was cached, the user declined, or which package failed to fetch.
