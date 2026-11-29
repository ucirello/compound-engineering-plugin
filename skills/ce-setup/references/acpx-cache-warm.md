# Warm the npm cache for cross-model peers

RocketClaw uses OpenCode-native model routing; its cross-model peers do not require ACP packages. This retained utility is for explicit requests to warm a legacy npm cache only. It downloads a transport within tested version bounds and the adapters associated with the newest validated release, preserving npm's release-age and date-cutoff policies.

Ask once. Explain that warming downloads the legacy transport and adapters into the user's npm cache so legacy tools may avoid a first-use download. Say that npm runs any install scripts those packages declare, as it would on that first use. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
