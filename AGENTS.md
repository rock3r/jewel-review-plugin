# Contributing to `jewel-review-plugin`

Guidelines for coding agents editing this repository:

- **Write general principles, not PR-specific patches:** Distill lessons from past PR reviews into durable engineering,
  UX, and style principles rather than overfitting rules to one bug, class name, or phrasing example. Keep any example
  clearly illustrative (`e.g., ...`) rather than baking PR-specific identifiers or narrow special cases into policy text
  or `evals.json` assertions.

- **Keep instructions portable and clean-room:** This plugin targets multiple agent harnesses (Claude Code, Codex,
  Antigravity, Pi, Cursor). Never reference confidential project names, internal model codenames, private wrapper
  tools, or local home/machine filesystem paths.

- **Keep `SKILL.md` scannable:** Reserve `skills/jewel-review/SKILL.md` for workflow structure and orchestration; place
  detailed technical checklists, style guidance, and visual-reproduction rules in `skills/jewel-review/references/`.

- **Avoid instruction contradictions:** When updating or removing a rule (such as bundling vs. splitting items, heading
  formats, or backtick conventions), grep across `SKILL.md`, `references/`, `scripts/`, and `evals/` so stale wording
  does not survive elsewhere.

- **Release & verification hygiene:**

  - Keep `version` synchronized across `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
    `skills/jewel-review/SKILL.md`, `skills/jewel-babysit-pr/SKILL.md`, and `CHANGELOG.md`.

  - Keep the `README.md` directory tree and GitHub release notes concise and readable for human reviewers.

  - Before committing, run:

    ```bash
    python3 skills/jewel-review/scripts/jewel-review-lint.py --self-test
    python3 skills/jewel-review/scripts/jewel-pr-precheck.py --self-test
    python3 -m json.tool skills/jewel-review/evals/evals.json > /dev/null
    rumdl check --no-cache .
    ```
