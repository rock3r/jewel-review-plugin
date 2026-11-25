# Spectre Visual Reproduction Guide

Visual proof turns subtle layout, icon, shader, and theme math into immediate
evidence during Issue Triage (`§3`) and GitHub Draft Publishing (`§5`). Follow
these rules strictly so visual repros are fast, honest, and non-disruptive.

---

## 1. When to Trigger (Observable Pixel Impact, Any Severity)

Trigger visual reproduction for **every surviving Pioneer-validated suspect**
whose failure changes **rendered pixels**, including:

- Icon or SVG variant fallback, aspect-ratio stretching, rasterization/HiDPI
  (`OBJ_SCALE`) scaling
- Clipping, overflow, alignment, padding, or off-by-one bounds
- Colors, LaF fallbacks, `iconTint` leaks, `GrayFilter` / SKSL disabled shaders
- Typography, RTL / `TextDirection`, popup bounds, borders, or visual states
  (`hover`, `pressed`, `focused`, `selected`, `disabled`)

**Trigger by observable visual impact—not file location or severity:**

- Even if the bug lives inside non-UI helper/pipeline code (e.g.,
  `SizeVariantSupport`, `IconRendererManager`, `SizeVariantPolicy.Fitting`),
  reproduce it visually whenever it alters rendered pixels.
- Run repros across **all severities** (including `Low/Nit`) when rendered
  pixels are affected.

---

## 2. Frontloaded Single-Runner Execution

- **Frontload before triage:** Run Spectre after Pioneer filtering and
  **before** `§2`/`§3` starts so triage never stalls between one find and the
  next (unless the user explicitly asks for extra proof on a specific find).
- **One batched runner only:** Launch **one** sequential/batched Spectre runner
  covering all visual suspects—never parallel Spectre instances on
  `out/worktrees/review-<pr>`, which collide on Gradle/Bazel build locks and
  desktop windows/focus.

---

## 3. Real Assets, Real Path & Matching Themes (Zero Synthetic Shortcuts)

- **Always run the real Swing / IJPL / Jewel path and real repo/IJPL icons &
  assets:**
  - Never rationalize hand-crafted synthetic SVGs (`<rect x="1" y="1">` insets
    or inner dashed strokes creating fake off-by-one visual gaps) or standalone
    mocks just to avoid booting Swing or an IDE test plugin.
  - If a diagnostic or bounding-box dashed outline is ever needed on a
    component, draw it **outside** the measured bounds so harness artifacts
    never masquerade as off-by-one or clipping bugs.
- **IDE-only bugs -> genuine in-IDE repro (never Standalone simulation):**
  - For bugs in `ide-laf-bridge`, LaF keys, `patchHiDPI`, `JBUI`, IDE
    popups/tool windows, or IDE settings/filters, **never** simulate in
    `int-ui-standalone`.
  - Build a small throwaway test plugin / action and use **Spectre's IntelliJ
    support** (`ComposeAutomator.inProcess` or `spectre attach <pid>`) so the
    real IDE LaF, scaling, and Swing interop run.
- **Theme matching:**
  - Default to **Light** theme for general repros.
  - **Match the triggering theme(s)** (`Dark`, `Darcula`, `Islands`, `High
    Contrast`, or live theme switches) whenever the defect occurs in or across
    those themes.

---

## 4. Capture Hygiene, Focus Discipline & Pixel-vs-Caption Verification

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
  1. Check for self-inflicted harness layout bugs (overlapping labels/icons,
     `SwingPanel` clipping or misalignment, unstyled generic containers) and fix
     the repro harness if present.
  2. **Verify rendered pixels match every caption and claim** in both the repro
     window's labels and the finding text (for example, never present a capture
     captioned *"Both icons stroked in white"* when one icon is visibly green).
     If the pixels contradict the claim or fail to prove it, fix the harness or
     drop the capture—never attach contradictory proof.

---

## 5. Display in Triage (`§3`) vs. Upload at Draft Publish (`§5`)

- **During `§3` Issue Triage:** Surface **local** cropped Spectre `.png` /
  `.webp` / `.svg` files inline—do not upload anything yet (the user may drop
  or reframe suspects).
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
