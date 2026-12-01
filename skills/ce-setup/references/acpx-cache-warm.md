# Warm the compatibility npm cache

This optional compatibility utility serves users who independently use acpx for Codex or Claude. RocketClaw resolves and runs its cross-model peers natively in OpenCode. The cache utility resolves acpx within tested version bounds, preserving npm's release-age and date-cutoff policies. Warming downloads an eligible transport and the adapters associated with the newest validated release. An older policy-selected transport may fetch different adapter packages on its first run.

Ask once. Say first what it gets the user: their separate acpx tooling can usually start without a download on first use. Then say in plain words what it does: it downloads the packages to the user's npm cache now, and npm runs any install scripts those packages declare, as it would on first use. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It uses a workspace-local `.tmp/` scratch directory (or local `.tmp/` outside JJ), installs each package into npx's cache without starting the package itself, and prints one line per package. Show those lines. A failed warm does not affect native peers. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
