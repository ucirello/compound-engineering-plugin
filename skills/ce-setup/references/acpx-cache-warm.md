# Warm the npm cache for cross-model peers

This optional maintenance is for a separate legacy ACP installation. RocketClaw selects models and delegates in OpenCode V2. Warming downloads an eligible transport and the adapters associated with the newest validated release, respecting npm's release-age and date-cutoff policies. An older policy-selected transport may fetch different adapter packages on its first run.

Ask once. Explain that this downloads the legacy ACP transport and adapters (such as Codex or Claude) into the user's npm cache to avoid a download at first use. Say that npm runs any install scripts those packages declare, as it would on first use. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
