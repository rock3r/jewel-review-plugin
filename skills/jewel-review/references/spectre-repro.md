# Spectre Visual Reproduction Guide

Visual proof turns subtle layout, icon, shader, and theme math into immediate
evidence during Issue Triage (`§3`) and GitHub Draft Publishing (`§5`). Follow
these rules strictly so visual repros are fast, honest, and non-disruptive.

---

## 1. When to Trigger (Observable Pixel Impact, Any Severity)

Trigger visual reproduction for **every surviving Pioneer-validated suspect**
and **every intentional or ambiguous pixel-rendering change surfaced for
confirmation** whose behavior alters **rendered pixels**, including:

- Icon or SVG variant fallback, aspect-ratio stretching, rasterization/HiDPI
  (`OBJ_SCALE`) scaling
- Clipping, overflow, alignment, padding, or off-by-one bounds
- Colors, LaF fallbacks, `iconTint` leaks, `GrayFilter` / SKSL disabled shaders
- Typography, RTL / `TextDirection`, popup bounds, borders, or visual states
  (`hover`, `pressed`, `focused`, `selected`, `disabled`)
- UI or icon tests whose broken setup paints the wrong icon/pixels while
  assertions still pass (never answer a *"show examples"* question on
  layout/scaling math with mental arithmetic alone)
- Dynamic 1-frame, animation, or resize-drag layout bugs when visible layout
  artifacts occur (capture via paused-clock frame comparison or animated WebP)

**Trigger by observable visual impact—not file location or severity:**

- Even if the bug lives inside non-UI helper/pipeline code (e.g.,
  `SizeVariantSupport`, `IconRendererManager`, `SizeVariantPolicy.Fitting`),
  reproduce it visually whenever it alters rendered pixels.
- Run repros across **all severities** (including `Low/Nit`) when rendered
  pixels are affected.

**When NOT to trigger:**

- **Never** launch Spectre for deterministic runtime crashes, thrown exceptions
  (`IllegalArgumentException`, `NPE`), or backend logic failures that do not
  render misaligned/wrong pixels—screenshots of mock error boxes add noise where a
  unit test or focused code slice is clearer.
- Skip Spectre on dynamic layout bugs **only** when a deterministic layout or
  paused-clock test already proves exact bounds without needing visual
  inspection, and state that explicitly.

---

## 2. Frontloaded Execution & Background Triage Queue

- **Frontload before triage (even on rebases or incremental pushes):** Run
  visual repros after Pioneer filtering and **before** `§2`/`§3` starts so
  triage never stalls between one find and the next—do not skip upfront visual
  repros after a branch rebase or on short `"new push"` / watch-triggered delta
  rounds. Before running follow-up captures on a stacked feature, scan active
  sibling/stack PRs and exclude already-fixed bugs.
- **One serialized Visual Repro subagent only:** Dispatch **one** serialized
  Visual Repro subagent (`roles.workhorses`, fallback `roles.bug_hunters`) to
  own harness authoring, build/capture, and pixel-vs-caption self-checks
  sequentially across all visual suspects. Never author harnesses or run
  Gradle/Bazel/Spectre builds inline in the Coordinator, and never launch
  parallel Spectre instances on `out/worktrees/review-<pr>`, which collide on
  build locks and desktop windows/focus.
- **Immediate serialized queue on mid-triage requests:** If the user asks for a
  missing visual or requests a redo during `§3`, queue it immediately onto that
  **one serialized Visual Repro subagent** (message the existing subagent via
  your harness's subagent messaging mechanism, or spawn it if none ran upfront)
  without pausing to ask permission first and without building inline in the
  Coordinator, log the tentative call or `Hold pending visual` in `§4`, and
  advance straight to the next triage item. Re-present only those queued items
  plus verified captures at the end of `§3` before `§5` (never carry `§2`
  fix-verification captures into `§3`).
- **Ban silent `§5` visual swaps:** Never swap a redone capture silently at `§5`;
  every asset uploaded in `§5` must be shown and confirmed first.

---

## 3. Real Assets, Variant Glyphs & Matching Themes (Obvious at a Glance)

- **Real repo assets, actual pipelines & one consistent glyph set:**
  - Reserve **real repo assets** for bugs that depend on real asset
    geometry, shaders, tinting, or path metadata (for example stroke rules,
    disabled gray filters, or theme path patching).
  - **Zero fabricated comparison panels:** Every panel in a comparison
    capture (`"Legacy"`, `"Expected"`, `"Swing"`, `"Compose"`) must execute
    the **actual** rendering or lookup pipeline it labels—never bypass the
    real pipeline with a direct-draw shortcut or hardcoded mock just to
    illustrate expected or baseline output.
  - **One consistent, self-identifying glyph set:** For variant, scale, or
    size-selection comparisons, generate and reuse **one consistent set of
    pixel-grid-aligned self-identifying glyphs** (encoded shapes or labels,
    never color-only squares or lookalike icons) across all related captures
    in the PR so the selected variant and size are obvious at a glance.
  - **Crisp pixel-grid geometry (zero `<text>` antialias):** Draw generated
    glyph SVGs using pixel-grid-aligned `<rect>`/`<path>` geometry rather
    than SVG `<text>` (which suffers hinting/antialias blur), and **omit
    top/bottom horizontal borders on tiny sizes (`<= 10×10`)** so borders
    never collide with or blur the glyph.
- **Make subtle pixel diffs obvious at a glance & keep card labels
  consistent:**
  - Include a `"what to look at"` caption paired with a zoomed crop or external
    callout marker when subtle variant skips or 1px shifts would otherwise blur
    together. Keep `1x` / `Magnified` labels symmetric across compared panels
    and verify exact card-vs.-header dimensions.
  - Keep measurement labels and terms consistent across every panel in the
    same capture—never switch terms silently (e.g., from `logical` to an
    unexplained `design` label on one card) without defining any difference
    clearly in plain English.
- **Ban `drawRect(...)` and dashed stroke bounds overlays:**
  - Java2D `drawRect(0, 0, w, h)` (`w+1 x h+1` + stroke straddle) and synthetic
    `<rect x="1" y="1">` inset SVGs create fake off-by-one or clipped bounds.
    Use a **filled contrasting `iconWidth x iconHeight` background tile**
    instead, or draw any external marker cleanly **outside** measured bounds.
- **Verify Jewel chrome, classpath & CLI args:**
  - Build repro windows with **Jewel chrome** (never Material components/themes)
    and verify classpath completeness before running.
  - When passing negative scroll-wheel deltas to `spectre scroll-wheel`, insert
    `--` before negative arguments (e.g., `spectre scroll-wheel "$SID" ... -- -5`).
- **IDE-only & static Java2D/Swing drawing bugs:**
  - For bugs in `ide-laf-bridge`, LaF keys, `patchHiDPI`, `JBUI`, IDE
    popups/tool windows, or IDE settings/filters, **never** simulate in
    `int-ui-standalone`.
  - For live Compose UI, theme switches, animations, and popups/input in IDE,
    build a small throwaway test plugin / action and use **Spectre's IntelliJ
    support** (`ComposeAutomator.inProcess` or `spectre attach <pid>`) so the
    real IDE LaF, scaling, and Swing interop run.
  - For purely static Java2D/Swing drawing bugs with no live Compose UI, theme
    switch, or pointer interaction, the serialized `roles.workhorses` subagent
    may generate an isolated **off-screen real-pipeline render** (`1x` +
    nearest-neighbor zoomed cards) executing the actual Swing/icon pipeline,
    cleaned from tracked files.
- **Theme matching:**
  - Default to **Light** theme for general repros.
  - **Match the triggering theme(s)** (`Dark`, `Darcula`, `Islands`, `High
    Contrast`, or live theme switches) whenever the defect occurs in or across
    those themes.

---

## 4. Capture Hygiene, Titles, Focus & Pixel-vs-Caption Verification

- **Ban triage numbering in capture headers/captions:** Never stamp `Issue #N:`,
  `#7b:`, or `N/M` inside Spectre window titles, headers, or captions (numbering
  drifts mid-session and leaks internal tally state). Use descriptive bug names
  instead.
- **Window-scoped captures only:** Use `spectre capture <session-id>` (or
  cleanly cropped IDE-window captures)—**never** full-screen desktop
  screenshots.
- **Zero focus or input hijacking:** Normal Gradle builds, Spectre launches, and
  repro windows must not steal keyboard focus, mouse cursor, or active window
  focus.
- **Batch rare OS-level input/focus checks behind an interruption banner:**
  - Only when a bug genuinely requires real OS-level input/focus (e.g., native
    `AltGr`, popup focus steal, global `AWTEventListener` dispatch), batch those
    checks together and display a small on-screen banner/window while they run:

    ```text
    OS-level input/focus needed, please don't interact with the machine while they're running.
    sorry for the interruption
    ```

- **Self-inspect every capture before displaying or queueing for `§5`:**
  1. Check for self-inflicted harness layout bugs—card titles, subtitles, or
     annotations overflowing or colliding with card borders, overlapping
     labels/icons, `SwingPanel` clipping or misalignment, or unstyled generic
     containers—and widen cards, wrap text, or fix the harness before sharing.
  2. **Verify rendered pixels match every caption and claim** in both the repro
     window's labels and the finding text (for example, never present a capture
     captioned *"Both icons stroked in white"* when one icon is visibly green).
     If the pixels contradict the claim or fail to prove it, fix the harness or
     drop the capture—never attach contradictory proof.

---

## 5. Display in Triage (`§3`) vs. Upload at Draft Publish (`§5`)

- **During `§3` Issue Triage:** Surface **local** cropped Spectre `.png` /
  `.webp` / `.svg` files inline on their own paragraph using `![alt](path)`—never
  as `[file.png](path)` links on `Anchor:` and never using placeholder remote
  upload URLs—and do not upload anything yet (the user may drop or reframe
  suspects). Always write regenerated captures to a new versioned filename
  (`-v2.png`) instead of overwriting a previously shown file so chat UIs never
  display stale cached images.
- **During `§5` Draft Publish:** Upload **only confirmed comments' assets** via
  `PR_ASSET_UPLOAD_TOKEN` (`https://static.sebastiano.dev/upload`) as the Jewel
  team standard—or, if `PR_ASSET_UPLOAD_TOKEN` is missing, use *any* available
  method to host/upload hotlinkable images or videos onto the PR:
  - For public JetBrains repos (`JetBrains/intellij-community`,
    `JetBrains/jewel`), use `X-Asset-Visibility: public` with `X-Asset-Owner`,
    `X-Asset-Repo`, `X-Asset-Pr`, and `X-Asset-Name`.
  - Prefer `image/png` for static comparisons and animated `image/webp` (with
    optional `.mp4` link fallback) for short recordings so GitHub renders them
    inline via `camo`.
- **Isolate harnesses from the PR worktree & retain visual temp assets:** Keep
  standalone repro scripts, render runners, and generated assets (glyph packs
  and local captures) in a per-PR temp directory outside the git worktree
  (e.g., `$TMPDIR/jewel-review-<pr>-visuals`)—never leave untracked or temporary
  repro files inside tracked module trees where build/check tools flag a dirty
  tree, and delete any unavoidable temporary module test file immediately after
  capture. Retain `$TMPDIR/jewel-review-<pr>-visuals` until the review worktree
  is removed so redos and multi-round re-reviews can reuse assets immediately
  instead of rebuilding them from scratch.
