# Warm the npm cache for ACP compatibility

RocketClaw uses OpenCode native model selection and subagents. This compatibility cache helper applies only to an explicit request to prefetch ACP packages for a separate legacy environment. Warming downloads an eligible transport and the adapters associated with the newest validated release, preserving npm's release-age and date-cutoff policies. An older policy-selected transport may require other adapters.

Ask once before downloading the packages into the user's npm cache. Explain that npm runs any declared install scripts. Name a package such as acpx alongside that description. If the user declines, fetch nothing.

On approval, run the health script with `--warm-acpx` in place of `--version VERSION`, using the same `SKILL_DIR` as Step 2:

```bash
SKILL_DIR="<absolute path of the directory containing the ce-setup SKILL.md>";
bash "$SKILL_DIR/scripts/check-health" --warm-acpx
```

It installs each package into npx's cache, without starting the package itself, and prints one line per package. Its disposable work directory is under local `.tmp/`. Show the result for each package. Cache state does not affect RocketClaw's native reviewers.
