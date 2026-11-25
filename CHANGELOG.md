# Changelog

Each release version here matches `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and
`skills/jewel-review/SKILL.md`.

## 1.0.0

- First standalone release of the multi-harness `jewel-review` plugin (`plugin.json`, `.claude-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`).
- Added the `jewel-review` skill covering sparse worktree setup, re-review and human-review freshness checks, stacked PR
  scoping, upfront `merge-base..master` drift and open/`APPROVED` sibling PR scanning, `§2` overview pause, `§3`
  atomic one-by-one `C`/`F`/`N`/`D`/`Q` triage, and `§5` direct GitHub draft publishing via `gh api graphql`.
- Added live model-role resolution via `https://sebastiano.dev/static/model-roles.json` (with offline fallback) across
  `roles.fast` (optional coordinator shell and parallel fact-finding), `roles.bug_hunters` (full-spectrum and 4-slice
  thematic sub-reviewers), `roles.frontier_reviewers` (cross-family Pioneer filter), and optional
  `roles.decision_models` anti-slop checks via `rock3r/publish-spec`.
- Added `references/review-checklist.md`, `references/review-style.md`, and `references/spectre-repro.md` encoding
  Jewel API/Metalava compatibility, Compose runtime and layout contracts, Swing/IJPL parity, AWT/popup matrices,
  monorepo/Bazel/Maven POM rules, real-asset Spectre visual reproduction, and honest `[AI find]` attribution.
- Added `scripts/jewel-pr-precheck.py`, a zero-dependency Python 3 deterministic diff pre-scanner with `--self-test`.
