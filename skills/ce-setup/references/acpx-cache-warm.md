# Warm the npm cache for legacy ACP clients

This is optional legacy cache maintenance for users who explicitly request it. OpenCode V2 review uses `opencode.models` and native subagents, so setup does not invoke this procedure for native reviews. The legacy clients resolve acpx within tested version bounds, preserving npm's release-age and date-cutoff policies. Warming downloads an eligible transport and the adapters associated with the newest validated release. An older policy-selected transport may fetch different adapter packages on its first run.

Ask once. Explain that legacy Codex or Claude ACP clients can usually start without a download after warming. It downloads the packages now into the user's npm cache, and npm runs any declared install scripts. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
