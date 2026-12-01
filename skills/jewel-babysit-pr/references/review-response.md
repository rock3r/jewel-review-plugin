# Review Feedback Triage, Anti-Bloat & PR Hygiene

Detailed rules for inspecting human and automated review feedback, verifying
claims empirically, avoiding fix-loop bloat, maintaining clean PR metadata, and
requesting re-review.

---

## 1. Fetching Complete Review Context

Inspect all three GitHub review surfaces before triaging feedback—`gh pr view`
alone omits inline review threads and resolution metadata:

- **`reviews`:** Check every reviewer's latest state (`CHANGES_REQUESTED`,
  `COMMENTED`, `APPROVED`) and top-level review summary.
- **`reviewThreads` (GraphQL):** Fetch thread IDs, `isResolved`, `isOutdated`,
  file path, line range, diff hunk context, and every comment in the thread.
- **Top-level `comments`:** Fetch PR conversation comments from maintainers,
  contributors, and CI/review bots.

---

## 2. Three-Step Review Triage Protocol

Process every human and bot comment systematically before touching code or
drafting replies:

### Step 1 — Verify against source code first

- Cross-check each claim against the actual Jewel, IntelliJ Platform, and
  Compose Desktop source code inside the worktree.
- Explicitly classify each finding as **confirmed**, **disproved** (citing the
  exact symbol and file behavior), or **partially valid**.
- Inspect any reviewer-proposed fix for second-order traps: duplicated logic,
  subtle IntelliJ Platform lifecycle or threading mismatches, or leaking
  test-only wiring into real production plugin XML manifests instead of test
  resources.

### Step 2 — Reproduce empirically before fixing

- Whenever a reviewer or bot alleges a behavioral, focus, keyboard/pointer
  input, layout, or visual rendering bug, write and run a minimal failing
  reproduction test (unit, Compose UI, or Spectre) **before** modifying
  production code.
- Confirm the failure reproduces on the current commit, then verify the same
  test passes after your fix.
- Default Spectre tests to less-disruptive injected AWT events; only check with
  the user before running tests locally when they rely on AWT `Robot`, so
  native input does not disrupt active desktop work.

### Step 3 — Surface ambiguities and wait

- Never guess silently or post inline replies when feedback involves:
  - A product or public API design trade-off
  - An IntelliJ Platform (`IJPL`) change vs. a Jewel-level workaround
  - Multiple clean implementation paths with different compatibility costs
- Present the verified classification (confirmed, disproved, or hidden traps
  found) and concise, concrete options to the user, then wait for direction.

---

## 3. Reply & Thread Etiquette

- **Human review threads:** Do **not** auto-post inline replies to human review
  comments unless the user explicitly asks for them. Follow user preference—a
  single concise top-level summary comment after pushing fixes (explaining what
  was fixed and addressing any declined suggestions with source evidence) is
  often preferred over noisy per-thread chatter.
- **Automated bot threads:** With user confirmation, reply briefly or
  resolve/dismiss automated bot threads per project norms once disproved as a
  false positive—or, for code-addressed findings, **only after the fix has
  been pushed** (never resolve threads before pushing fixes). Note that external
  contributors on fork PRs may lack `resolveReviewThread` permission; if so,
  post a brief factual dismissal (with confirmation) or report which threads
  need maintainer resolution.

---

## 4. Batching, Scope Discipline & Anti-Bloat Guard

- **Single-commit batching (`pull-request.md` §10):** Batch all accepted review
  fixes, CI repairs, and rebase updates into the single PR commit with
  `git commit --amend`, keeping everything local until the user validates the
  recap and any comment reply drafts (unless told otherwise). Never leave extra
  review-fix commits on the branch.
- **Minimal diff surface:** Fix the verified root cause cleanly without adding
  unrelated refactors, speculative configuration knobs, or redundant wrappers.
- **Anti-infinite-loop ("enough is enough") guard:**
  - When running automated self-review loops to verify fixes, cap iterations and
    keep review criteria grounded in realistic caller and user behavior.
  - Do **not** spiral into endless fix rounds over theoretical, lottery-odds
    corner cases, layer speculative defensive branches onto production code, or
    accumulate dozens of redundant per-round test files onto the PR.
  - If secondary passes keep inventing diminishing-returns hypotheticals, stop,
    prune speculative over-engineering, keep only high-signal fixes and tests,
    and escalate any genuine remaining trade-off to the user.

---

## 5. PR Description & Review-Guide Hygiene

Keep PR metadata accurate and reviewer-friendly whenever updates change scope,
API surface, or visuals (`pull-request.md` §6, §8):

- **No process leakage:** Never leave agent workflow notes, internal review
  tallies, or fix-round commentary in the PR body. Use clean `[TODO]`
  placeholders for pending screenshots or recordings until uploaded via
  `pr-asset-upload`.
- **Architecture over file dumps:** Explain high-level functionality and
  component interactions using nested bullets and linkified key entry points
  rather than flat changed-file lists or raw Metalava dump inventories.
- **Formatting & validation:**
  - Keep prose unwrapped (one single line per paragraph or bullet) so GitHub
    does not render hard line breaks mid-sentence.
  - Keep `## Release notes` as the final level-2 heading and remove unused
    subsections (`pull-request.md` §7–§8).
  - Never add AI attribution anywhere in the PR title or body.
  - Validate the updated body file with
    `.agents/skills/jewel/release/scripts/validate_pr_body.py` (or
    `.claude/skills/jewel/release/scripts/validate_pr_body.py`) before running
    `gh pr edit --body-file`.
- **Top-level review guide on large PRs:** For multi-thousand-LOC PRs, consider
  posting or updating a concise top-level reading guide comment that:
  - Explains why the change ships as a single PR (when applicable)
  - Breaks down real production LOC separately from tests and generated dumps
  - Links relevant design docs or YouTrack specs
  - Lists the highest-value entry points for reviewers to read first

---

## 6. Explicit Re-Review Request After Pushing

- Pushing an amended commit updates `headRefOid` on GitHub, but it does **not**
  clear `CHANGES_REQUESTED` status or automatically notify reviewers to take
  another look.

- After pushing fixes (`git push --force-with-lease`), inspect `reviews` and
  `reviewRequests` to identify reviewers who requested changes or need a
  follow-up pass.

- With explicit user confirmation (matching `pull-request.md` §9b), re-request
  review:

  ```bash
  gh pr edit <pr> --repo <owner/repo> --add-reviewer <login>
  ```

- Follow merge-bot guardrails: never write `'ready to merge'` in PR discussion
  comments while `CHANGES_REQUESTED` or failing/pending checks remain.
