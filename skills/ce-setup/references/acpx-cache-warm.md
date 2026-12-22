# Warm the npm cache for cross-model peers

This is a compatibility utility for users who explicitly request warming their npm cache for a separate ACP installation. OpenCode-native peers use the models configured in OpenCode and do not use or need this cache. The utility downloads eligible ACP packages within tested version bounds, respecting npm's release-age and date-cutoff policies.

Ask once. Explain that warming downloads acpx and its Codex and Claude adapters into the user's npm cache so a separate installation can reuse them, and that npm runs any install scripts those packages declare. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
