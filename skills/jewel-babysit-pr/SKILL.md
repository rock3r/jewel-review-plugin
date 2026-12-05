---
name: jewel-babysit-pr
description: >-
  Babysit an already-open JetBrains Jewel or Jewel-adjacent IntelliJ Platform
  pull request through CI monitoring, failure diagnosis, upstream rebasing,
  human and bot review triage, local verification, PR hygiene, and re-review
  requests. Use when watching an open Jewel PR, diagnosing CI failures,
  rebasing onto master, or responding to PR feedback.
license: Apache-2.0
compatibility: >-
  Requires git, gh CLI (authenticated), and python3. Optional: spectre CLI
  and PR_ASSET_UPLOAD_TOKEN (or fallback image/video hosting).
metadata:
  version: "1.5.1"
  author: "Sebastiano Poggi"
---

# Jewel PR Babysitter

Monitor and shepherd an already-open JetBrains Jewel or Jewel-adjacent IntelliJ
Platform PR (`JetBrains/intellij-community` or standalone Jewel) until checks are
green, blocking feedback is resolved, and the PR is ready to merge or merged.

Reference guides bundled with this skill:

- [references/ci-and-rebase.md](references/ci-and-rebase.md) — Polling matched to
  `headRefOid`, ANSI-stripped job log analysis, regression vs. flake triage, CI
  blind spots, `master` drift, and fork re-push/rebase rules.
- [references/review-response.md](references/review-response.md) — Full
  review-state fetching, 3-step verification and empirical reproduction, thread
  etiquette, anti-bloat guardrails, PR body/guide hygiene, and explicit
  re-review requests.

Repository PR contract (read directly inside the target checkout—do not
re-invent):

- `.agents/skills/jewel/release/references/pull-request.md` (or
  `.claude/skills/jewel/release/references/pull-request.md`) — especially `§1`–`§6`
  (commit rules, local quality gates, breaking API checks, Spectre +
  `pr-asset-upload`), `§7`–`§8` (release notes, PR title/body format, and
  `validate_pr_body.py`), `§9b` (explicit reviewer confirmation), and `§10`
  (amend + `--force-with-lease`).
- `platform/jewel/docs/` — module testing, Bazel, and contribution guidelines.

---

## Hard Rules & Safety Gates

- **Single-commit & attribution contract (`pull-request.md` §2–§3, §10):** Keep
  the PR branch at exactly `1` commit on top of its base (`[JEWEL-xxx] <summary>`),
  never add `Co-Authored-By` trailers or AI attribution anywhere in the commit,
  PR title, or PR description, and always fold updates via `git commit --amend`
  plus `git push --force-with-lease`.
- **Release notes file ban (`pull-request.md` §7, §9):** Never stage, commit,
  or edit `platform/jewel/RELEASE NOTES.md`. Release notes belong strictly in the
  `## Release notes` section at the bottom of the PR description.
- **Local quality gates & visual proof (`pull-request.md` §4–§6):** Before
  pushing updates, run the applicable local checks from `pull-request.md` §4
  (Gradle `check`, `detekt`, API dumps, Metalava validation, Bazel/Spectre, and
  §4f JPS-to-Bazel sync), check breaking API diffs per §5, and refresh visual
  proof via Spectre and `pr-asset-upload` per §6 when behavior or UI changed.
- **Local until approved:** Unless the user explicitly told you otherwise, keep
  all fixes, amends, and comment drafts local and stop for user validation
  (presenting a recap of local changes plus draft replies/comments) before any
  remote mutation (force-pushing, posting PR comments or inline replies,
  resolving review threads, editing the PR body, or requesting re-reviews).
- **Interactive push & auth prompts:** Once the user validates and approves
  pushing (or explicitly pre-authorizes it), try `git push` directly first so
  any SSH, hardware-token, or password-manager prompt can trigger; only pause
  and ask the user if the push or auth fails or times out, rather than retrying
  blindly or bypassing auth.
- **Desktop disruption guard:** Default Spectre tests to less-disruptive
  injected AWT events. Only check with the user before running headful tests
  locally when those tests use AWT `Robot`, since native `Robot` input steals
  window focus.

---

## §1. Resolve PR State & Sparse Worktree

1. **Inspect PR metadata dynamically:** Never assume `main` or `master` as the
   target branch or guess merge state. Query live PR state:

   ```bash
   gh pr view <pr> --repo <owner/repo> --json \
     number,title,url,baseRefName,headRefOid,headRefName,headRepositoryOwner,mergeable,mergeStateStatus,reviewDecision
   ```

2. **Work inside an isolated sparse worktree:** Check out or reuse a dedicated
   sparse worktree under `out/worktrees/<name>` rather than dirtying the
   primary checkout.

3. **Prepare `intellij-community` Bazel resolution:** Fetch `<baseRefName>` from
   `<upstream-remote>` (typically `mainline` and `master` in
   `intellij-community`; confirm via `git remote -v` and `baseRefName`), keep the
   `android` sub-repo synced, and symlink it into `<worktree>/android` whenever
   running Bazel builds or tests in a sparse worktree.

4. **Load the repo contract:** Read `pull-request.md` and relevant files under
   `platform/jewel/docs/` inside the worktree before running local checks or
   editing the PR description.

---

## §2. Monitor CI & Diagnose Failures

Follow [references/ci-and-rebase.md](references/ci-and-rebase.md) throughout the
watch cycle:

1. **Watch current-head checks only:** Poll on scheduled intervals (or watch
   workflows) covering every required job—build/test workflows, Bazel sync, and
   `PR formalities`—matching every status check and workflow run strictly to the
   current `headRefOid`. Never declare CI green from superseded runs or skip
   pending checks.
2. **Read exact failed logs first:** On any failure, fetch the raw failed job log
   via `gh api --allow-escape-sequences` and strip ANSI escape codes before
   diagnosing.
3. **Classify root cause:** Separate true **PR regressions** from **unrelated
   `master` flakes or CI infra timeouts** (e.g., Bazel worker crashes or build
   timeouts) by checking whether the failing code relates to the PR diff or
   fails identically on `<baseRefName>` or unrelated PRs.
4. **Check CI blind spots & upstream drift:**
   - Inspect `BUILD.bazel` and `.github/workflows/jewel-checks.yml` when adding
     or modifying Gradle-excluded tests: verify headful Spectre or IDE E2E
     targets carry CI-executed tags (`requires-display`, `jewel-ide-e2e`), and
     run headless `jps_test` targets skipped by GitHub Actions (e.g.,
     `ide-laf-bridge` fixture tests) locally via Bazel (`pull-request.md` §4e)
     instead of assuming green GitHub checks exercised them.
   - On long-lived PRs, check whether upstream version bumps or `<baseRefName>`
     drift invalidated versioned `metalava/` dumps or
     `build/bazel-generated-file-list.txt`.
5. **Re-trigger CI via fork rerun rules:** External contributors typically lack
   permission for `gh run rerun --failed`. To re-trigger CI after an unrelated
   flake or timeout, rebase onto `<upstream-remote>/<baseRefName>`—or bump the
   commit with `git commit --amend --no-edit` when the base branch has not
   moved—and push with `--force-with-lease` after user confirmation.

---

## §3. Triage Human & Bot Review Feedback

Follow [references/review-response.md](references/review-response.md):

1. **Fetch all review surfaces:** Inspect `reviews`, `reviewThreads` (including
   `isResolved`, `isOutdated`, and diff hunks), and top-level `comments`.
2. **Verify against source before editing or replying:** Cross-check every human
   and bot claim against actual Jewel, IntelliJ Platform, and Compose Desktop
   code. Explicitly validate or disprove each claim, and check whether suggested
   fixes introduce hidden traps (such as polluting production plugin manifests
   with test-only wiring or breaking platform contracts).
3. **Reproduce empirically first:** Whenever a comment claims a behavioral,
   focus, input, layout, or UI defect, write and run a minimal failing test
   (unit, UI, or Spectre) *before* changing production code.
4. **Escalate ambiguities and wait:** Do not implement speculative redesigns or
   reply inline when feedback involves a product/API trade-off, an IJPL vs.
   Jewel boundary question, or multiple valid approaches. Present verified
   findings (confirmed, disproved, or traps spotted) and concrete options to the
   user first.
5. **Follow thread etiquette:** Do not auto-post inline replies to human review
   comments unless the user asks for them; follow user preference (often a
   single concise top-level summary after pushing fixes). With user
   confirmation, resolve or dismiss automated bot threads cleanly once
   disproved—or, for code-addressed findings, only **after** pushing the fix.

---

## §4. Batch Fixes, Enforce Scope & Maintain PR Hygiene

1. **Batch into one clean amend:** Collect CI fixes, `master` rebase updates,
   and confirmed review fixes into the single PR commit (`git commit --amend`).
2. **Apply the anti-bloat ("enough is enough") guard:** Keep the diff minimal
   and high-signal. If running automated self-review loops, stop before chasing
   theoretical, lottery-odds corner cases or accumulating defensive complexity
   and dozens of redundant per-round test files. Prune speculative additions and
   surface remaining trade-offs to the user.
3. **Keep PR description & review guide current (`pull-request.md` §8):**
   - Never leak agent or review-process commentary into the PR body; use clean
     `[TODO]` placeholders for pending visual assets until uploaded via
     `pr-asset-upload`.
   - Explain high-level functionality and architecture with nested bullets and
     linkified key entry points rather than flat file lists or Metalava dump
     inventories.
   - Keep prose unwrapped, place `## Release notes` last, and validate with
     `validate_pr_body.py` before running `gh pr edit --body-file`.
   - On large multi-thousand-LOC PRs, consider posting or updating a concise
     top-level **review guide comment** separating production LOC from tests and
     generated dumps, linking specs, and listing key entry points to read first.

---

## §5. Validate Locally, Push, Re-Request Review & Resume Watching

1. **Run gates & stop for validation:** Verify `platform/jewel/RELEASE NOTES.md`
   is untouched and run applicable checks from `pull-request.md` §4–§6 (plus
   §4f JPS-to-Bazel sync when module or test layout changed). Unless the user
   explicitly told you to push autonomously, keep everything local and stop for
   approval while presenting:
   - A concise recap of the local code, test, and PR-description changes plus
     verification results.
   - Drafts of any planned top-level comments, inline replies, bot-thread
     resolutions, or re-review requests.
2. **Push & post approved updates:** Once approved, try
   `git push --force-with-lease` first (ask the user only if interactive auth
   fails or times out), then apply any approved PR body edits, comments/replies,
   and post-push thread resolutions.
3. **Explicitly request re-review (`pull-request.md` §9b):** Pushing an amended
   commit does not clear `CHANGES_REQUESTED` or automatically notify reviewers on
   GitHub. After pushing (with user approval), inspect `reviews` and
   `reviewRequests` and run `gh pr edit <pr> --repo <owner/repo> --add-reviewer
   <login>` for reviewers who requested changes or need another look.
4. **Continue monitoring:** Loop back to `§2` against the new `headRefOid` until
   all required checks pass, blocking feedback is resolved, and the PR is ready
   to merge or merged.
