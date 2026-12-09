# Warm the npm cache for cross-model peers

This optional legacy ACP cache operation preserves npm's release-age and date-cutoff policies. Warming downloads an eligible transport and the adapters associated with the newest validated release. An older policy-selected transport may fetch different adapter packages on its first run. RocketClaw's OpenCode-native model discovery and subagents do not use ACP.

If the user requests legacy cache warming, ask once. Explain that it downloads the legacy client and adapters into the user's npm cache so another ACP client can reuse them, and that npm runs their declared install scripts. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
