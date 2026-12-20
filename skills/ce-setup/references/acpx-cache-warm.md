# Warm the optional npm cache for ACP tooling

This optional helper supports users who use ACP tooling separately. RocketClaw's native OpenCode model dispatch does not use this cache. Warming downloads acpx within bounded versions and its associated adapters, preserving npm's release-age and date-cutoff policies.

Ask once after an explicit cache-warming request. Explain that the command downloads the ACP packages into the user's npm cache ahead of external use, and that npm runs any install scripts those packages declare. Run it only after the user approves; if they decline, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Show those lines. A failed warm does not disable peers; their normal launch still attempts resolution under the same npm policy. In the summary, say whether every package was cached, or that the user declined, or which package failed to fetch.
