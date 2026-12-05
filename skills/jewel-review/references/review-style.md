# Jewel PR Review Style Guide

Practical rules for voice, tone, thread etiquette, honest `[AI find]`
attribution, behavior-first formatting, diagrams, and GitHub diff anchors.

---

## 1. Core Philosophy & Tone Calibration

Code review is a dialogue between peers about shared correctness and
maintainability. Assume good intent, explain *why* something matters, ask
questions when exploring, and state facts directly when certain.

- **Peer vs. external contributor calibration:** Keep reviews direct and concise
  with core Jewel maintainers. With external or first-time contributors, invest
  extra patience, link canonical docs or examples, and explain Jewel/Swing
  context instead of terse shorthand.
- **Directness when it matters:** Do not dilute real bugs, design flaws, or
  hacky workarounds with fake `Nit:`, hedging modifiers (`"is a bit..."`), or
  overly deferential phrasing when an issue is clear. Critique the code—never
  the author—plainly calling out smells, footguns, and band-aids with concrete
  reasoning, and propose fixes directly. When outlining a multi-step redesign,
  state the core architectural principle in plain English before the numbered
  steps.
- **Feedback balance (~80% technical / ~15–20% specific praise):** Acknowledge
  genuinely good catches or clean directions specifically; never use generic
  filler praise.
- **Emoji (very sparingly):** At most one in ~170 comments, never more than one
  per comment. Never gatekeep, condescend, use dramatic language, or write vague
  `"consider doing X"` boilerplate.

### Questions vs. Statements & Request Patterns

- **Lead with questions (~60% of requests)** for design choices, trade-offs,
  and suspicions (`"Wouldn't this leave ContextMenu unstyled...?"`, `"Is the
  lifecycle here guaranteed singleton-only?"`).
- **Use direct statements for verified facts** (`"Looks like a stray debug
  println"`).
- **Qualify uncertainty honestly & avoid premature status claims:** State
  uncertainty directly (`"This seems suspicious because... Can you clarify?"`),
  and never imply unsubmitted `CHANGES_REQUESTED` status before draft reviews
  exist.
- **Sparse-KDoc restraint:** Match the surrounding file's KDoc density (do not
  demand KDoc in undocumented styling files), and bundle repeated missing-KDoc
  asks onto the first symbol only.
- **No internal tally leaks:** Never expose `Issue #N`, `Suspect #N`, or
  `comment #7` tally IDs to users or in GitHub comments.

Always pair a request with its reason:

| Pattern | Use For | Example |
|---|---|---|
| `"Can we..."` / `"I'd suggest..."` | Clear fixes & standard requests | `"Can we drop this?"` / `"I'd suggest adopting..."` |
| `"Could we..."` | Genuinely discretionary asks | `"Could we simplify this helper?"` |
| `"Should we..."` | Open design & visibility trade-offs | `"Should this be internal?"` |
| `"Shouldn't we..."` | Expectations framed as questions | `"Shouldn't this return null?"` |
| `"Please..."` | Direct standards enforcement | `"Please use JewelLogger"` |
| `"I'd rather..."` / `"I'd prefer it if..."` | Design preference with reasoning | `"I'd rather X because Y"` |

---

## 2. Thread Etiquette & AI Provenance

- **Joining human threads (ban meaningless `+1` echoes & fixed-thread noise):**
  Never open a duplicate thread for an issue another reviewer already raised,
  and never post a pure `+1`, `"I agree"`, or `"same here"` reply (skip `"+1 here
  too"` echoes). Leave **all** verified-fixed prior threads quiet (even when
  unresolved on fork PRs or repos without write access—never post *"verified
  fixed, please resolve"* handoff noise). Join an existing human thread **only**
  when adding concrete new value—such as new reproduction evidence/screenshots,
  another affected theme or layout surface (`Islands Light`,
  `SquareStripeButtonLookVerticalText`), stack compatibility verification, a new
  related regression (`HoledIcon` alignment), or a tie-breaking design
  decision—and acknowledge their point naturally (`"Building on
  @person's point..."`).
- **AI bot-thread etiquette:**
  - Never duplicate an automated bot finding in a new thread.
  - If a bot caught a real bug, reply briefly in-thread to endorse/sharpen it
    (noting if high priority).
  - If a bot posted a false positive, quota noise, or over-engineering
    suggestion, **explicitly dismiss it** (`"Ignore this bot comment—<reason>"`)
    so authors do not waste time on non-issues.
- **Always-prefixed `[AI find]` / `[Unverified AI find]` / `[AI+human find]` in
  `§5` GitHub Comments & Hybrid Attribution:**
  - Omit `[AI find]` and AI-assigned severity badges (`[Critical]`, `[High]`,
    `[Medium]`, `[Low/Nit]`) during human-facing `§3` Issue Triage (render as
    `### 1/15 — <Title>`, marking only **`[Unverified]`** when unverified on
    target OS/Windows/monorepo), record provenance and the user's `C`/`F`/`N`
    decision in `§4`, and apply `[AI find]` (plus `Nit:` **only** when the
    user picked `N`) **when drafting or posting comments to GitHub in `§5`**.
  - In `§5`, always place `[AI find]`, `[Unverified AI find]`, or `[AI+human find]`
    at the **start** of every GitHub PR comment—never append attribution at the
    bottom (appending buries the lead), and never prompt the reviewer `"with/without
    [AI find]"`.
  - **Hybrid human + AI contributions:**
    - Use **`[AI+human find]`** when human smell intuition and AI root-cause
      analysis uncovered or proved the issue together.
    - Use inline **`**[Human insight]**`** inside an `[AI find]` comment when
      the bug was AI-found, **and** the human supplied the systemic diagnosis or
      redesign direction.
    - **Drop `[AI find]` and `[AI+human find]` completely** when a human
      substantially reframes the comment, uncovers the real/primary issue, or
      triggers a targeted check off another human's thread and supplies explicit
      first-person framing prose (e.g., AI flagged only a minor
      `ModifiersFactory` detail while the human spotted the duplicate
      `forceDarkVariant()` API, or the reviewer asks to check a peer's thread
      using their own first-person voice). Over-crediting AI for human-driven
      reframings or human-voiced replies skews telemetry just like omitting the
      tag on true AI catches.
  - `[AI find]`: Verified or locally reproduced deep catch (attach concrete
    trigger path and minimal reproducer / test / capture when possible).
  - `[Unverified AI find]`: Relies on target-OS, Windows Bazel, or Ultimate
    monorepo behavior not verified locally; explicitly state what was not
    checked.

---

## 3. Readable Behavioral Prose (Triage & Drafted Comments)

Apply **`What` (outcome first) -> `Why` -> `Where` (compact code slice)** to
**both** Issue Triage (`§3`) and drafted GitHub PR comments (`§5`):

- **Hard inline backtick budget, causality & plain-English outcome first:**
  State causality upfront (**PR regression / bug in new PR code**, **PR edit
  masking a pre-existing bug/diagnostic**, or **untouched pre-existing bug**),
  and lead with 1–2 plain-English sentences stating what breaks for callers or
  users and why. Ground subtle timing, concurrency, OS-dependent, or
  compiler/bytecode/CI-check failures in a concrete mechanism/trigger upfront
  so they never sound opaque (*"breaks `<check>`"* must briefly explain why the
  code triggers the check and what mismatch CI reports). Keep inline backticks
  to **`<= 3–4` spans per prose paragraph or bullet** and **`0–1` in the
  title**: keep Paragraph 1 to a short 1–2 sentence outcome (`<= 2` symbols),
  move multi-symbol mechanics into Paragraph 2 or a code block, and split dense
  condensed `§5` drafts into 2–3-backtick sentences or paragraphs so every
  paragraph stays under the 4-backtick cap. **Never strip backticks off real
  Kotlin identifiers just to beat the counter**, and **never wrap plain numbers
  (`20x20`), booleans, log levels, release versions (`v0.31`), issue IDs
  (`JEWEL-1000`), PR numbers (`#3215`), or commit hashes in backticks**. Never
  paste raw analyzer booleans or 10-identifier call chains into prose.
- **Keep file/line references on `Anchor:` only:** Do not litter prose with
  inline `:line` citations.
- **Triage (`§3`) vs. GitHub (`§5`) code blocks:**
  - **In `§3` chat triage (no GitHub diff visible):** Keep bare/unlabeled
    ```` ```kotlin ```` slices focused (`<= ~6` lines) around the exact current
    PR code (`Before`) showing the causal link—never stitch disconnected blocks
    with `...` where the causal hop vanishes (split into two tiny labeled blocks
    when cross-file). When showing a multi-line replacement in chat, prefer a
    compact unified ```` ```diff ```` (`-`/`+`) block over two duplicate
    full-function blocks, and if keeping two small blocks (`1–3` lines), label
    them `Current (PR):` vs. `Suggested after:`.
  - **Architectural proposals (`§3` & `§5`):** Pitch the clean, counter-checked
    redesign as a concise **high-level architecture + boundary invariants +
    proof** (short signature sketches at most)—never multi-viewport full-file
    patch code, broken unedited drafts, internal tracker IDs, or process
    disclaimers. Consolidate shared-root Systemic Cluster symptoms into one
    unified architectural thread instead of scattering per-symptom comments.
  - **In `§5` GitHub inline comments (diff hunk already visible above):** Never
    duplicate `// Before` slices. Put your explanation and closing question/ask
    **above** the code, and place an indented, directly apply-able ```` ```suggestion ````
    block **at the very end** whenever proposing a clean replacement over an
    exact `start_line..line` anchor (for multi-spot or structural redesigns, use
    a prose ask or short signature sketch instead).

### Word-Salad vs. Plain-English Examples

**Before (word salad + raw analyzer shorthand + missing slice):**

```text
9/15 — [Medium] [AI find] `@WxH` variant check loads base light file
In [DataLoaderImageResourceHolder.kt](foo.kt), `baseDesignSize` calls
`resolve(variant, emptySet())` without `DARK`/`STROKE` `imageModifiers`,
so `20x20` dark variant mismatches whenever light `base` size differs.
```

**After (`What` -> `Why` -> `Where` with exact current PR slice):**

````text
### 9/15 — Swing validates `@WxH` variants against light dimensions

Anchor: [DataLoaderImageResourceHolder.kt](file:///path/to/DataLoaderImageResourceHolder.kt#L120)

When checking whether a dark variant matches 20x20 pixels, Swing loads the file
without Dark Mode or Stroke modifiers, so it measures the light file instead.
A valid dark variant is then rejected whenever the light icon uses a different
size.

```kotlin
val actual = designSize(variant) // imageModifiers omitted -> measures light size
```

Suggested fix: Pass the active modifiers into both base measurement and
variant validation.
````

- **Put the ask before trailing code/suggestions on its own paragraph:** Add a
  blank line around the closing question or request rather than burying it
  inside a dense paragraph, and keep trailing ```` ```suggestion ```` blocks
  last.
- **Unpack parentheticals & use plain words:** Avoid mid-sentence or heavy
  trailing parentheticals; split caveats and secondary benefits into clean
  follow-up sentences, and prefer plain readable phrasing over terse shorthand.
  Keep casing after colon-separated bold leads consistent (lowercase unless
  starting a proper noun). Prefer `"On the other hand"` over `"Conversely"`,
  `"methods"` over `"probes"`, and drop filler adverbs like `"routinely"`.
- **Separate unrelated nits:** Never tack an unrelated KDoc or cross-file style
  nit onto a behavioral comment; keep it as its own thread, and reserve
  `PS/nit:` strictly for trivial cleanups within the exact symbol or component
  already under discussion.
- **Prose polish & optional anti-slop gate (`publish-spec`):** Follow the
  **`publish-spec` skill** (`rock3r/publish-spec` — `references/house-style.md`
  Plain Technical English and `"Avoid formulaic AI output"` rules) when writing
  triage summaries (`§3`) and drafted PR comments (`§5`). When a
  `roles.decision_models` endpoint from
  `https://sebastiano.dev/static/model-roles.json` is configured, optionally run
  `publish-spec`'s `scripts/judge-prose.mjs` + `references/prose-calibration.json`
  slop and meaning-preservation check—never use binary AI-authorship detectors.

### Comment Structure Templates

**Critical regressions (step-by-step chain):**

```text
[AI find] I think this can break:

* First bad thing happens because...
* Then second bad thing because...

So if X occurs, Y will happen and Z will fail.
```

**API & design questions:** Explain why the current shape is awkward, then give
concrete alternatives (`"I'm not a fan of the nullable height. I'd rather default
it to width, or split separate scaling helpers..."`).

**Breaking changes:** Acknowledge the convention vs. compatibility trade-off
explicitly (`"That's arguably the cleaner Compose convention, but it's a
behavioral breaking change—every caller without fillMaxWidth() would suddenly
shrink-wrap."`).

**Nits:** Prefix with `Nit:` and still state *why* (`"Nit: use the interface
rather than the concrete map implementation, since callers here don't care
about ordering."`).

**Minimal-reproducer template (subtle/coupled bugs):** Lead with a 1-sentence
TL;DR, include a small runnable snippet, and attach a short screen
capture/recording if visual.

**Systemic architectural redesign template (`§3` & `§5`):** State the root
cause in 1–2 sentences, give the core principle and boundary invariants in short
1–2-symbol paragraphs (fitting cleanly inside the 4-backtick limit), note
compatibility/module boundaries, and finish with a compact signature sketch or
verification/test checklist.

---

## 4. Diagrams & Visuals in GitHub Comments

- **Never emit raw inline `<svg>` HTML:** GitHub's GFM sanitizer strips `<svg>`
  tags, leaving broken markup.
- **Use native ```` ```mermaid ```` diagrams** for dense scaling/tolerance
  arithmetic, multi-layer traversal chains, state machines, or crash paths (zero
  upload needed; renders inline on GitHub).
- **Use `.svg` / `.png` / `.webp` diagrams or Spectre captures** alongside
  Mermaid when spatial geometry, layout bounds, or scaling differences are
  clearer visually: display local files inline during Issue Triage (`§3`), and
  upload confirmed assets only at `§5` Draft Publish via `PR_ASSET_UPLOAD_TOKEN`
  (`https://static.sebastiano.dev/upload`, Jewel team standard) or, if missing,
  any available method to host hotlinkable images or videos onto the PR.

---

## 5. GitHub Comment Anchor Placement Rules

GitHub renders a review comment **immediately below `line`** (highlighting
`start_line..line` when `start_line` is set) and replaces `start_line..line`
verbatim for ```` ```suggestion ```` blocks:

1. **Method / class / property comments -> anchor on the signature, NOT the
   closing brace:**
   - When commenting on a declaration as a whole (naming, visibility, KDoc,
     parameters, contract) without a full-body `suggestion`, set `line` to the
     declaration/signature line (or `start_line..line` across a multi-line
     signature).
   - **Never** set `line` to the closing `}`—that places the comment *after* the
     entire declaration.
2. **Multi-line blocks & suggestions -> exact `start_line..line` at comment end:**
   - Pass `"start_line": <first_line>, "start_side": "RIGHT", "line":
     <last_line>, "side": "RIGHT"` in the GitHub API payload rather than
     anchoring only on `<last_line>`.
   - Because GitHub replaces the entire anchored `start_line..line` span
     verbatim (including indentation), **only** emit ```` ```suggestion ```` when
     every replacement line matches that exact span cleanly, and place the
     ```` ```suggestion ```` block **at the very end** of the comment (below
     the prose/question).
3. **Top-level `review.body`:**
   - Leave the top-level review body **empty** on `PENDING` reviews and
     inline-only passes—never rehash inline comments in a summary list, and note
     that GitHub's UI drops staged `PENDING` `review.body` on submission anyway.
   - Reserve top-level `review.body` strictly for PR-level non-diff asks
     (release-notes fixes, reading guide) or a single consolidated overarching
     architectural verdict submitted via CLI `gh pr review --body-file` (or
     pasted by the user on submit). On multi-round `REQUEST_CHANGES` / `COMMENT`
     submissions, never pad `review.body` with unrequested *"previous-round
     fixes look clean"* recaps, and always wrap user-pasteable `review.body`
     text in a fenced ```` ```markdown ```` code block (never a `>` blockquote
     or plain prose).
4. **Verify against numbered source, diff hunks, cross-comment order & out-of-diff fallback:**
   - Check exact line numbers with `nl -ba <file>` on the PR head commit—never
     estimate from diff hunk headers.
   - Both `start_line` and `line` must fall inside the **same diff hunk**.
   - When an inline comment references another inline comment in the same file,
     check relative diff line order (`above` vs. `below`) rather than assuming
     triage order matches diff order.
   - When an issue hits an unchanged file, anchor on the closest in-diff
     sibling or caller and explain the relationship.
