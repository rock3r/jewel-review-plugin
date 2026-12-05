# Jewel PR Review & Babysitter (`jewel-review`)

A portable, multi-harness plugin for reviewing and babysitting JetBrains Jewel and Jewel-adjacent IntelliJ Platform pull
requests (`JetBrains/intellij-community` and standalone `jewel`).

- **`jewel-review`** combines a zero-dependency deterministic diff pre-scanner (`jewel-pr-precheck.py`), upfront
  sibling-PR and `master` drift scanning, tiered multi-model analysis, cross-family second-opinion filtering,
  frontloaded real-asset visual reproduction, one-by-one interactive triage (`C` / `F` / `N` / `D` / `Q`), and direct
  GitHub draft review staging via `gh`.
- **`jewel-babysit-pr`** monitors already-open Jewel PRs through CI failures and fork reruns, upstream rebases,
  source-verified and empirically reproduced review feedback triage, local-until-approved validation checkpoints, PR
  hygiene, and explicit re-review requests while referencing the target checkout's `pull-request.md` contract.

```mermaid
flowchart LR
    S["§1 Setup & Scope<br/>worktree, reviews, precheck"] --> E["Fast-tier Fact-Finding<br/>delegates, LaF, sibling PRs"]
    E --> B["Bug-hunter Analysis<br/>4 thematic slices on large PRs"]
    B --> F["Frontier-reviewer Filter<br/>cross-family via Pioneer"]
    F --> V["Single Visual-Repro Subagent<br/>isolated real-asset repro"]
    V --> O["§2 Overview Pause"]
    O --> T["§3 Atomic Triage<br/>C / F / N / D / Q"]
    T --> D["§5 Draft Publish<br/>gh graphql + asset upload"]
```

## What Is Included

```text
jewel-review-plugin/
├── LICENSE                                  # Apache-2.0
├── CHANGELOG.md                             # Release history
├── README.md
├── plugin.json                              # Agents Plugin Spec + OpenAI interface extension
├── .claude-plugin/
│   ├── plugin.json                          # Claude Code plugin manifest
│   └── marketplace.json                     # Claude Code marketplace catalog
├── .codex-plugin/plugin.json                # Codex plugin manifest
├── assets/jewel-logo.svg                    # Jewel logo
└── skills/
    ├── jewel-babysit-pr/
    │   ├── SKILL.md                         # Post-creation PR babysitting & orchestration
    │   └── references/
    │       ├── ci-and-rebase.md             # CI log diagnosis, blind spots, and fork rebases
    │       └── review-response.md           # Review triage, repro-first, anti-bloat, re-review
    └── jewel-review/
        ├── SKILL.md                         # End-to-end review workflow & orchestration
        ├── evals/evals.json                 # Hillclimbing review evaluation scenarios
        ├── references/
        │   ├── review-checklist.md          # Jewel & IJPL technical checklist + AI-slop audit
        │   ├── review-style.md              # Voice, tone, thread etiquette, formatting, anchors
        │   └── spectre-repro.md             # Visual reproduction & pixel-verification rules
        └── scripts/
            ├── jewel-pr-precheck.py         # Zero-dependency Python 3 deterministic diff scanner
            └── jewel-review-lint.py         # Pre-flight linter for triage, comments, and Spectre
```

## Requirements

- **Required:** `git`, `gh` (authenticated), `python3` (3.9+ standard library only)
- **Recommended:**
  - [`pioneer`](https://github.com/rock3r/pioneer) CLI for cross-family second-opinion filtering
  - [`spectre`](https://github.com/rock3r/spectre) CLI for window-scoped Compose Desktop and IntelliJ IDE visual reproductions
  - `PR_ASSET_UPLOAD_TOKEN` env var (Jewel team standard at `https://static.sebastiano.dev/upload`) for uploading
    confirmed visual captures in `§5`; if missing, any available method for hosting hotlinkable images/videos works as
    fallback

## Installation

### Claude Code

```bash
/plugin marketplace add rock3r/jewel-review-plugin
/plugin install jewel-review@jewel-review
```

### OpenAI Codex

```bash
codex plugin marketplace add rock3r/jewel-review-plugin
codex plugin add jewel-review@jewel-review
```

### Antigravity & Agents-Spec Harnesses

Symlink or copy the repository root into your Antigravity or Agents-spec global `plugins/jewel-review` directory. The
harness reads `plugin.json` and loads `skills/jewel-review/` automatically.

### Pi, Cursor & Skill Hosts

Install via `npx skills add rock3r/jewel-review-plugin`, or point your agent configuration's skills path at
`skills/jewel-review/`.

## Model-Tier Architecture (`model-roles.json`)

Harnesses fetch [`https://sebastiano.dev/static/model-roles.json`](https://sebastiano.dev/static/model-roles.json)
dynamically when online to resolve current models per role, and fall back to the strongest available model in the
harness matching each tier description when offline or network-restricted:

| Manifest Role | Tier Description | Responsibility |
|---|---|---|
| `roles.fast` — Coordinator Shell *(optional)* & Fact-Finding | Fast lightweight tier | Setup, `jewel-pr-precheck.py`, parallel lookups (Swing delegates, LaF keys, sibling PRs, `.bzl`/POM metadata), interactive triage, `§5` publishing. Zero bug-finding or design judgment on this tier. |
| `roles.bug_hunters` — Full-Spectrum & 4-Slice Sub-Reviewers | Deep bug-hunting tier | Behavioral/dataflow analysis, API/compat critique, Swing parity, test quality. Uses 4 thematic sub-reviewers when diff > ~300–400 LOC or cross-cutting. |
| `roles.frontier_reviewers` — Pioneer Filter | Top reasoning tier *(distinct model family from the active `bug_hunters` model)* | Mandatory false-positive filter over 100% of candidate bugs, repeat-cluster architectural synthesis, and adversarial redesign counter-checks before visual repro or user triage. |
| `roles.workhorses` — Visual Repro Subagent & Optional Draft Sanity | Standard workhorse tier | One serialized subagent owning isolated Spectre repro harnesses/captures, plus optional fast pre-post `pioneer` sanity checks (`--network provider-only`) before `§5`. |
| `roles.decision_models` — Anti-Slop Prose Check *(optional)* | Structured classifier / decision tier | Optional `§3`/`§5` prose check pointing to the `publish-spec` skill (`rock3r/publish-spec`: `references/house-style.md` + `scripts/judge-prose.mjs` / `references/prose-calibration.json`); never a binary AI-authorship detector. |

> Do not use `roles.cheapest_and_dumb` for code review, fact-finding, or coordination—that tier is reserved strictly
> for session naming and simple summaries.

## Pre-Check CLI Usage

Run the deterministic pre-scanner directly against any branch range or piped diff:

```bash
# Scan a PR branch range
python3 skills/jewel-review/scripts/jewel-pr-precheck.py --base origin/master --head HEAD

# Scan a GitHub PR diff via stdin
gh pr diff <pr-number> | python3 skills/jewel-review/scripts/jewel-pr-precheck.py --stdin

# Run built-in self-tests
python3 skills/jewel-review/scripts/jewel-pr-precheck.py --self-test

# Lint triage cards, GitHub comment drafts, or Spectre captions/harnesses
python3 skills/jewel-review/scripts/jewel-review-lint.py --mode triage --issue 2 --file draft.md
python3 skills/jewel-review/scripts/jewel-review-lint.py --self-test
```

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
