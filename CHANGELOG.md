# Changelog

Each release version here matches `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
`skills/jewel-review/SKILL.md`, and `skills/jewel-babysit-pr/SKILL.md`.

## 1.5.1

- **Hardened `§2` / `§3` discipline & repeat-round triage (`SKILL.md`):**
  - Restricted the Round 2+ origin split (`§2.2`) to a 1-line count/topic tally and forbade `"batch them?"` /
    `"handle them together?"` offers in `§2` when validated suspects remain.
  - Added `§4` tracking for acknowledged non-actionable external/merge-bot blockers (suppressing repeat reminders
    until state changes) and counted prior rounds touching the same class in `§1.3`/`§1b.4` to trigger Systemic
    Cluster redesigns upfront.
  - Required resolving verifiable repo/git facts upfront via `roles.fast`, banned catch-all `"minor polish"`/`"a few
    cleanups"` bundling even within one file, required proposing the single best fix directly when no real design
    trade-off exists, documented `jewel-pr-precheck.py --diff-file <path>`, clarified inline `nl -ba` anchor checks
    vs. delegated source reads, and mandated silent no-op ticks on scheduled watch checks.
- **CLI, prose & test checklist fixes (`SKILL.md`, `review-style.md`, `review-checklist.md`, `spectre-repro.md`):**
  - Replaced invalid `--network inference` with `--network provider-only` (`SKILL.md`, `README.md`), required unique
    retry `--work-log`/`--report` paths and `>= 300s` workhorse timeouts, and required read-only sandbox prompts
    forbidding Gradle/Bazel/test runs inside isolated reviews.
  - Kept release versions, issue IDs, PR numbers, and commit hashes unbackticked in prose, advised short 1–2-sentence
    opening paragraphs to avoid 4-backtick churn, banned unrequested *"previous fixes look clean"* `review.body` recaps,
    and required fenced ```` ```markdown ```` blocks for pasteable `review.body` text.
  - Flagged production changes that widen resource/listener lifetimes solely for simplified tests (`review-checklist.md`
    §7) and clarified paused-clock/animated WebP captures vs. deterministic layout proof for dynamic 1-frame layout bugs
    (`spectre-repro.md` §1).
- **Linter & evals (`jewel-review-lint.py`, `evals/evals.json`):**
  - Added `GRAB_BAG_BUNDLE_RE` in `--mode triage` (with positive and negative self-tests) and Eval #15.

## 1.5.0

- **Causality clarity, hypothesis checks & sibling-PR thread coverage (`SKILL.md`, `review-checklist.md`,
  `review-style.md`):**
  - Require upfront causality signals on every `§3` item (**PR regression / new-code bug** vs. **PR edit masking a
    pre-existing bug/diagnostic** vs. **untouched pre-existing bug**), Round 2+ origin splits in `§2`, and surfacing
    pre-existing wiring omissions inside the PR's target mechanism in `§3` instead of burying them as out-of-scope FYIs.
  - Added hypothesis-driven verification before flagging surprising inverse scaling, guards, or compensating
    transforms, plus calling out unexpected/sloppy code directly (such as inline `for` loops inside `@Test` bodies).
  - Required querying inline `reviewThreads` / `pulls/<n>/comments` across related sibling PRs upfront, inspecting
    overlapping sibling diffs before `§3`, filtering already-fixed stack items before follow-up captures, and keeping
    findings active when a clean git merge still leaves a defect live in new or untouched code.
- **Technical checklist, visual reproduction & publishing fixes (`review-checklist.md`, `spectre-repro.md`,
  `SKILL.md`):**
  - Focused API dump checks on Metalava and `//tools/apiDump` via Bazel, exempted `@ApiStatus.Internal` / pre-EAP
    internal interfaces from compatibility shims, flagged `const val` ABI leakage inside `private`/`internal`
    `companion object`s, scoped `## Release notes` strictly to Jewel library consumers, generalized Swing↔Compose
    scaling / `ScaleContext` / live zoom cache checks, and replaced the stale `runCatching` SafePush claim with
    `rethrowControlFlowException(e)` + active inspection-profile verification.
  - Triggered visual repros for intentional/ambiguous pixel changes and misrendering tests, allowed isolated
    off-screen real-pipeline renders for static Swing/Java2D bugs, enforced versioned `-v2.png` filenames, isolated `§2`
    fix-verification captures from `§3`, and banned placeholder upload URLs in `§3`.
  - Preserved full reload/Coordinator/visual discipline on `"new push"` and watch-triggered deltas, required
    `headRefOid` + metadata refreshes in `§5.1`, mandated `--body-file` (or single-quoted heredocs) for all `gh`
    comments/reviews, silenced handoff noise on verified-fixed threads, separated dedicated redesign counter-checks,
    and documented sparse-worktree git/Bazel/Pioneer hygiene and daemon-safe cleanup.
- **Linter & evals (`jewel-review-lint.py`, `evals/evals.json`):**
  - Aligned `--mode triage` to check `Suggested fix:`/`Suggested options:` prose against the inline backtick budget,
    rejected placeholder remote media URLs in `§3`, made `--mode triage` linting default, and added Evals #13–#14.

## 1.4.0

- Added the **`jewel-babysit-pr` skill** (`skills/jewel-babysit-pr/SKILL.md`, `references/ci-and-rebase.md`, and
  `references/review-response.md`) to monitor and shepherd already-open Jewel and Jewel-adjacent IntelliJ Platform PRs
  while referencing the target checkout's `pull-request.md` contract without duplicating it.
- Encoded **Jewel CI diagnosis and fork rerun procedures**: `headRefOid`-anchored polling, ANSI-stripped failed job log
  inspection via `databaseId`, PR-regression vs. `master`-flake/infra classification, CI blind-spot handling for
  Gradle-excluded targets (`requires-display` / `jewel-ide-e2e` vs. headless `jps_test` targets), upstream
  version-bump Metalava drift, and re-triggering CI on fork PRs via `<upstream-remote>/<baseRefName>` rebase or
  no-edit amend + `--force-with-lease`.
- Encoded **review-feedback triage, local validation, and re-review orchestration**: source-first verification against
  Jewel/IJPL/Compose, empirical failing-test reproduction (defaulting Spectre to injected AWT events and guarding only
  AWT `Robot` runs), anti-bloat / anti-infinite-loop guardrails, local-until-approved validation recaps and draft
  replies prior to pushing, try-push-first auth handling, PR description/review-guide hygiene, and explicit
  `gh pr edit --add-reviewer` re-review requests after pushing.

## 1.3.1

- Assigned visual reproduction to **one serialized Visual Repro subagent** (`roles.workhorses`, fallback
  `roles.bug_hunters`) queued sequentially (`SKILL.md`, `references/spectre-repro.md`, `README.md`), preventing
  inline Coordinator harness authoring and builds during upfront triage and `§3` redos.
- Added a High-SNR **Reproducibility Drop Filter** (`SKILL.md` `§1b.3` and `references/review-checklist.md`) to drop
  non-critical suspects requiring contrived race hooks, sleeps, or invalid caller inputs unless they risk data loss,
  security exposure, or plausible production failures.
- Added cross-round `SKILL.md` / `references/` reload guidance on PR updates, compactions, or restarts (`SKILL.md`
  `§1.3`), reinforced isolating temporary repro harnesses outside tracked PR files (`references/spectre-repro.md` `§5`),
  and updated `evals/evals.json` (Eval #2 + Eval #12).

## 1.3.0

- Automated **Systemic Cluster redesign & counter-check upfront before `§2`**: when `§1b.4` detects a repeat-patch
  cluster, synthesize canonical redesign options, counter-check them privately across a distinct model family, fold in
  all corrections cleanly, consolidate shared-root symptoms into one unified architectural item/thread, and pitch a
  concise **high-level design + invariant proof** (no full-file patch code dumps or broken unedited drafts).
- Refined **`§1b`, `§2`, `§3`, and Spectre triggers** (`SKILL.md`, `spectre-repro.md`, `review-style.md`):
  - Default `roles.frontier_reviewers` passes to `medium` reasoning effort and non-failing providers.
  - Added an explicit **"When NOT to Trigger"** rule in `spectre-repro.md` §1 (never capture deterministic crashes,
    exceptions, or mock error-text boxes); clarified branch rebases do not skip frontloaded visual repros, and
    mid-triage missing-visual requests launch immediately onto the background runner.
  - Banned offering to skip `§3` when validated suspects remain (`§2.5`), banned advancing on ambiguous non-shortcut
    shorthand (`y` = *"why"*), grounded subtle timing/concurrency/OS defects in concrete real-world triggers upfront,
    banned `...`-glued disconnected slices hiding causal hops, and preferred tight `Before` or compact unified
    ```` ```diff ```` slices in chat over large duplicate `Current`/`Suggested fix` blocks.
- Fixed **`jewel-review-lint.py`** false positives and tightened `§5` guidance: allowed bolded `**Anchor:**` lines,
  excluded the full Issue #1 5-item legend (including `*(Free-form...)*` tail) from prose backtick budgets, checked
  tight bullet lists item-by-item in both `--mode triage` and `--mode comment` rather than as one mega-paragraph, and
  clarified CLI-submitted overarching `review.body` verdicts + fork-PR thread-resolve permissions.

## 1.2.1

- Generalized `1.2.0` workflow, tone, ambient-state workaround smell, and style rules across `SKILL.md`,
  `references/review-style.md`, `references/review-checklist.md`, and `evals/evals.json` so guidance reads as durable
  general principles rather than overfitting to single-PR examples.

## 1.2.0

- Added a **Systemic Cluster & Adversarial Redesign Counter-Check** step (`§1b` step 4, `§2` item 4, `§3`, and
  `review-checklist.md`): detects `>= 2` rounds patching the same class/invariant or `2+` findings sharing one root
  state boundary, audits all call orders/siblings in `HEAD` for canonical redesigns, and requires an isolated
  distinct-family counter-check (`pioneer` or separate frontier agent) to stress-test architectural proposals before
  recommending them.
- Refined `§3` triage clarity (`SKILL.md`, `review-style.md`, `jewel-review-lint.py`): bare code slices in chat triage
  must show the exact current PR code (`Before`), any suggested `After` goes in a separate explicitly labeled block,
  minor pattern bundling excludes unrelated cross-file cleanups, and prose keeps backticks on real Kotlin symbols
  rather than stripping them to game backtick limits.
- Refined `§5` GitHub drafting & tone (`SKILL.md`, `review-style.md`, `review-checklist.md`, `jewel-review-lint.py`):
  added hybrid attribution (`[AI+human find]` and `**[Human insight]**`), cut timid AI hedging in favor of direct
  engineering feedback, strengthened ambient/shared mutable workaround detection (`ThreadLocal` flags, mutable
  singletons, static caches), banned `// Before` slices and redundant top-level `review.body` summaries (keeping
  non-diff PR asks out of `PENDING` review bodies), and enforced end-placed, exact-anchor ```` ```suggestion ```` blocks.

## 1.1.0

- Added `skills/jewel-review/scripts/jewel-review-lint.py` (`--mode triage|comment|spectre`) to lint `§3` triage
  cards, `§5` GitHub comments, and Spectre harness/caption output deterministically, plus `skills/jewel-review/evals/`
  hillclimbing scenarios.
- Added an optional `roles.workhorses` `pioneer` pre-post draft sanity check (`§5` step 6) alongside
  `jewel-review-lint.py --mode comment` before submitting `PENDING` GitHub reviews.
- Updated `§3`–`§5` triage and attribution rules: omit `[AI find]` and AI-assigned severity badges
  (`[Critical]`–`[Low/Nit]`) during human-facing `§3` triage (ranking higher-impact items internally while leaving
  severity and blocking vs. `Nit:` decisions strictly to the human's `C`/`F`/`N` choice, keeping only `[Unverified]`
  for unverified OS/Windows/monorepo claims), record provenance + decision in `§4`, and prefix `[AI find]` /
  `[Unverified AI find]` at the start of GitHub comments in `§5` (unless substantially reframed by a human).
- Tightened Coordinator vs. `roles.fast` separation (routing both `§1b` exploration and all `§3` codebase follow-ups to
  `roles.fast`), added non-blocking background Spectre queueing with persistent per-PR temp asset retention
  (`$TMPDIR/jewel-review-<pr>-visuals`) until worktree teardown, enforced upfront cross-stack thread/comment fetching
  and two-way beyond-parity checks on parity/rewrite PRs, and added a Plain-English translation step before `§2`/`§3`.
- Hardened `§3`/`§5` style and visual reproduction rules: `### N/M` triage headings, `What -> Why -> Where`
  structure, `<= 3–4` inline backticks per body (`0–1` in title), default compact code slices, holding on unsettled
  or premise-corrected follow-ups (`c` + open fork), banning *"or document the bug"* hedges in `Suggested fix`,
  inline `![alt](path)` capture embedding in `§3`, explicit card-border overflow checks in Spectre captures, exact
  `unresolveReviewThread` -> fresh inline thread fallback on fork PRs, real pipeline execution per comparison panel,
  shared pixel-grid self-identifying variant glyphs, banned `Issue #N:` headers and `drawRect`/inset-SVG bounds
  overlays, re-review worktree refresh + stale-draft cleanup, and expanded Compose/Swing/Bazel/monorepo verification
  rules in `review-checklist.md`.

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
