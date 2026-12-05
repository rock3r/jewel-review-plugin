---
name: jewel-review
description: >-
  Review JetBrains Jewel and Jewel-adjacent IntelliJ Platform pull requests
  with automated pre-checks, multi-tier analysis, visual reproduction, and
  interactive triage. Use when reviewing a Jewel PR, re-checking updated PR
  commits, or scanning a Jewel branch diff before review.
license: Apache-2.0
compatibility: >-
  Requires git, gh CLI (authenticated), and python3 (stdlib only). Optional:
  pioneer CLI, spectre CLI, and PR_ASSET_UPLOAD_TOKEN (or fallback image/video
  hosting).
metadata:
  version: "1.5.1"
  author: "Sebastiano Poggi"
---

# Jewel PR Review Workflow

Review JetBrains Jewel and Jewel-adjacent IntelliJ Platform PRs collaboratively
and iteratively. Do not dump a bulk list of findings unless the user explicitly
asks for a one-shot report.

Reference guides bundled with this skill:

- [references/review-checklist.md](references/review-checklist.md) — Technical
  checklist, severity/drop filters, and Author-AI Slop audit.
- [references/review-style.md](references/review-style.md) — Voice, tone,
  thread etiquette, `[AI find]` attribution, behavior-first formatting, and
  GitHub anchor rules.
- [references/spectre-repro.md](references/spectre-repro.md) — Visual
  reproduction discipline, real-asset and IDE-plugin rules, pixel-vs-caption
  verification, and upload flow.
- [scripts/jewel-pr-precheck.py](scripts/jewel-pr-precheck.py) — Deterministic
  diff pre-scanner.
- [scripts/jewel-review-lint.py](scripts/jewel-review-lint.py) — Deterministic
  pre-flight linter for `§3` triage, `§5` GitHub comments, and Spectre
  captions/harnesses (`--mode triage|comment|spectre`).

---

## Model-Tier & Thematic Orchestration

Keep each role in the tier it is built for so human time is never wasted on
false positives or mid-triage stalls. **Fetch
[`https://sebastiano.dev/static/model-roles.json`](https://sebastiano.dev/static/model-roles.json)
dynamically when online** to resolve current models for each role; when offline
or network-restricted, pick the strongest available model in your harness
matching each tier description:

| Manifest Role | Tier Description | Strict Boundary |
|---|---|---|
| `roles.fast` — Coordinator / UI Shell *(optional)* | Fast lightweight tier | Setup, precheck, dispatching sub-reviewers and Pioneer, Initial Overview, `C`/`F`/`N`/`D`/`Q` triage, `§5` publishing. **Never read or grep codebase source files inline (`read_file`/`sed`), and never author repro harnesses or run Gradle/Bazel/Spectre builds inline; route source lookups to `roles.fast` and visual repros to one serialized `roles.workhorses` subagent (deterministic `nl -ba` line-number verification on already-known anchors is fine in the Coordinator, alongside reading the tally and compact `gh` metadata).** |
| `roles.fast` — Exploration & Fact-Finding | Fast lightweight tier | Parallel context gathering (`§1b` lookups plus all `§3` `Q`/free-form codebase questions such as legacy Swing handling). Never use for bug judgment. |
| `roles.bug_hunters` — Full-Spectrum & 4-Slice Sub-Reviewers | Deep bug-hunting tier | Deep behavioral/dataflow analysis, API/compat critique, Swing parity, test quality, and human-style lenses over the diff and gathered facts. |
| `roles.frontier_reviewers` — Mandatory Pioneer Filter | Top reasoning tier *(distinct model family from the active `bug_hunters` model)* | Mandatory false-positive filter over **100%** of candidate bugs, repeat-cluster architectural synthesis, and isolated redesign counter-checks before visual repro or triage. Distinct family prevents self-confirmation bias. |
| `roles.workhorses` — Visual Repro Subagent & Draft Sanity Check | Standard workhorse tier | One serialized subagent (fallback: `roles.bug_hunters`) owning isolated Spectre harness authoring, build/capture, and pixel-vs-caption self-checks (queued sequentially onto that same subagent for `§3` redos); also runs fast pre-post `pioneer` draft sanity checks (`--network provider-only`) before `§5`. |
| `roles.decision_models` — Anti-Slop Prose Gate *(optional)* | Structured classifier / decision tier | Optionally run `publish-spec` (`rock3r/publish-spec`) `scripts/judge-prose.mjs` + `references/prose-calibration.json` on `§3`/`§5` prose. Never use binary AI detectors. |

> **Do not use `roles.cheapest_and_dumb` for code review, fact-finding, or
> coordination**—that tier is reserved strictly for session naming and simple
> summaries.

**Frontload all automated work:** `roles.fast` exploration, `roles.bug_hunters`
analysis, `roles.frontier_reviewers` Pioneer filtering, automatic Systemic
Cluster redesign + counter-checks, serialized Spectre visual-repro subagent,
Plain-English translation, and each surviving item's **`Suggested fix`** (or
counter-checked redesign options) must **all finish before `§2`/`§3` starts**.
Never stall between items during triage; if the user requests a missing visual
or asks to redo a broken capture in `§3`, queue it immediately onto the **one
serialized Visual Repro subagent** (`roles.workhorses`, fallback
`roles.bug_hunters`—message the active visual subagent or spawn it if none ran
upfront, and never author harnesses or run builds inline in the Coordinator),
log the tentative call or `Hold pending visual` in `§4`, advance immediately
to the next item, and re-present only those items plus verified captures at the
end of `§3` before `§5`.

---

## §1. Setup, Re-Review Check, Scope & Pre-Scan

1. **Sparse worktree setup:**
   - Update `master` (and the `android` subrepo if Bazel is needed) against
     upstream mainline.
   - Check out the PR in a sparse Git worktree under `out/worktrees/review-<pr>`
     (reuse and pull latest PR changes if it already exists). Resolve the
     remote matching the PR's target repository (do not assume `origin` on fork
     setups), and fall back to HTTPS (`git -c
     url.https://github.com/.insteadOf=git@github.com:` or direct `https://`
     `pull/<pr>/head`) if SSH signing fails in non-interactive shells.
   - If Bazel builds or tests are needed for an isolated experiment, symlink
     `android` into `out/worktrees/review-<pr>/android`. To expand a non-cone
     sparse checkout when a PR or rebase pulls in another module, append the
     directory to `$(git rev-parse --git-path info/sparse-checkout)` and run
     `git sparse-checkout reapply` (never `git sparse-checkout add`). If a
     broad test target fails Bazel analysis on excluded sparse packages,
     temporarily isolate a minimal `jps_test` target (restoring `BUILD.bazel`
     immediately after) or report the exact scope.
2. **Reviewer identity:**
   - Identify the authenticated reviewer dynamically via `gh api user --jq .login`
     (never hardcode a username), and fetch the linked YouTrack issue context.
3. **Re-review & human-reviews check (`gh pr view --json reviews,comments`):**
   - **Keep full discipline on every incremental push:** On any multi-round
     re-review—including short `"new push"` checks, watch-triggered deltas,
     compactions, or restarts—re-read this `SKILL.md` and active files under
     `references/` from disk before starting `§1b`, preserve Coordinator
     boundaries (route source reads to `roles.fast`), and evaluate delta
     findings for upfront `roles.workhorses` visual repro.
   - **Refresh local checkout first:** Always fetch the PR head (via `git -C
     "$WT" fetch <remote> pull/<pr>/head && git -C "$WT" reset --hard
     FETCH_HEAD` rather than fetching into the checked-out branch ref) before
     checking whether prior comments were fixed. On force-pushed branches, track
     progress via `headRefOid` changes and the commit diff against the last
     reviewed OID (never local `committedDate` vs. `submittedAt`), and never
     treat `isOutdated: true` after a force-push as proof a thread was fixed.
   - Read the PR description, release notes, human comments, prior reviews, and
     any `PENDING` draft review belonging to the authenticated reviewer. Count
     **prior review rounds touching the same class or state boundary** (feeding
     into `§1b.4`), and check any previously user-acknowledged non-actionable
     external blockers or merge-bot dependencies tracked in `§4` (suppressing
     them from later overviews unless their state changes). Delete outdated
     pending draft comments that are already fixed, and skip unresolved threads
     where the author already promised an update (*"give the man time"*).
     Compare commit/review timestamps using explicit UTC/ISO offsets without
     hyping unverified sibling PR merge ETAs.
   - **If the authenticated reviewer already reviewed this PR:** First verify
     whether every prior comment was satisfactorily addressed (valid explanation,
     won't-do, or code change). If resolved, scope the pass strictly to new
     commits since that review; if clean, report that everything is addressed
     and stop.
4. **Stacked PR check:**
   - Inspect commits (`gh pr view <pr> --json commits`), PR description, and
     linked PRs.
   - Signals: description links a predecessor PR or scopes review to specific
     files; older commits match another PR/YouTrack issue followed by a top
     commit; `master` base includes unmerged predecessor commits.
   - If stacked, scope the review to `<predecessor>..HEAD`. Use lower commits as
     context only; raise comments on inherited code only when the top commit
     introduces, exposes, or worsens an issue.
5. **Existing threads, no empty `+1` echoes & bot-thread etiquette:**
   - Follow [references/review-style.md](references/review-style.md): never
     duplicate human or bot points, never post empty `+1` / `"I agree"` echoes
     without concrete new value, endorse valid bot catches in-thread, and
     explicitly dismiss false-positive bot comments.
6. **Aged / large PR hygiene:**
   - On rebased or long-lived PRs, check for stale PR descriptions, lost
     release-note edits, and unpublished `PENDING` draft reviews.
   - On multi-thousand-LOC PRs, consider suggesting a top-level reading guide
     comment pointing reviewers to high-risk files.
7. **Run deterministic pre-check:**
   - Run from the worktree before dispatching deep reviewers:

     ```bash
     python3 "$SKILL_PATH/scripts/jewel-pr-precheck.py" --base <base-ref> --head HEAD
     # Or on Round 2+ / rebased incremental diffs:
     python3 "$SKILL_PATH/scripts/jewel-pr-precheck.py" --diff-file <path>
     ```

   - Feed its findings directly into the Initial Overview (`§2`) and the
     Bug-hunter review pass (suppress stale-base versioned Metalava dump rebase
     noise when the PR branch is behind `master` and a rebase is needed).

---

## §1b. Parallel Fact-Finding, Thematic Sub-Reviewers & Pioneer Filter

1. **Parallel `roles.fast` exploration:**
   - **Sibling & Refactor Sweep:** Whenever the PR fixes a component bug, alters
     a shared primitive (`Text`, `LocalContentColor`, `decorationBox`), renames a
     token/key (`"grey"`/`"gray"`), or migrates a backend (JNA to FFM, old to
     new Icons API), enumerate all sibling variants, string-literal LaF/JSON
     keys, slot consumers, and legacy tests still calling the replaced API.
   - **Upfront Sibling / Related PRs & `master` Drift Check:** Never evaluate a
     PR in isolation or wait for the user to ask. Run both checks upfront:
     1. **Recent landings on `master` since branch divergence:** Inspect
        `git log --oneline $(git merge-base mainline/master HEAD)..mainline/master -- <touched-dirs>`
        plus recent `JEWEL` PRs (`gh pr list --label JEWEL --state closed --limit 40`)
        to catch changes landed after the PR branched.
     2. **Open/recent sibling PRs, inline threads & prior rounds:** Inspect
        `gh pr list --label JEWEL --state open --json number,title,reviewDecision,files`
        (highlighting `APPROVED` / ready-to-merge PRs) **and** inspect both
        stacked predecessors/up-stack siblings and recent open or newly closed
        same-subsystem/same-author PRs. Because `gh pr view --json
        reviews,comments` omits **inline diff threads**, also query REST
        `pulls/<n>/comments` or GraphQL `reviewThreads` so `roles.fast`
        deduplicates repeats, surfaces prior stack lessons (e.g., URL path
        helpers or bounded caches), inspects overlapping sibling diffs upfront
        before `§3`, and filters out bugs already fixed in active sibling PRs
        before running follow-up audits or Spectre captures.
     - Distinguish **duplicate/conflicting new public APIs** (real API issue)
       from **tests or code matching `master`'s current contract** while an
       unmerged sibling PR plans to change that contract later: report the
       latter strictly as a non-blocking **merge-order coordination FYI** in
       `§2`/FYI (*"whoever merges second updates the expectation"*), never as a
       broken test or defect on `master`. Conversely, **clean git merge !=
       defect resolved**: when a PR introduces a new file or untouched call
       site using a pattern fixed in a related PR, a conflict-free merge still
       leaves the defect live on `master`—keep the finding active and note the
       merge dependency (*"needs #NNNN to land first, then rebase and adopt
       the same fix"*).
     - **Beyond-parity check *(system-rewrite / migration / parity PRs only)*:**
       Verify baseline Swing/IJPL parity both ways before asking to expand
       support across additional backends or inputs in Round 1. In Round 2+,
       surface any net-new beyond-parity subsystem upfront in `§2` and link
       downstream findings to it by topic name (never tally numbers).
   - **IJPL / Swing / Metalava lookup & upfront fact resolution:** Fetch
     matching Swing UI delegates (`JBUI`, `LafManagerImpl`),
     `JewelMavenArtifacts.kt` / `plugin.xml` entries, Metalava history, and
     exact `.bzl` definitions for any touched Starlark rule (never guess IJPL
     custom Starlark behavior). Resolve all verifiable factual lookups (exact
     symbol or parameter names, git history, prior PR/commit claims) upfront
     in `roles.fast`—never leave verifiable facts as open asks for the user
     in `§3` or the author in `§5`.
2. **`roles.bug_hunters` full-spectrum critique:**
   - Evaluate the scoped diff, pre-check output, and gathered facts against
     [references/review-checklist.md](references/review-checklist.md).
   - **When diff > ~300–400 LOC OR has cross-cutting / 2nd- or 3rd-order ripple
     smells**, fan out **4 thematic sub-reviewers** in parallel (all on
     `roles.bug_hunters`):
     1. **API Shape, Compatibility & Downstream Callers:** Parameter order,
        `*Impl` default-arg ban, `public data class` ban, `DeprecationLevel.HIDDEN`
        vs. visible `@Deprecated`, `@JvmInline value class` /
        `AbstractMethodError` / `<init>` ABI traps, Metalava & `api-dump.txt`
        parity, downstream callers, KDoc, Release Notes, and Author-AI Slop
        audit.
     2. **Runtime, Concurrency, Lifecycle & 2nd/3rd-Order Ripples:** Compose
        runtime/effects (`remember`, `LaunchedEffect`, `Modifier.Node`),
        `MutatorMutex`, `combine()` startup stalls, `derivedStateOf` churn,
        `ClassLoader` leaks, custom `Layout`/RTL/2D scroll, regex recursion, and
        symptom-masking band-aids.
     3. **Visual / Swing Parity, Theme & A11y:** Swing over Figma authority,
        `patchHiDPI()` double-scaling, defensive LaF, Bridge/Standalone
        symmetry, AWT dispatch and cross-renderer popup matrix, Windows `AltGr`,
        macOS FFM/`libobjc`, URL/UNC/`0x0` guards, a11y, and focus traversal.
     4. **Build, Packaging, CI Blind Spots & Test Quality:** `.iml`/JPS/`jvm_library`
        sync, Windows Bazel `_main/`/`:` traps, `ide-laf-bridge` optional plugin
        bans, `JewelMavenArtifacts.kt` / `jpackage` JAR shadowing, `| tee` / CI
        / merge-bot guardrails, vacuous tests, anti-"testing theatre", fixture
        masking, and shared-JVM isolation.
   - **Ask-on-ambiguity & hypothesis-check rules:** Actively evaluate API
     ergonomics, naming, scope pushback, deprecation strategy, visuals, and
     test-vs-KDoc trade-offs. When design intent or trade-offs are ambiguous,
     never skip the category or guess silently—prepare concrete options and
     reasoning for the human reviewer to decide in triage (never leave
     verifiable codebase or git facts as open questions for the user or author).
     Conversely, before flagging unexpected inverse scaling, guards, or
     compensating transforms as bugs, reflect on why they exist: form a
     hypothesis and prove or disprove it against surrounding code, comments,
     commit history, related PRs, and concrete measurements.
3. **Mandatory cross-family `roles.frontier_reviewers` filter (`pioneer` CLI):**
   - Pass **100%** of candidate findings through `pioneer` on the latest
     `roles.frontier_reviewers` model from a **distinct model family** than the
     active `roles.bug_hunters` model, defaulting to **`medium`** reasoning effort
     and non-failing providers so multi-file reviews finish reliably without
     exhaustive-effort timeouts.
   - **Clean-room `pioneer` hygiene:** Always use `--network provider-only` when
     passing `--network` (accepted values: `full|public|provider-only`). On
     sparse/partial-clone worktrees, omit `--git` (and pass
     `-c commit.gpgsign=false` when building scratch git snapshots); pass
     directories only to `--allow-read`; allocate **fresh unique `--report`
     and `--work-log` temp paths on every run and every retry** (outside
     `--source`, `--allow-read`, and agent home dirs); include an explicit
     **read-only static-inspection rule in `--prompt` forbidding
     Gradle/Bazel/test-runner commands or repo-wide searches inside the
     sandbox**; avoid `PR #NNNN` tokens in `--prompt`; scope targeted passes
     with `>= 300000` ms (`>= 300s`) timeouts; and auto-retry once after a brief wait on transient
     `429` (`Resets in 0s.`) before asking the user (preserving the
     no-silent-model-swap rule).
   - Every surviving `[AI find]` must include a concrete trigger path (never
     trust an unverified custom Bazel/Starlark claim without reading `.bzl`
     source). Downgrade unverified OS/monorepo-only claims to `[Unverified AI
     find]` and state what was not checked.
   - Group only exact mechanical repeats of the exact same pattern (e.g.,
     identical cleanup or annotation omissions across siblings); never bundle
     unrelated cleanups—even within one file—into a single grab-bag note.
   - **Reproducibility Drop Filter:** Drop non-critical suspects that cannot be
     reasonably reproduced with realistic caller or user inputs—for instance,
     findings requiring artificial thread-race hooks, injected sleeps, or
     nonsensical invalid arguments—unless the bug can cause data loss, security
     exposure, or a plausible production failure.
4. **Systemic cluster redesign & adversarial counter-check *(before `§2`)*:**
   - **Repeat-cluster / whack-a-mole tripwire:** Count **prior rounds touching
     the same class or state boundary** (`§1.3` / `§1b.1`) alongside surviving
     candidates, and flag a **Systemic Cluster** whenever `>= 2` rounds patch
     edge cases on the same class or state boundary, `2+` findings stem from
     one invariant, or proposed fixes keep layering compensatory special-case
     flags/branches.
   - Trace the whole mechanism end-to-end across call orders, edge interactions,
     and sibling paths in `HEAD` (hunting for latent same-class bugs and
     synthesizing canonical redesign options) **automatically before pausing at
     `§2`**—never defer the systemic redesign step until the user asks.
   - **Mandatory isolated redesign counter-check:** Before finalizing or
     recommending any architectural redesign (whether triggered by a cluster in
     `§1b` or requested in `§3`/`§5`), run a **separate, dedicated**
     distinct-family counter-check (e.g., a standalone `pioneer` or
     `roles.frontier_reviewers` pass on the written design *after* candidate
     filtering—never piggybacked onto the initial filter run) explicitly tasked
     with **disproving** the design across ordering, state transitions, edge
     cases, API compatibility, and lifecycle invariants.
   - **Clean output only (no code dumps or meta disclaimers):** Verify full
     implementation feasibility internally during the counter-check, fold all
     counter-check corrections straight into one validated design, and pitch a
     concise **high-level architecture + invariant proof** (compact signature
     sketches at most—never multi-viewport full-file patch code, broken
     unedited drafts, internal tracker IDs, or process disclaimers). Consolidate
     shared-root cluster symptoms into **one unified architectural item** (and
     out of the `§2.5` tally count) rather than scattering piecemeal guards.
5. **Plain-English translation, unbundling & pre-flight lint:**
   - Before `§2`/`§3`, unbundle distinct issues—explicitly banning catch-all
     `"minor polish"` or `"a few cleanups"` items even within one file (split
     every distinct defect or nit unless it is an identical pattern repeat or
     unified Systemic Cluster)—and consolidate Systemic Cluster members so the
     `1/N` suspect count never shifts mid-triage. Translate every
     surviving finding into outcome-first plain English (`What` -> `Why` ->
     `Where`, anchoring non-obvious timing, concurrency, OS, or
     compiler/bytecode/CI-check triggers with a concrete mechanism/scenario
     upfront) paired with a focused code slice—never paste raw analyzer
     shorthand or boolean predicates into `§3`, and never strip backticks off
     real Kotlin identifiers to fake a lower backtick count. Check triage drafts
     by default with `python3 "$SKILL_PATH/scripts/jewel-review-lint.py" --mode
     triage --file <path>` (or `--stdin`).
6. **Frontloaded serialized Spectre visual-repro subagent:**
   - For every surviving suspect whose failure changes **rendered pixels**
     (skipping deterministic crashes, thrown exceptions, or mock error-text
     boxes), dispatch **one** serialized Visual Repro subagent (`roles.workhorses`,
     fallback `roles.bug_hunters`) before `§2`/`§3` starts—even after a branch
     rebase—following
     [references/spectre-repro.md](references/spectre-repro.md). Keep harnesses
     and generated captures outside tracked PR files so build/check logs stay
     clean.

---

## §2. Initial Overview (Pause Here)

Present a concise, high-SNR overview and **wait for the user** before starting
Issue Triage:

1. **PR overview:** What changed, why, affected Jewel modules, change categories,
   and explicit diff scope (including stacked-PR baseline if applicable).
2. **Relevant PR discussion & Round 2+ origin split:** Key human/bot points,
   whether prior reviewer feedback is addressed, and whether a `PENDING` draft
   review exists. On Round 2+ re-reviews, render the origin split strictly as a
   **1-line count/topic tally** (e.g., incomplete prior-round fixes, new
   regressions in recent commits, vs. pre-existing latent issues)—never dump a
   full numbered list of findings, severity badges, `[AI find]` tags, or
   per-bug explanations inside `§2`.
3. **Pre-check & CI Blind-Spot Banner:** Deterministic hits from
   `jewel-pr-precheck.py`, CI blind spots (`MavenArtifactsBuilderTest`,
   `JewelMavenArtifacts.kt` / `jpackage`, `| tee`, Ultimate `.agents/`,
   SafePush I18N / unguarded `Throwable` catches, Windows Bazel), and Author-AI
   Slop signals.
4. **Handbook, `master` drift, sibling PRs & systemic clusters:** Matching
   Swing/IJPL equivalents, Bridge vs. Standalone constraints, intentional
   trade-offs, any **Repeat-Cluster / Systemic Smell** grouping related rounds
   or candidates sharing one root flaw, and relevant hits from the upfront
   `merge-base..master` drift + open/`APPROVED` sibling PR scan (separating real
   duplicate/API conflicts from non-blocking **merge-order coordination FYIs**).
   Once the user confirms an external blocker or merge-bot dependency is
   non-actionable (`§4`), suppress it from subsequent round overviews unless its
   state changes (e.g., merged -> ready to rebase, or CI broke).
5. **Next-step prompt:** State how many validated suspects (and verified
   Spectre captures) are ready for one-by-one triage and pause for the user.
   Whenever `>= 1` validated suspect remains, **never offer to skip `§3` triage
   and never offer `"batch them?"` or `"handle them together?"`** unless the
   user explicitly asks to skip or batch.

---

## §3. One-by-One Issue Triage (5-Shortcut Protocol)

- **Record overview decisions first:** Log any decisions settled after `§2` in
  the tally immediately and do not re-raise them as new suspects.
- **One distinct issue per triage item (ban catch-all `"minor polish"` &
  grab-bag bundling):** You may group identical or near-identical occurrences of
  the exact same root defect across multiple locations (e.g., all `@AfterAll`
  hooks calling `IconLoader.deactivate()`) or shared-root Systemic Cluster
  symptoms backing one unified architectural redesign (`§1b.4`). **Never**
  bundle distinct defects or nits into catch-all `"minor polish"` / `"a few
  cleanups"` items—even inside the same file or test suite—and **never** bundle
  a non-blocking merge-order FYI into a defect item. Split every distinct
  defect/nit upfront so each gets its own anchor and `C`/`F`/`N`/`D`/`Q` call
  (a human reviewer may still retroactively reclassify or combine related
  follow-ups).
- **Never expose internal tally IDs** (`Issue #N`, `Suspect #N`, `comment #7`)
  to the user or in GitHub comments.
- Surface surviving suspects **one at a time**:
  - **Title (heading, no severity badge or `[AI find]` in `§3`):**
    Format the issue number and title as a `###` Markdown heading
    (`### 1/15 — <Title>`). Order higher-impact suspects first internally, but
    **do not display AI-assigned severity tags** (`[Critical]`, `[High]`, `[Medium]`,
    `[Low]`, `[Low/Nit]`) in `§3` headings—severity and blocking vs. nit tone
    are decided strictly by the human reviewer via `C`/`F`/`N`. Omit `[AI find]`
    from triage titles and prose (record provenance in `§4` for `§5`), marking
    only **`[Unverified]`** (and stating what was not checked) for unverified
    OS/Windows/monorepo claims.
  - **`Anchor:`** Linkified local worktree file path and exact `nl -ba` line or
    `start_line..line` range. Keep file/line citations strictly on `Anchor:`.
  - **Behavior & impact (`What` -> `Why` -> `Where`):** State causality upfront
    (**PR regression / bug in new PR code**, **PR edit masking a pre-existing
    bug/diagnostic**, or **untouched pre-existing bug**), and lead with 1–2
    plain-English sentences on caller/user impact (`<= 3–4` inline backticks per
    prose paragraph or bullet, `0–1` in title—rewrite simply rather than
    stripping backticks off real Kotlin identifiers, never backtick plain
    numbers, booleans, log levels, release versions, issue IDs, PR numbers, or
    commit hashes, zero raw `<svg>`). Ground non-obvious timing,
    concurrency, OS, or compiler/bytecode/CI-check triggers in a brief concrete
    scenario upfront so it does not read like a theoretical edge case. Pair **by
    default** with a compact fenced `kotlin` slice showing the **exact current
    PR code** (`Before`) around the causal link—never glue disconnected helpers
    with `...` where the causal hop disappears (use two tiny labeled sub-slices
    when cross-file)—and/or Mermaid/Spectre visual (for scaling math, layer
    chains, or pixel diffs). Whenever also showing a proposed replacement
    outside `§5`, avoid duplicating two large `Current (PR):` / `Suggested
    after:` blocks that force a manual spot-the-difference: keep current slices
    tight (`<= ~6` lines) and use a compact unified ```` ```diff ```` (`-`/`+`)
    slice for multi-line edits. Embed only verified local captures belonging to
    this item inline on their own line with `![alt](path)` (never keep `§2`
    fix-verification captures in `§3`, never use `[file.png](path)` links on
    `Anchor:`, and never embed placeholder upload URLs), following
    [references/review-style.md](references/review-style.md).
  - **Mandatory `Suggested fix`:** Propose the **single best `Suggested fix`**
    directly (the option closest to production behavior with the fewest side
    effects) instead of padding a clear fix with fragile, timing-coupled
    fallbacks (e.g., *"A, or advance clock..."*). Reserve numbered
    **`Suggested options`** strictly for genuine design/scope trade-offs or
    Systemic Clusters (matching the stated count cleanly), prepared upfront
    before `§2`/`§3` starts and presented at a high level with invariant proof
    when proposing an architectural redesign (never pages of full-file patch
    code). Never offer *"or document the broken behavior/limitation"* as an
    escape-hatch alternative unless an upstream or intentional API constraint
    genuinely blocks fixing it.
- **At the end of `§3` (before `§5`):** Re-present only items whose missing or
  redone Spectre visuals ran asynchronously in the background, together with
  their verified captures, so the user confirms every visual before `§5`.
- **Decision prompt (5 shortcuts, standalone line, hold on unsettled forks):**
  - Advance past an item **only** when the user gives an explicit `C`/`F`/`N`/`D`
    decision (or unambiguous equivalent prose) with no open questions. **Never**
    treat ambiguous shorthand outside the 5 letters (such as `y` meaning
    *"why"* rather than Confirm, or a missing-proof question) as confirmation;
    hold on the current item whenever your reply answers a missing-proof
    question, corrects or qualifies a premise (`"c, it's because X, right?"`),
    or leaves an A/B choice open.

  - Keep the decision prompt standalone on its own line (no redundant inline
    shortcut list inside the preceding sentence), and always print the **full
    5-item legend on Issue #1** before switching to the compact prompt on
    Issue #2+.

  - **On Issue #1, print the full legend:**

    - **C** — Confirm: Add to draft review (auto-including verified Spectre media
      if present).
    - **F** — Confirm Follow-up: Add to draft review framed as non-blocking /
      follow-up.
    - **N** — Nit: Add as non-blocking `Nit:`.
    - **D** — Drop: Discard and move immediately to the next suspect.
    - **Q** — Question: Ask a targeted follow-up question, pointed critique, or
      verification check (specify what to check, routing to a `roles.fast`
      fact-finder for lookups or Pioneer for critique/direction/re-check).
    - *(Free-form replies are always welcome to override, reframe, or add
      context.)*

  - **On Issue #2+, print the compact prompt standalone on its own line** with
    zero parenthetical tack-ons—never mix backticks inside bold or mid-word,
    verify all five shortcut letters (`**C**`, `**F**`, `**N**`, `**D**`,
    `**Q**`) are bolded, and use strictly:

    `**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion`

---

## §4. Review Tally

Maintain a temporary tally file (outside the repo, e.g., in session scratch
space) during the review so scope, anchors, and wording stay consistent:

```markdown
# PR #NNNN review tally

## Review scope
- Stacked PR: Yes/No
- In-scope commit(s) / diff range:
- Baseline PR / commit(s):

## Confirmed comments to draft
### 1. Title
- Provenance: [AI find] / [Unverified AI find] / [AI+human find] / Human (+ optional **[Human insight]** redesign note)
- File: linkified worktree path + line(s)
- Anchor: `line` or `start_line..line` (verified in diff hunk)
- Decision: Confirm / Follow-up / Nit (from user's `C`/`F`/`N` call only)
- Point & triggering cases:
- Suggested fix:
- Local Spectre media (upload at §5):

## Under investigation
## Acknowledged external blockers (suppress until state changes)
## FYI / follow-up (not PR comments)
## Dropped suspects
```

---

## §5. Drafting, Asset Upload, Follow-Up & Cleanup

- Never publish GitHub comments during investigation.

- When the user asks to draft:

  1. **Re-check PR head & metadata right before publishing (`gh pr view --json
    headRefOid,reviews,comments,body,labels,assignees,isDraft`):** Teammates
    may have commented or the author may have pushed or updated the PR body
    while prep or triage was running. If `headRefOid` changed, sync the
    worktree, check the incremental diff, and re-verify diff hunks, `nl -ba`
    lines (deterministic `nl -ba` anchor checks are fine in the Coordinator;
    keep source reading/inspection in `roles.fast`), and ```` ```suggestion ````
    spans. Drop any confirmed item already
    covered without concrete new value (no `+1` echoes), convert it into a
    value-adding in-thread reply, and drop PR-level asks (e.g., placeholders or
    descriptions) already updated.
  2. Apply [references/review-style.md](references/review-style.md): prefix
     `[AI find]` (or `[Unverified AI find]`, or `[AI+human find]` for joint
     human+AI catches) **when drafting or posting comments to GitHub** whenever
     the core substance is AI-originated (drop it if the user substantially
     reframed the comment or uncovered the primary issue, or use **`[Human
     insight]`** on human-supplied architectural reframings). Frame comment
     blocking/tone strictly from the user's `C`/`F`/`N` call in `§4`—never
     prefix `Nit:` or frame a `Confirm` (`C`) item as a nit based on earlier
     internal ranking. State smells and defects directly without timid hedging.
     Since GitHub already displays the `Before` diff hunk above inline
     comments, omit `// Before` snippets, put prose/questions first, and emit
     apply-able, exact-anchor ```` ```suggestion ```` blocks **at the end** of
     the comment alongside Plain Technical English (`rock3r/publish-spec`),
     Mermaid/uploaded visuals (zero raw `<svg>`), and verified anchors.
  3. **No silent visual swaps:** Never swap a redone Spectre capture silently at
     `§5`; only visuals already presented and verified with the user may upload.
     Upload confirmed `.svg`/`.png`/`.webp` assets now using
     `PR_ASSET_UPLOAD_TOKEN` (`https://static.sebastiano.dev/upload`,
     `X-Asset-Visibility: public` for public JetBrains repos) as the Jewel team
     standard—or, if `PR_ASSET_UPLOAD_TOKEN` is missing, use any available
     method to host hotlinkable images or videos onto the PR.
  4. **Merge-bot guardrail:** Never write the literal phrase `'ready to merge'`
     in discussion text while `CHANGES_REQUESTED` or open blockers remain.
  5. **Zero manual "meat-proxying" — stage or submit directly via `gh`:** Never
     ask the user to copy-paste review comments or thread replies into GitHub's
     UI. Place actionable fixes (including KDoc requests) inside unresolved
     inline threads rather than burying them in top-level comments. Default to
     staging all inline comments and replies inside the authenticated reviewer's
     `PENDING` draft review (creating one if absent) and share the link; when the
     user explicitly asks to request changes or approve directly, submit
     `REQUEST_CHANGES` / `APPROVE` (still running `§5.1` and `§5.6`, and holding
     pre-authorized approval if any new regression surfaces). Always pass
     `--body-file` (or a single-quoted heredoc `<<'EOF'`) for **every** `gh pr
     review`, `gh pr comment`, and `gh api` mutation—including short
     approvals—never inline double-quoted `--body "..."` where Markdown
     backticks trigger shell substitution:
     - **New diff threads:** `gh api graphql` `addPullRequestReviewThread` or
       the REST pull-request draft review API. Leave the top-level `review.body`
       **empty** on `PENDING` reviews (GitHub's UI drops staged `PENDING` review
       bodies on submission, and inline threads should never be rehashed);
       reserve `review.body` strictly for non-diff PR asks (release notes,
       reading guide) or a single overarching architectural verdict submitted
       directly via `gh pr review --body-file` (or pasted by the user at UI
       submit). On multi-round `REQUEST_CHANGES` / `COMMENT` submissions, never
       pad `review.body` with unrequested *"previous-round fixes look clean"*
       recaps; whenever giving the user pasteable `review.body` text to copy
       into GitHub, always wrap it in a fenced ```` ```markdown ```` code block
       (never a `>` blockquote or plain prose) so it has a copy button and
       preserves backticks verbatim. Leave **all** verified-fixed prior threads
       quiet (even when
       unresolved on fork PRs or repos without write access—never post
       *"verified fixed, please resolve"* noise), check `viewerPermission`
       before offering thread resolution, and never chain `resolveReviewThread`
       after `gh pr review --approve` without write permission.
     - **Replies to existing threads:** `gh api graphql`
       `addPullRequestReviewThreadReply(input: { pullRequestReviewId,
       pullRequestReviewThreadId, body })` so replies attach directly inside the
       pending draft review. If replying to a resolved thread, try
       `unresolveReviewThread` first; if permissions block unresolving it (common
       on fork PRs), start a fresh inline thread referencing the original thread
       so the follow-up stays visible rather than hidden inside a collapsed
       thread.
     - **Top-level PR comments & follow-up YouTrack issues:** Use `gh pr
       comment <number> --body-file ...` once the user approves publishing. When
       spinning deferred review finds into standalone YouTrack tickets, omit
       unmerged PR numbers, link related issues via issue-relation metadata,
       and describe rasterization/rendering accurately.
  6. **Pre-post draft lint & `pioneer` workhorse sanity check:** Before handing
     back the `PENDING` review link or submitting directly, run
     `jewel-review-lint.py --mode comment --file <path>` (adding `--ai-find`
     only where AI attribution applies, or passing `--stdin`) over each staged
     comment and run a quick `pioneer review` pass on `roles.workhorses`
     (`--network provider-only`, fresh unique `--work-log`/`--report` paths on
     every run and retry outside the repo/worktree, `>= 300000` ms / `>= 300s`
     timeout for multi-comment sanity checks, an explicit read-only
     static-inspection prompt forbidding Gradle/Bazel/test-runner commands or
     repo-wide searches inside the sandbox, and settled human `C`/`F`/`N` and
     attribution overrides) for vibes, clarity, logical contradictions,
     cross-comment `above`/`below` diff ordering, and consistency, fixing any
     real slips before asking to post.

- **Follow-up, push watching & cleanup:**
  - When asked to watch a reviewed PR for follow-up pushes or rebases, use the
    harness's scheduled-check/timer mechanism (never `sleep`-loop scripts).
    Keep scheduled watch ticks **strictly silent on no-op polls**; notify the
    user only when `headRefOid`, review/merge state, or thread activity changes
    (or if a watch check fails or expires).
  - When the author pushes updates and the user asks to re-check: verify prior
    comments, inspect the incremental diff for regressions, and if clean and
    requested, submit approval via `gh pr review <number> --approve --body-file ...`.
  - Keep generated visual assets (shared glyph packs, repro harnesses, and local
    captures) in a per-PR temp folder outside the git worktree (e.g.,
    `$TMPDIR/jewel-review-<pr>-visuals`). On stacked PRs, defer cleanup until
    the PR rebases onto the predecessor's final approved commit and checks out
    clean; before removing `out/worktrees/review-<pr>` and temporary
    branches/refs after review completion, `unlink` any `android` symlink and
    shut down worktree-scoped Bazel/Gradle daemons (`./bazel.cmd shutdown` /
    `./gradlew --stop`).
