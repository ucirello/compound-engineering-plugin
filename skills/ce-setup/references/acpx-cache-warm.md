# Maintain a legacy acpx npm cache

Native RocketClaw routing uses OpenCode models and subagents. This maintenance procedure applies only when the user explicitly asks to warm the npm cache for an existing acpx installation. It preserves npm's release-age and date-cutoff policies and downloads an eligible version of acpx plus the adapters associated with the newest validated release. An older policy-selected transport may fetch different adapter packages on its first run.

Ask once. Explain that it downloads the legacy npm packages into the user's npm cache now, so an existing acpx installation generally need not download them on first use. Say that npm runs any install scripts those packages declare, as it would on first use. Run it only after approval.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
