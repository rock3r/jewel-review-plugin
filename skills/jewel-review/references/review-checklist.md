# Jewel PR Review Checklist

Technical checklist for JetBrains Jewel and Jewel-adjacent IntelliJ Platform
PRs, plus severity filters and the 5-point Author-AI Slop audit.

---

## Severity Levels & High-SNR Drop Filters

- **Critical:** Binary compatibility break; serious runtime regression; broken
  public API contract in normal usage; data loss; packaging/`jpackage` crash;
  component unusable in common cases.
- **High:** Likely behavioral regression; flawed public API contract painful to
  evolve; unapproved source compatibility break in stable API; broken
  Bridge/Standalone parity; wrong styling source/fallback with visible impact;
  AWT/popup/native OS race; vacuous/broken test hiding real defects.
- **Medium:** Unclear or unidiomatic naming; over-engineered API surface; missing
  KDoc on new public API; incomplete fallback behavior; questionable
  layout/sizing; missing regression test for testable behavior.
- **Low/Nit:** Minor naming/style tweak; exploratory design question; small
  cleanup; non-blocking consistency note (group only identical pattern repeats;
  keep distinct nits separate so they never become grab-bag items).

**Drop a candidate comment if:**

- CI already enforces it with no extra code-review insight (account for GitHub CI
  blind spots in §8 below).
- It duplicates an existing human or bot thread without concrete new value
  (if adding value, join the thread).
- It questions an intentional trade-off already settled in PR discussion.
- It demands a brittle implementation-detail test or headless "testing theatre"
  where an API/code/KDoc comment belongs.
- It is a non-critical suspect that cannot be reasonably reproduced with
  realistic caller or user inputs (e.g., requiring artificial thread-race hooks
  between adjacent statements, injected sleeps, or nonsensical invalid
  arguments such as negative sizes)—unless it risks data loss, security
  exposure, or a plausible production failure.
- It is out of scope or inherited from a lower stacked commit and not worsened
  by the PR (keep as FYI).

---

## 1. Workflow Guards & Cross-Cutting Sweeps

- **No rubber-stamping small diffs or dep bumps:** Never wave through `+2/-1`
  clips, constraint clamps, state bodges, renames, or Compose/JBR bumps. Verify
  whether clipping/clamping masks a broken measure/state invariant, check that
  every scenario in the linked YouTrack ticket is fixed, and require a smoke
  pass (menus, hover, IME, `ComposePanel`, shutdown) on Compose/JBR bumps.
- **Hypothesis-driven verification before flagging unusual transforms or guards:**
  Whenever code applies seemingly surprising inverse scaling, compensating
  offsets, or defensive guards, reflect on *why* it exists before flagging it
  as a bug: form a hypothesis (e.g., preventing double-scaling when an outer
  density or container already applies a scale factor) and prove or disprove it
  against surrounding code, comments, commit history, related PRs, and concrete
  measurements.
- **Pre-existing bugs & parity/rewrite scope:**
  - Classify causality explicitly on every finding (**PR regression / bug in new
    PR code** vs. **PR edit masking a pre-existing bug/diagnostic** vs.
    **untouched pre-existing bug**):
    - Keep untouched pre-existing bugs clearly marked with a non-blocking
      follow-up carveout rather than treating them as PR regressions, and split
      objective crashes from subjective parity or consistency questions.
    - **Exception for target-mechanism wiring gaps:** If a pre-existing
      omission sits directly inside the mechanism or contract the PR is fixing,
      surface it as a triage item (with fix-here vs. follow-up options) instead
      of burying it as an out-of-scope FYI.
    - **PR edits silencing valid diagnostics:** Distinguish untouched
      pre-existing bugs (`Follow-up`) from PR modifications that mask a valid
      linter/compiler warning on a pre-existing bug (e.g., deleting a property
      or adding `@Suppress` instead of fixing a small root cause -> recommend
      fixing properly as `Confirm`).
  - For **system-rewrite, migration, or parity PRs only** (not greenfield
    features): verify baseline parity both ways before demanding support across
    additional backends or inputs in Round 1, and in Round 2+ flag any net-new
    beyond-parity subsystem upfront.
  - **Repeat-patch / whack-a-mole clusters (`>= 2` rounds or shared state
    boundary):** Whenever successive rounds keep patching edge cases on the same
    class or invariant, or fixes keep layering compensatory special-case flags,
    stop proposing another local guard—audit the full subsystem across call
    orders and sibling paths in `HEAD` to fix the underlying state model
    canonically, and adversarially counter-check any proposed redesign across a
    distinct model before recommending it.
  - Trace root cross-extension coupling (such as `gfm-tables`) before flagging
    downstream missing KDoc.
- **Mandatory Sibling, Shared-Primitive, Key-Rename & Legacy-Test Sweep:**
  Whenever a PR fixes a bug, changes a shared primitive (`Text`,
  `LocalContentColor`, `decorationBox`), renames a token/key (`"grey"`/`"gray"`),
  or migrates a backend (JNA to FFM, old to new Icons API), verify all sibling
  variants (`InlineBanner`/`DefaultBanner`, `ConsoleTextStyle`/`EditorTextStyle`,
  `IntelliJCodeHighlighter`/`SimpleCodeHighlighter`), string-literal keys, slot
  consumers, and legacy tests (`MacScrollbarPreferencesTest` calling JNA
  `Foundation.invoke` after FFM migration).
- **Release notes (`platform/jewel/docs/pr-guide.md`):** Target **Jewel library
  consumers exclusively** ("user" = developer consuming Jewel)—omit `## Release
  notes` entirely on Swing/platform-only PRs where no `platform/jewel`
  consumer behavior changes, and strip IDE Swing comparisons or internal
  rendering mechanics on cross-module PRs. Require exact `## Release notes` +
  `### Bug fixes` / `### New features` / `### ⚠️ Important Changes` / `###
  Deprecated API` heading syntax (catch single-`# Release notes` parser
  breaks). Document CMP transitive ABI notes when bumping Compose
  Multiplatform, prefer `"non-Island"` over `"classic"`, remove
  empty/placeholder sections, exclude internal refactors/test-only changes, and
  avoid duplicating `New features` items under `Important Changes` without a
  distinct breaking or migration note.

---

## 2. API Design, Jewel Styling & Ergonomics

- **Product & ecosystem fit:** Idiomatic Kotlin/Compose + IJPL patterns;
  identical public APIs across `ide-laf-bridge` and `int-ui-standalone`
  (outside top-level theme entry points); common code (`foundation`, `ui`) free
  of leaked Swing/IJPL or standalone specifics.
- **Compose & Jewel parameter order:** Required params first, `modifier:
  Modifier = Modifier` as first optional parameter, optional state/config next,
  theme-defaulted `style`/`textStyle` after, and primary `@Composable` trailing
  lambda last. Follow stateless/stateful overloads, `ComponentState` value
  classes, and `@Immutable`/`@Stable` (`@GenerateDataFunctions`).
- **No default arguments on `internal`/`private` `*Impl` functions:** Require
  every public overload to forward every argument explicitly so defaults cannot
  silently drift.
- **Style factory purity vs. theme/i18n defaults:** `*Style.light()`/`dark()`
  factories must **not** be `@Composable`. Conversely, theme- or i18n-dependent
  defaults must **not** live in static `companion object` `val`s—use
  `@Composable fun default()` reading `JewelTheme.isDark` /
  `LocalMessageResourceResolverProvider` + `@Nls`.
- **Style & component hierarchy:** Give each semantic variant its own `*Style` +
  `Variant.light()`/`dark()` factories (not one enum-switched bag), split
  `*Colors`/`*Metrics`, nest child styles without duplicating `JewelTheme`
  siblings, and keep an empty `companion object` on style/metrics classes for
  extensions.
- **Slots, icons, state & annotations:** Prefer `@Composable` slot APIs over raw
  string/alignment/boolean flags; prefer `IconKey` + `Size`/`Activated`
  `PainterHint`s over duplicate keys or whole-icon tint; use `TextFieldState`
  over `TextFieldValue`; avoid `is*` properties on Gradle task/extension
  interfaces; propagate `@ExperimentalJewelApi` to state/nested types; place
  `@Nls` on elements (`List<@Nls String>`, not `@Nls List<String>`).
- **Ambiguous `Boolean` modifier / hint parameters:** Flag `Boolean` parameters
  on modifiers, hints, or DSL factories whenever `false` is semantically
  ambiguous between **"no-op / don't override"** (like Jewel's `Dark(false) ->
  PainterHint.None`) and **"force the opposite mode"** (`dark(false)` forcing
  light artwork). Prefer unambiguous parameterless pairs (`forceDarkVariant()` /
  `forceLightVariant()`) or an explicit sealed/enum policy.
- **Visibility, naming & scope pushback:** Keep concrete defaults
  `private`/`internal`/`@InternalJewelApi`; gate settling public APIs with
  `@ExperimentalJewelApi`; push back on speculative abstractions, unwired
  `"do not apply"` APIs, nullable tri-state params, and config knobs without
  concrete callers. Helpers marked `@VisibleForTesting` accessed across
  `-tests` modules require `@ApiStatus.Internal` + `@InternalJewelApi` (Kotlin
  `internal` alone fails across separate test modules).
- **KDoc:** Every new/changed public class, function, and property (except
  `@Deprecated` or `@InternalJewelApi`) needs concise consumer-focused KDoc
  explaining roles, behavior, and variant choice (not issue-tracker prose). Skip
  KDoc on `internal`/`private` impls, match surrounding-file KDoc density, and
  bundle multiple missing-KDoc notes into one comment on the first symbol.

---

## 3. API Compatibility, Bytecode Traps & Metalava

- **Binary compatibility is non-negotiable** across released public APIs (both
  stable and `@ExperimentalJewelApi`). **Verify visibility and API dumps before
  proposing compatibility shims:** `@InternalJewelApi`, `@ApiStatus.Internal`,
  Kotlin `internal`, and unreleased pre-EAP internal interfaces absent from
  Metalava / `api-dump.txt` dumps do **not** have stability guarantees and do
  not need `HIDDEN` or JVM-default shims.
- **Ban `public data class` & extending Compose scopes:** Never ship `public
  data class` (use `@GenerateDataFunctions`; `copy()`/`componentN()` break
  binary compat on new fields). Never extend non-sealed Compose scopes like
  `LazyItemScope` in public API.
- **`@JvmInline value class` traps:** Never wrap uncomparable external/Java
  objects in `@JvmInline value class` (forbids custom `equals`/`hashCode`).
  Never replace a nullable `@JvmInline value class` parameter (`MimeType?` ->
  `String?`) without keeping a `@Deprecated(HIDDEN)` shim preserving
  `<init>(..., DefaultConstructorMarker)`.
- **When to use `DeprecationLevel.HIDDEN` vs. visible `WARNING`:**
  - Rate source-compatibility breaks (`Medium`) below binary-compatibility breaks
    (`High`), and accept `DeprecationLevel.HIDDEN` when visible overloads would
    conflict.
  - Use `DeprecationLevel.HIDDEN` when adding trailing optional parameters or
    preserving a binary-only signature while a new overload takes over cleanly
    (and update `ReplaceWith` on older hidden overloads to point to the newest
    API). `jewel-ui` shims cannot call `ide-laf-bridge` or `int-ui-standalone`
    defaults directly.
  - **Keep `@Deprecated(level = DeprecationLevel.WARNING)` (NOT `HIDDEN`)** when
    removing/renaming parameters or changing types on a signature that existing
    source callers still match—`HIDDEN` breaks source builds abruptly.
  - Never ship born-deprecated public APIs. Audit for silent positional
    parameter shifts (`200.dp`), all-default overload ambiguities
    (`Metrics.default()`), and valid `ReplaceWith(...)` syntax.
- **Bytecode ABI traps:**
  - Adding an **abstract** method/overload to an interface or open class causes
    `AbstractMethodError` in compiled subclasses even with a `HIDDEN`
    shim—supply a default implementation.
  - Editing a **primary constructor** drops the old `<init>` descriptor unless a
    `@Deprecated(HIDDEN)` secondary constructor preserves it.
  - Keep `@file:JvmName` when renaming/moving top-level facade files; check
    `@JvmStatic` on holders, `const val` inside `private`/`internal`
    `companion object`s (which compiles to `public static final` fields on the
    enclosing class—prefer file-level `private const val` to avoid leaking into
    `api-dump.txt`), inline value-class boxing/erasure collisions, and explicit
    `@Nullable` on Java boundaries.
- **Metalava & `api-dump.txt` (via Bazel):**
  - **Archived Metalava dumps** (any version `!= jewel.release.version` in
    `platform/jewel/gradle.properties`) are **immutable**—never modify or delete
    historical files.
  - Remember Metalava is blind to `@JvmName` bytecode getters; verify **both**
    Metalava dumps (via Bazel) and IJPL platform `api-dump.txt`
    (`//tools/apiDump` via Bazel); search both `intellij-community` and
    `JetBrains/android` (`adt-ui-compose`) before deleting deprecated APIs.

---

## 4. Compose Runtime, Effects, Reactive Flows & Custom Layout

- **Keys, effects & observation:**
  - Never pass IJ `Project`, `SnapshotStateMap`, mutable collections, or
    `CharSequence` as `remember()` keys; key theme-scoped caches on
    `JewelTheme.instanceUuid`.
  - Audit `remember`, `pointerInput`, `LaunchedEffect`, `DisposableEffect`, and
    `movableContentOf` for missing keys or stale captured lambdas
    (`rememberUpdatedState`). Never snapshot mutable global IDE schemes (e.g.,
    `EditorColorsManager.globalScheme`) without observing changes.
  - `Modifier.Node.onAttach()` `currentValueOf()` is non-observing—pair with
    `CompositionLocalConsumerModifierNode` (`observeReads`) or `@Stable`
    `mutableStateOf` + `DisposableEffect` keys.
- **Coroutines, `MutatorMutex` & reactive races:**
  - Every `Flow` passed to `combine(...)` must emit an initial value
    (`StateFlow` or `.onStart { ... }`) so bridge/service streams never stall on
    defaults at startup.
  - Never defer user click/selection commits into a `LaunchedEffect` where popup
    dismissal (e.g., 0ms macOS Tap-to-Click) cancels the effect—emit on commit
    and reset selection caches when item lists mutate.
  - Catching `CancellationException` around `MutatorMutex`-backed calls
    (`scrollTo()` inside `snapshotFlow` during `UserInput`) requires
    `currentCoroutineContext().ensureActive()` before swallowing.
  - Never hardcode `Dispatchers.*` inside components, mutate `MutableState`
    during composition/render loops, or read `LazyListState.layoutInfo` during
    composition.
- **State purity, `ThreadLocal` & `O(R×K)` churn:**
  - Flag repeated/per-block `derivedStateOf` locals inside scrollbars or large
    Markdown trees (`ScopeMap.removeScope` `O(R×K)` EDT freezes) and
    empty/constant `derivedStateOf`/`SnapshotState` allocations.
  - `@Immutable` classes accepting `List`/`Map` must defensively copy
    (`.toList()`/`.toMap()`) in constructors (do not raise false alarms on
    nullable Compose holders like `InlineTextContent?`). Watch conditional
    `content()` branches discarding subtree state, and flag ad-hoc
    ambient/shared mutable workarounds (`ThreadLocal` flags, mutable singletons,
    static caches) in IJPL/UI code on sight as code smells (non-reentrant state,
    `ClassLoader` retention, cross-thread/EDT races—pass explicit context or
    immutable state cleanly instead).
  - Verify `VerticalScrollbar` (hides thumb when content fits) and `Hoverable`
    (does not require focus) directly in Compose source before claiming behavior.
  - Check Markdown extensions for dropped no-op `TextContentRenderer`s and
    verify external renderer specs (e.g., GitLab `{...}` attributes) before
    flagging syntax edge cases.
- **ClassLoader & static cache leaks:** Reject global/static
  `Painter`/`ImageLoader` caches retaining `Density` (`Scope.classLoaders`) or
  dynamic plugin `ClassLoader`s across plugin unloads, or sharing mutable
  `SvgPainter` `DrawCache` instances; use `LazyThreadSafetyMode.PUBLICATION` for
  stateless lazy factories.
- **Custom `Layout`, intrinsics & 2D scroll:**
  - Use `placeRelative()` for RTL, coerce both W/H to `constraints.min..max`,
    forward `FirstBaseline`/`LastBaseline`, avoid `IntrinsicSize.Max` over
    `SubcomposeLayout`, keep `ScrollableContainer` intrinsics independent of
    `canScroll`, coerce scrollbar constraints `>= 0`.
  - 2D scrollbars: `Scrollable2DState` consumes raw deltas (invert
    `SemanticsActions.ScrollBy`—catch demos whose video succeeds while semantics
    are inverted); `ScrollIndicatorState.scrollOffset` is already visual (do
    not double-reverse `reverseLayout`/RTL); guard `isFinite()` before
    `.roundToInt()` when `thumbSize == trackSize`.

---

## 5. Swing/IJPL Parity, LaF, AWT/Popup Matrix, Native OS & Security

- **Swing > Figma & legacy pipeline 1:1 symmetry:**
  - Verify Swing UIs (`BegMenuItemUI` / `DarculaMenuItemUIBase`) in IJPL source
    before claiming rendering behavior, and respect intentional domain
    dark-in-light components (e.g., `GotItColors.light()`). Judge Swing-parity
    fixes against Swing, not stock Compose; Swing wins over Figma in
    `ide-laf-bridge` unless a deliberate override is documented.
  - New pipelines (`IconDescriptor` alongside `Icon`) must preserve
    `PropertyChangeEvent` firing, `@Deprecated` icon support, `normalizePath` +
    `patchIconPath` (`icon-robots.txt`), `null` vs. `Unknown` fallback, and
    `rethrowControlFlowException(e)` in `catch (Throwable)`. Reuse
    `createCopy(rootStyling)` rather than duplicating copy paths.
  - Zero flag-off cost (no allocating lambdas or eager lazy suppliers when
    feature flags are off), memoized fallback suppliers, and
    `equals`/`hashCode`/`toString` + `@Immutable` on wrappers/hints.
- **Bridge scaling, `ScaleContext`, `patchHiDPI()` & live zoom caches:**
  - Order of preference in `ide-laf-bridge`: (1) `JBUI` / Swing APIs / IJPL
    constants, (2) LaF keys with Swing's exact fallback (never
    `Color.Unspecified`), (3) accurate `UIUtil.getGrayFilter()` / SKSL
    `disabledAppearance()` over lossy `BlendMode.Saturation`, (4) avoid raw hex
    unless Swing hardcodes privately.
  - **Swing↔Compose scaling & `patchHiDPI()` double-scaling:** Because
    `SwingBridgeTheme` folds IDE zoom into Compose `LocalDensity`, audit both
    directions (reflecting on intentional compensating divisions via the §1
    hypothesis check rather than flagging them blindly):
    - `LafManagerImpl.patchHiDPI()` already scales `List.rowHeight`,
      `Table.rowHeight`, `Tree.rowHeight`, `Tree.leftChildIndent`,
      `Tree.rightChildIndent`, `SettingsTree.rowHeight`, and
      `Slider.*Size`—use `retrieveUnscaledIntAsDp*()`. Likewise, any
      Swing-measured image or component dimension that already bakes in
      `USR_SCALE` will double-scale if wrapped into `.dp` without unscaling.
    - Conversely, watch `ScaleContext` conversions (`toSystemScale()`, or
      restoring only `OBJ_SCALE`) dropping `USR_SCALE`, and non-cached icons
      collapsing to `DEV_SCALE = 1.0` when `!isJreHiDPI`.
    - Audit icon/metric caches keyed only on theme digest/name for staleness
      when IDE zoom changes dynamically (`100% -> 150%`) without color/theme
      changes.
  - Defensive LaF (`safeValue()`): clamp malformed 3p values to `0.dp`/`1.sp`,
    never clamping intentional `0.dp` up to fallback. Prefer
    `JBUI.CurrentTheme.*`, pass explicit defaults to
    `retrieveInsetsAsPaddingValues(key)`, check `JBUI.insets(top, left, bottom,
    right)` arg order, `UIDefaults.getInt() == 0` when absent, and guard
    `0f`-alpha LaF colors.
  - Keep hardcoded fallback metrics identical across Bridge & Standalone; watch
    `Color.Unspecified` in Bridge hiding unintended `iconTint` in Standalone;
    use `JBUIScale.pixScale(LocalComponent)` and preserve `USR_SCALE = 1` on
    native macOS menu bar icons; never judge sizing from Kotlin UI DSL panels.
- **Typography & layout:** Use `JBFont.*` tokens; respect all `TextStyle` fields
  (do not override `fontSize`); use `TextDirection.Content` (not `Unspecified`
  or `Ltr`) for bidirectional text; guard `TextUnit.Unspecified` arithmetic;
  prefer `defaultMinSize` / `heightIn(min = ...)` over rigid
  `fillMaxSize`/`fillMaxWidth`/`.size()`.
- **AWT dispatch & Cross-Renderer Popup Matrix:**
  - `Toolkit.notifyAWTEventListeners` runs synchronously before
    `Component.dispatchEventImpl`—never defer outer popup handling via
    `SwingUtilities.invokeLater`; check `event.component !== target`. Never
    conflate `onDismissRequest != null` with dismissal actually occurring.
  - Preserve `LocalComponent`, `LocalFocusManager`, and `LocalInputModeManager`
    in nested popups; reset `dialog.shape = null` on reused `JDialog`s; call
    `setType()` before invisible `addNotify()`.
  - Check native popup changes across all three renderers (`SwingPanel`,
    `JDialogRenderer`, `JBPopupRenderer`): click-open -> click-trigger-close ->
    click-reopen (`skipNextClick` vs. native window dismissal), hover-open +
    click on submenu triggers, pre-show initial window bounds (preventing
    Wayland `1×1`), 1px native dark borders (macOS/Windows/Linux), submenu
    anchor offsets/HiDPI truncation, and Spectre `window.isShowing` +
    deterministic teardown.
- **Native OS (`AltGr`, FFM/`libobjc`, JNA) & URL/UNC security:**
  - **Windows `AltGr` (`Ctrl+Alt`):** Gate strictly on `hostOs.isWindows` and
    return `null` instead of stripping modifiers to a bare key.
  - **macOS FFM / `libobjc`:** Guard `hostOs.isMacOS`; ObjC class names are
    process-global (UUID suffix + `AutoCloseable` + `objc_disposeClassPair` +
    balanced retains); reuse `Arena` safely; cache
    `objcGetClass`/`selRegisterName`/`NSString`; pass
    `--enable-native-access=ALL-UNNAMED` (`spectreTest`, `SPECTRE_JVM_FLAGS`,
    samples, `standalone-e2e.bzl`).
  - **JNA:** Wrap with `catch (Throwable)` and keep strong GC anchors. Verify
    OS-sensitive changes on macOS, Windows, and Linux.
  - **Local URL/UNC & `BufferedImage`:** Reject `jar:https://`, raw UNC
    `\\server`, `file://server`, `file:////`, and `file:/%5C%5C` **before**
    calling `Files.notExists` (avoid SMB probes on UNC paths); handle JAR `!/`
    entries, strip `?query`/`#fragment` before extension or `_dark`/`_stroke`
    suffixing, handle spaces in `file:` `URI`s, use
    `invariantSeparatorsPathString`, and guard `BufferedImage` against
    `width <= 0 || height <= 0`.

---

## 6. Accessibility (`a11y`) & Focus Traversal

- Keep `Icon`/`Image` `contentDescription: String?` nullable (`null` for
  decorative/parent-announced icons) and never skip rendering when `null`.
- Check Swing screen-reader behavior before inventing Compose semantics; use
  `AccessibleState.*` / resource bundles over hardcoded English; avoid
  duplicating text across accessible name and description.
- Use `"\u200B"` (never `""` or `U+FFFD`) for decorative
  `InlineTextContent.alternateText`; ensure unplaced `Layout` children do not
  leak into a11y/`SelectionContainer`.
- `focusRequester()` / `onFocusChanged()` bind to the **first** focus modifier
  *after* them in the chain; add `focusGroup()` on scrollable containers; avoid
  individually focusable items inside `SelectableLazyColumn`.

---

## 7. Tests, Anti-"Testing Theatre" & Fixture Masking

- **Catch vacuous tests:** Confirm regression tests actually fail when the
  fix/probe is reverted (watch root-only `<svg>` equality, `ScrollState`
  assertions inside `setContent {}` where `maxValue == Int.MAX_VALUE`
  pre-layout, `FakeCommandRunner` ignoring `exitOnError`, stdlib-only tests,
  coin-flip randomness, Unix-only `sleep`).
- **Reject headless "testing theatre" & impossible UI assertions:** Do not
  demand headless flag-flip tests for headful-only behavior (`JDialogRenderer` is
  inert in headless `jps_test`; `performTouchInput` skips AWT `MouseListener`s;
  internal CI lacks JBR), and never ask Compose UI tests to assert `fontSize`
  (unavailable in semantics). Prefer `JewelMarkdownTags` over production
  `testTag` attributes.
- **Reject test-driven production lifetime widening:** Flag production changes
  that widen resource or listener lifetimes, introduce polling loops, or retain
  application-scoped subscriptions solely to accommodate a simplified or
  headless test instead of fixing the test fixture.
- **Audit for fixture-masking traps:**
  - Test custom `Layout`s under **unbounded constraints** (`Constraints()`,
    `ComposePanel.preferredSize`) rather than only fixed widths
    (`Modifier.width(720.dp)`), and use **asymmetric non-square metrics** (`w
    != h`) so swapped width/height bugs cannot hide.
  - Test string-keyed numeric collections (`TreeMap`) with `>= 10` keys (`"10"`
    vs. `"2"`).
  - Audit `java.util.regex.Pattern` grammars for **all** recursive greedy
    quantifiers (`*`, `+`, and `(?>...)+`) on `>3,000`-char inputs (use
    possessive `++`, `*+`, `?+`), keeping `O(N^2)` test token sizes bounded
    (`1500–2000` chars rather than `5_000+` timeouts). Check parser visual-column
    vs. char-index alignment (`state.column` vs. `String.substring`) and
    `return@forEach` in code generators.
- **Call out unexpected/sloppy test patterns & shared-JVM isolation:** Flag
  unexpected or sloppy test idioms directly rather than normalizing them—such as
  inline `for` loops over flags/modes inside a single `@Test` body (especially
  mutating global test flags, where the first failure aborts later cases and
  hides which mode failed; prefer `@ParameterizedTest` or separate named `@Test`
  functions). Gradle and plain JUnit4 reuse test worker JVMs—snapshot and
  restore `UIDefaults`, `IslandsState`, and `JewelFlags` in
  `tearDown()`/`@AfterEach`; never call `IconLoader.deactivate()`, leak
  `ComposeWindow`s, or delete `java.io.tmpdir`. Put themed UI tests in
  `:ui-tests`, use `LightPlatform4TestCase` for IJ fixtures, and follow
  `should <expected behavior>` naming.

---

## 8. IJPL Monorepo, Packaging, Bazel & CI Blind Spots

- **No optional IJ plugin dependencies in `ide-laf-bridge`** (e.g.,
  Markdown)—disabling that plugin disables every plugin using Jewel.
- **Sync Gradle, JPS, Bazel & Licenses:** Map Gradle `api(...)` <-> JPS
  `exported=""` and `implementation(...)` <-> non-exported across `.iml`,
  `BUILD.bazel` (`jpsModelToBazelCommunityOnly.cmd`),
  `CommunityLibraryLicenses.kt`, and `jewel_deps.MODULE.bazel`
  (`https://cache-redirector.jetbrains.com/...`). Ensure Gradle codegen, SPIs,
  and resources have Bazel parity (verify author `.iml`/Bazel compiler-plugin
  rebuttals against `.bzl`). Always use IJPL `jvm_library` (never raw
  `kt_jvm_library`). Register generated dirs (`generated/icons`,
  `generated/theme`) as separate `.iml` `<sourceFolder>` roots; keep `load()`
  sorted; tag aggregate/manual Bazel test targets.
- **Published standalone POMs & `jpackage` JAR shadowing:** Whenever
  dependencies change in `int-ui-standalone`, `markdown`, `icons`, or
  `ide-laf-bridge`, audit
  `build/src/org/jetbrains/intellij/build/JewelMavenArtifacts.kt`, `plugin.xml`,
  and transitive closures—rejecting IntelliJ-forked libraries (`*-intellij-*`
  coroutines, `skiko-awt-runtime-all`, `JnaLoader`) in standalone artifacts
  because `jpackage` loads `.cfg` JARs alphabetically.
- **Windows Bazel & paths:** Windows uses `MANIFEST`-only runfiles (no `_main/`
  symlink tree) and `File.pathSeparator` (`;`, not `:`). Avoid `_main/`, prefer
  `invariantSeparatorsPathString`, guard `@TempDir` cross-drive `relativize()`,
  and require `:windows` on Windows `.bazelrc` flags.
- **GitHub CI blind spots & script integrity:** GitHub `Jewel Checks` skips
  `MavenArtifactsBuilderTest` (`intellij.platform.buildScripts.tests`), Ultimate
  monorepo sync (author skills in `.agents/skills/`, not `.claude/skills/`), and
  SafePush checks (I18N; verify active rules in `qodana.yaml` /
  `.idea/inspectionProfiles/` before claiming a SafePush inspection blocker—e.g.,
  the real concern with `catch (Throwable)` / `runCatching` is swallowing
  `Error` / `ControlFlowException` / `CancellationException` without calling
  `rethrowControlFlowException(e)`). For IJPL platform modules with
  `api-dump.txt`, verify against `//tools/apiDump` via Bazel (distinct from
  Jewel Metalava dumps). Flag `| tee` without `set -o pipefail` / `PIPESTATUS`,
  confirm guarded checks fail on real violations, verify snapshot Gradle tasks
  degrade cleanly without signing secrets, and never write `'ready to merge'`
  while blockers remain.
- **Artifact hygiene & Java visibility:** Reject `.idea/*`, `$IS_LOCAL_BUILD$`,
  and `testFixtures` in production; pair `@InternalJewelApi`/`@ExperimentalJewelApi`
  with `@ApiStatus.Internal`/`@ApiStatus.Experimental` (Kotlin `internal` alone
  is still Java-visible).

---

## 9. Quick Kotlin Style, Linter Blind Spots & Author-AI Slop

- **Author-Side AI Slop 5-Point Audit (check on AI-authored PRs):**
  1. Omitted `level = DeprecationLevel.HIDDEN` on binary-compatibility shims
     (when `HIDDEN` applies per §3).
  2. Fabricated JVM/stdlib/regex claims in KDoc or comments.
  3. Unnecessary KDoc added to `@Deprecated` or `@InternalJewelApi` symbols.
  4. Accidental edits to `RELEASE NOTES.md`, `README.md`, or archived
     `metalava/*` files.
  5. Unchecked verbose filler comments or tautological stdlib/mock tests.
- **Kotlin & Linter Blind-Spot Nits (split distinct nits; group only identical pattern repeats):**
  - Prefer `if (x != null)` over `?.let { ... }`; `if/else` over boolean `when`;
    expression-body `=` syntax; no star imports or inline FQNs; named boolean
    arguments; `private data class` over `Pair`/`Triple`.
  - Use `Color.Unspecified` (not `Color.Transparent`) for no-tint; early-return
    `false` on `event.type != KeyEventType.KeyDown`; hoist
    `JewelLogger.getInstance(this.javaClass)`; pass `Locale.ENGLISH` when
    formatting numbers in English strings; link `TODO(JEWEL-xxxx)`.
  - Watch unused `import ...get` / `getValue` (Detekt/`ktfmt` whitelist `import
    ...get`), note `@AutoCorrectable` in Jewel Detekt rules uses the **Jewel**
    version (not Detekt's), remember `./gradlew check` already invokes `detekt`
    (`./gradlew check -x detekt` skips it), reject unrelated formatting diffs,
    and never resolve threads without pushing fixes.
  - **Tool hygiene:** Use file-writing tools instead of shell heredocs, and
    scope searches to the active repository rather than `~`.
