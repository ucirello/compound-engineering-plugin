# Maintain the legacy ACP package cache

Use this only when the user explicitly asks to warm an existing legacy ACP package cache. OpenCode-native model and reviewer selection does not use it. Warming downloads an eligible acpx transport and its adapters within tested version bounds, preserving npm's release-age and date-cutoff policies. An older policy-selected transport may use different adapter packages.

Ask once. Explain that it downloads packages into the user's npm cache to avoid a later download for legacy clients, and npm runs any install scripts those packages declare. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It uses a temporary directory under the JJ workspace's `.tmp/` (local `.tmp/` outside a workspace), caches each package without starting it, and prints one line per package. Report whether every package was cached, the user declined, or a package failed to fetch.
