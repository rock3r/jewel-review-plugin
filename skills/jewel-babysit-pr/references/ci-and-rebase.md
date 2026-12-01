# CI Monitoring, Diagnosis & Rebase Procedures

Detailed procedures for watching GitHub Actions checks, diagnosing failures,
catching CI blind spots, and re-triggering runs on fork PRs in
`JetBrains/intellij-community` or standalone Jewel.

---

## 1. Polling & Head-SHA Alignment

- **Always anchor checks to `headRefOid`:** After every force-push, previous
  workflow runs remain visible on the PR timeline. Compare each run's
  `headSha` against the current `headRefOid` from `gh pr view`:

  ```bash
  gh pr view <pr> --repo <owner/repo> --json headRefOid,mergeable,mergeStateStatus,statusCheckRollup
  gh run list --repo <owner/repo> --commit <headRefOid> --json databaseId,name,status,conclusion,headSha,url
  ```

- **Cover all required gates:** Track every required workflow job—build/test
  jobs, API/Metalava checks, Bazel sync (`Check that the Bazel build is
  up-to-date`), and `PR formalities` (single-commit count, `[JEWEL-xxx]`
  subject format, and YouTrack issue status). Because GitHub CI does not check
  `platform/jewel/RELEASE NOTES.md`, verify that file is untouched locally per
  `pull-request.md` §9.

- **Avoid premature green calls or tight busy loops:** Schedule periodic waits
  rather than spinning in shell `sleep` loops. Never declare CI green while any
  required check is `QUEUED`, `IN_PROGRESS`, or missing for `headRefOid`.

---

## 2. Reading Failed Job Logs

Do not guess from high-level check summaries or truncated annotations. Inspect
the exact failing job output:

1. List failing or timed-out jobs in the workflow run to get `<job_id>`
   (`databaseId`):

   ```bash
   gh run view <run_id> --repo <owner/repo> --json jobs \
     --jq '.jobs[] | select(.conclusion == "failure" or .conclusion == "timed_out") | {databaseId, name, conclusion}'
   ```

2. Fetch raw logs and strip ANSI escape sequences before reading or quoting:

   ```bash
   gh api --allow-escape-sequences \
     repos/<owner>/<repo>/actions/jobs/<job_id>/logs \
     | python3 -c "import re, sys; print(re.sub(r'\x1b\[[0-9;?]*[ -/]*[@-~]', '', sys.stdin.read()))"
   ```

3. Read from the actual compiler diagnostic, detekt violation, Metalava diff, or
   failing test stack trace upward to verify the exact target and command that
   failed.

---

## 3. Classifying Failures: Regression vs. Flake vs. Infra

Before changing production code, classify every failure using concrete evidence:

- **PR regression:** The error compiles or tests code modified by the PR, trips a
  Metalava/API dump or detekt check introduced by the diff, or breaks a caller
  affected by the PR's API/behavior change. Reproduce and fix locally, adding a
  targeted regression test if none covered that path.
- **Unrelated `master` flake:** The failing test lives outside PR-touched
  modules and their transitive dependents, and fails with an identical
  signature on recent `master` runs or unrelated open PRs.
- **CI infrastructure timeout or worker failure:** The log shows runner
  preemption, Bazel remote/worker timeout, or transient environment failure
  unrelated to code changes.

State the classification and log evidence clearly to the user before deciding
whether to edit code or simply re-trigger CI.

---

## 4. CI Blind Spots & `master` Drift

A green CI status on GitHub does not guarantee every test ran or every upstream
invariant held:

- **Gradle-excluded tests vs. Bazel test tags:** Inspect `BUILD.bazel` and
  `.github/workflows/jewel-checks.yml` to check whether a Gradle-excluded test
  target actually runs on GitHub Actions (only Bazel targets tagged
  `requires-display` for headful Spectre standalone tests or `jewel-ide-e2e`
  for IDE E2E tests execute there; headless `jps_test` targets such as
  `ide-laf-bridge` IDE-fixture tests run on internal CI only). Verify
  `requires-display` / `jewel-ide-e2e` tags on headful or E2E targets, and run
  headless `jps_test` targets skipped by GitHub Actions locally via Bazel
  (`pull-request.md` §4e) rather than assuming green PR checks exercised them.
- **JPS-to-Bazel synchronization (`pull-request.md` §4f):** Whenever `.iml`,
  `modules.xml`, module dependencies, or test source roots change, run
  `./build/jpsModelToBazelCommunityOnly.cmd` from the worktree root. Inspect
  the generated diff carefully so valid Bazel changes are amended into the
  commit while spurious generator noise (such as unrelated `android/` diffs) is
  discarded.
- **Library version bumps & `master` drift:** On long-lived PRs, check whether
  upstream `<baseRefName>` bumped Jewel's library version or changed shared APIs
  since the branch diverged. Version bumps rename or update files under
  `metalava/`, which look confusing until you rebase onto
  `<upstream-remote>/<baseRefName>` and regenerate API dumps / Metalava
  baselines cleanly (`pull-request.md` §4c–§4d).
- **Bazel generated file lists:** After rebasing onto `<baseRefName>`, inspect
  recent commits touching `platform/jewel/` and
  `build/bazel-generated-file-list.txt` to catch newly added modules, renamed
  targets, or test wiring conflicts.

---

## 5. Fork Rerun Boundary & Re-Triggering CI

External/fork contributors on `JetBrains/intellij-community` normally lack write
or admin permissions needed for `gh run rerun --failed`. Do not waste turns
retrying unauthorized rerun calls or waiting indefinitely when a fresh push can
re-trigger CI cleanly.

After passing the local validation checkpoint with the user (or when pre-approved
to push):

1. **Preferred — rebase onto latest upstream base branch:** Resolve
   `<upstream-remote>` via `git remote -v` and `<baseRefName>` from `gh pr view`
   (typically `mainline` and `master` in `intellij-community`, or `upstream` /
   `origin` in standalone forks):

   ```bash
   git fetch <upstream-remote> <baseRefName>
   git rebase <upstream-remote>/<baseRefName>
   ```

   - Resolve any conflicts, check upstream landings in `platform/jewel/` and
     `build/bazel-generated-file-list.txt`, and run
     `./build/jpsModelToBazelCommunityOnly.cmd` if JPS/module/test files
     changed.
   - Re-run affected local gates from `pull-request.md` §4 before pushing.
   - Push with `git push --force-with-lease <remote> <branch>`.

2. **When `<baseRefName>` has not moved:** Bump the single commit SHA cleanly
   and force-push so GitHub schedules a fresh CI run on the new `headRefOid`:

   ```bash
   git commit --amend --no-edit
   git push --force-with-lease <remote> <branch>
   ```

Only push after the user validates the local recap and approves pushing (unless
explicitly told otherwise). Once pushing is approved, try the push first so any
SSH, hardware-token, or password-manager prompt can trigger; only pause and ask
the user if the push or interactive auth fails or times out.
