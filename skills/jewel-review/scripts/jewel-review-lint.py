#!/usr/bin/env python3
"""Deterministic style, structure, and Spectre-hygiene linter for jewel-review outputs.

Usage:
  python3 jewel-review-lint.py --mode triage --issue 2 --file draft.md
  python3 jewel-review-lint.py --mode comment --ai-find --file comment.md
  python3 jewel-review-lint.py --mode spectre --file harness_or_caption.txt
  python3 jewel-review-lint.py --self-test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unittest
from pathlib import Path
from typing import List, Optional

BANNED_TRIAGE_SEVERITIES = {
    "critical",
    "high",
    "medium",
    "low",
    "low/nit",
    "low/medium",
    "nit",
    "minor",
    "major",
    "blocker",
}
COMPACT_PROMPT_LINE = "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"

HEADER_RE = re.compile(
    r"^\s*(?P<hashes>#{1,6}\s+)?(?:\*\*|__)?(?P<num>\d+)/(?P<total>\d+)(?:\*\*|__)?\s+[—-]\s+(?P<tags>(?:\[[^\]]+\]\s*)*)(?P<rest>.*)$",
    re.MULTILINE,
)
BRACKET_TAG_RE = re.compile(r"\[([^\]]+)\]")
FENCED_BLOCK_RE = re.compile(
    r"(?m)^[ \t]*(?P<fence>`{3,})(?P<lang>[a-zA-Z0-9_-]*)[ \t]*\r?\n(?:.*?\r?\n)?[ \t]*(?P=fence)[ \t]*$",
    re.DOTALL | re.MULTILINE,
)
AI_TAG_RE = re.compile(r"\[(?:unverified\s+ai|ai(?:\+human)?)\s+find\]", re.IGNORECASE)
CANONICAL_AI_PREFIXES = ("[AI find]", "[Unverified AI find]", "[AI+human find]")
def _label_re(core: str, *, line_only: bool = False) -> re.Pattern[str]:
    wrap = r"(?:[*_`]{1,2})"
    tail = r"\s*$" if line_only else ""
    return re.compile(
        rf"^\s*(?:[-*+]\s+)?{wrap}*{core}{wrap}*\s*:{wrap}*{tail}",
        re.IGNORECASE | re.MULTILINE,
    )


SUGGESTED_SECTION_START_RE = _label_re(r"Suggested\s+(?:fix|options)")
ANCHOR_LINE_RE = _label_re(r"Anchor")
SLICE_LABEL_RE = _label_re(r"(?:Current(?:\s*\(PR\))?|Suggested\s+after)", line_only=True)
ISSUE1_LEGEND_START_RE = re.compile(r"^\s*[-*+]\s+\*\*C\*\*\s+[—–-]")
PROMPT_STOP_RE = re.compile(r"^\s*(?:[-*+]\s+)?(?:\*\*C\*\*onfirm\b|Confirm,\s+Confirm\b|\*\*C\*\*\s+[—–-])")
LIST_ITEM_SPLIT_RE = re.compile(r"(?m)^(?=[ \t]*(?:[-*+]|\d+\.)\s+)")
INLINE_BACKTICK_RE = re.compile(r"`[^`\n]+`")
PROSE_FILE_LINK_RE = re.compile(
    r"\[[^\]]+\.(?:kt|kts|java|bzl|xml|py|mjs|md)(?:[^\]]*)\]\([^)]+\)|\b[A-Za-z0-9_]+\.(?:kt|kts|java)(?::\d+|#L\d+)\b"
)
NON_IMAGE_MEDIA_LINK_RE = re.compile(
    r"(?<!!)\[[^\]]+\]\([^)]+\.(?:png|webp|svg|gif)(?:\?[^)]*)?\)",
    re.IGNORECASE,
)
PLACEHOLDER_MEDIA_URL_RE = re.compile(
    r"https?://[^\s)]*<[^>\s]+>[^\s)]*\.(?:png|webp|svg|gif)",
    re.IGNORECASE,
)
DOC_HEDGE_RE = re.compile(
    r"\bor\s+(?:just\s+)?document\s+(?:the|this)\s+(?:bug|limitation|broken|behavior|quirk)\b",
    re.IGNORECASE,
)
GRAB_BAG_BUNDLE_RE = re.compile(
    r"\b(?:"
    r"(?:minor|small|misc(?:ellaneous)?|assorted|general)\s+(?:polish|clean-?ups|nits)"
    r"|(?:a\s+(?:few|couple(?:\s+of)?)|several|various|multiple|assorted)\s+"
    r"(?:[a-z-]+[\s/]+){0,2}(?:(?:polish|clean-?up)\s+items|clean-?ups|nits)"
    r"|(?:polish|clean-?up)\s+items"
    r")\b",
    re.IGNORECASE,
)
TALLY_ID_LEAK_RE = re.compile(
    r"\b(?:Issue|Suspect)\s+#\d+[a-z]?\b|\bcomment\s+#\d+\b", re.IGNORECASE
)
SPECTRE_TRIAGE_NUM_RE = re.compile(
    r"""(?:^|[\s"'`])(?:Issue|Suspect)\s*#\d+[a-z]?\b|^\s*\d+/\d+\s*[—:-]""",
    re.IGNORECASE | re.MULTILINE,
)
DRAWRECT_RE = re.compile(r"\bdrawRect\s*\(")
SYNTHETIC_INSET_SVG_RE = re.compile(r"""<rect\b[^>]*\bx\s*=\s*["']1["'][^>]*\by\s*=\s*["']1["']""", re.IGNORECASE)
RAW_SVG_HTML_RE = re.compile(r"<svg\b", re.IGNORECASE)
CODE_MECHANICS_RE = re.compile(
    r"\b[A-Za-z_]\w*\s*\([^()\n]*\)|\b(?:val|var|fun)\s+\w+|==\s*\w+|=\s*null\b"
)
BACKTICK_PLAIN_NUM_RE = re.compile(r"`\d+(?:\.\d+|dp|px|sp|%)?(?:\s*[×x]\s*\d+(?:\.\d+|dp|px|sp|%)?)?`")
READY_TO_MERGE_RE = re.compile(r"\bready to merge\b", re.IGNORECASE)
COMMENT_BEFORE_LINE_RE = re.compile(r"^\s*//\s*Before(?:\s*\([^)\n]*\))?(?:\s*:.*|\s*)$", re.IGNORECASE | re.MULTILINE)
TRIAGE_BEFORE_LINE_RE = re.compile(
    r"^\s*//\s*(?:Before|Current)(?:\s*\([^)\n]*\))?(?:\s*:.*|\s*)$",
    re.IGNORECASE | re.MULTILINE,
)
TRIAGE_AFTER_LINE_RE = re.compile(
    r"^\s*//\s*(?:Suggested\s+|Proposed\s+)?After(?:\s*\([^)\n]*\))?(?:\s*:.*|\s*)$",
    re.IGNORECASE | re.MULTILINE,
)


def _extract_fenced_blocks(text: str) -> tuple[str, List[tuple[str, str, int]]]:
    blocks: List[tuple[str, str, int]] = []

    def _repl(match: re.Match[str]) -> str:
        blocks.append((match.group("lang").strip().lower(), match.group(0), match.end()))
        return ""

    stripped = FENCED_BLOCK_RE.sub(_repl, text)
    return stripped, blocks


def _check_backtick_budget(
    prose_text: str,
    max_per_unit: int,
    errors: List[str],
    *,
    triage_mode: bool = False,
) -> None:
    unit_idx = 0
    for block in re.split(r"\n\s*\n", prose_text):
        if not block.strip() or block.lstrip().startswith(">"):
            continue
        if re.search(r"(?m)^[ \t]*(?:[-*+]|\d+\.)\s+", block):
            chunks = [c for c in LIST_ITEM_SPLIT_RE.split(block) if c.strip()]
        else:
            chunks = [block]
        for chunk in chunks:
            unit_idx += 1
            bt = INLINE_BACKTICK_RE.findall(chunk)
            if len(bt) > max_per_unit:
                if triage_mode:
                    errors.append(
                        f"Too many inline backticks in prose paragraph {unit_idx} ({len(bt)} > {max_per_unit}); "
                        f"rewrite simply instead of stripping backticks from real identifiers: {bt[:6]}..."
                    )
                else:
                    errors.append(
                        f"Paragraph {unit_idx} exceeds inline backtick budget ({len(bt)} > {max_per_unit}); "
                        "rewrite simply instead of stripping backticks from real identifiers."
                    )


def lint_triage(
    text: str,
    *,
    issue_num: Optional[int] = None,
    max_inline_backticks: int = 4,
    require_code_slice: Optional[bool] = None,
) -> List[str]:
    errors: List[str] = []
    header_m = HEADER_RE.search(text)
    if header_m:
        num = int(header_m.group("num"))
        if issue_num is None:
            issue_num = num
        if (header_m.group("hashes") or "").strip() not in {"##", "###", "####"}:
            errors.append("Format the triage issue number and title as a '### ' Markdown heading (e.g., '### 1/5 — ...').")
        tags = BRACKET_TAG_RE.findall(header_m.group("tags") or "")
        for tag in tags:
            norm = tag.strip().lower()
            if norm in BANNED_TRIAGE_SEVERITIES:
                errors.append(
                    f"Omit AI-assigned severity tag '[{tag.strip()}]' from §3 triage headings; severity is decided by the human via C/F/N."
                )
        if AI_TAG_RE.search(text):
            errors.append("Do not show '[AI find]' / '[Unverified AI find]' / '[AI+human find]' during §3 triage (keep for §5 GitHub comments).")
    elif AI_TAG_RE.search(text):
        errors.append("Do not show '[AI find]' / '[Unverified AI find]' / '[AI+human find]' during §3 triage (keep for §5 GitHub comments).")

    if not SUGGESTED_SECTION_START_RE.search(text):
        errors.append("Missing mandatory 'Suggested fix:' (or 'Suggested options:').")
    elif DOC_HEDGE_RE.search(text):
        errors.append("Do not propose 'or document the bug/limitation' as an escape-hatch Suggested fix.")

    if NON_IMAGE_MEDIA_LINK_RE.search(text):
        errors.append("Embed Spectre captures inline with ![alt](path), not as a [file](path) link.")
    if PLACEHOLDER_MEDIA_URL_RE.search(text):
        errors.append("Do not embed placeholder remote upload URLs in §3 triage; use local file paths until §5.")

    if TALLY_ID_LEAK_RE.search(text):
        errors.append("Do not expose internal tally/suspect IDs (e.g., 'Issue #N', 'comment #N').")

    stripped, blocks = _extract_fenced_blocks(text)
    fence_langs = [lang for lang, _, _ in blocks]
    for _, raw_block, _ in blocks:
        if TRIAGE_BEFORE_LINE_RE.search(raw_block) and TRIAGE_AFTER_LINE_RE.search(raw_block):
            errors.append(
                "Place Current/Before and Suggested after code slices in separate explicitly labeled fenced blocks."
            )
    header_lines: List[str] = []
    prose_lines: List[str] = []
    suggested_lines: List[str] = []
    in_suggested = False
    in_legend = False
    for ln in stripped.splitlines():
        s = ln.strip()
        if s == COMPACT_PROMPT_LINE or ISSUE1_LEGEND_START_RE.match(ln):
            in_suggested = False
            in_legend = bool(ISSUE1_LEGEND_START_RE.match(ln))
            continue
        if in_legend:
            if HEADER_RE.match(ln):
                in_legend = False
            else:
                continue
        if PROMPT_STOP_RE.match(ln):
            in_suggested = False
            continue
        if SUGGESTED_SECTION_START_RE.match(ln):
            in_suggested = True
            suggested_lines.append(ln)
            continue
        if HEADER_RE.match(ln):
            header_lines.append(ln)
            continue
        if ANCHOR_LINE_RE.match(ln) or SLICE_LABEL_RE.match(ln):
            continue
        if in_suggested:
            suggested_lines.append(ln)
            continue
        prose_lines.append(ln)
    prose_body = "\n".join(prose_lines)
    budget_body = "\n".join(prose_lines + ([""] + suggested_lines if suggested_lines else []))
    bundle_check_body = "\n".join(
        header_lines + [ln for ln in prose_lines + suggested_lines if not ln.lstrip().startswith(">")]
    )
    if GRAB_BAG_BUNDLE_RE.search(bundle_check_body):
        errors.append(
            "Do not bundle distinct fixes as a catch-all 'minor polish' / 'a few cleanup items' grab-bag; "
            "split each distinct defect or nit (group only identical pattern repeats or unified Systemic Clusters)."
        )

    _check_backtick_budget(budget_body, max_inline_backticks, errors, triage_mode=True)

    plain_num_bt = BACKTICK_PLAIN_NUM_RE.findall(budget_body)
    if plain_num_bt:
        errors.append(f"Do not wrap plain numbers/dimensions in backticks: {plain_num_bt}.")

    if PROSE_FILE_LINK_RE.search(prose_body):
        errors.append("Keep file/line citations strictly on the 'Anchor:' line, not mid-prose.")

    has_code_or_diagram = any(lang in {"kotlin", "java", "diff", "mermaid"} for lang in fence_langs)
    needs_code = (
        require_code_slice
        if require_code_slice is not None
        else bool(CODE_MECHANICS_RE.search(prose_body))
    )
    if needs_code and not has_code_or_diagram:
        errors.append(
            "Prose discusses code calls/expressions without a fenced kotlin/diff/mermaid current-code block."
        )

    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    last_line = lines[-1] if lines else ""
    if issue_num == 1:
        for key in ("**C**", "**F**", "**N**", "**D**", "**Q**"):
            if key not in text:
                errors.append(f"Issue #1 legend missing bold shortcut marker {key}.")
    elif issue_num is not None and issue_num >= 2:
        if last_line != COMPACT_PROMPT_LINE:
            errors.append(
                f"Issue #{issue_num} must end on its own standalone line with exact '{COMPACT_PROMPT_LINE}' (got: {last_line!r})."
            )

    return errors


def lint_comment(
    text: str,
    *,
    expect_ai_find: bool = False,
    approved: bool = False,
    max_backticks_per_paragraph: int = 4,
) -> List[str]:
    errors: List[str] = []
    trimmed = text.strip()
    has_canonical_prefix = any(trimmed.startswith(p) for p in CANONICAL_AI_PREFIXES)
    if not has_canonical_prefix:
        if AI_TAG_RE.search(trimmed):
            errors.append(
                "Place canonical '[AI find]' / '[Unverified AI find]' / '[AI+human find]' at the very start of the GitHub comment, never appended or miscased."
            )
        elif expect_ai_find:
            errors.append("Missing leading '[AI find]' / '[Unverified AI find]' / '[AI+human find]' prefix on comment.")

    if RAW_SVG_HTML_RE.search(text):
        errors.append("Raw inline <svg> HTML is stripped by GFM; use ```mermaid or upload PNG/SVG.")

    if TALLY_ID_LEAK_RE.search(text):
        errors.append("Do not leak internal triage/tally numbers ('Issue #N', 'comment #N') in GitHub comments.")

    if not approved and READY_TO_MERGE_RE.search(text):
        errors.append("Do not write 'ready to merge' while blockers remain or PR is not approved.")

    stripped, blocks = _extract_fenced_blocks(text)
    if any(COMMENT_BEFORE_LINE_RE.search(raw_block) for _, raw_block, _ in blocks):
        errors.append("Omit '// Before' slices in §5 GitHub comments (GitHub already shows the diff hunk above).")
    for lang, _, end_pos in blocks:
        if lang == "suggestion" and text[end_pos:].strip():
            errors.append("Place ```suggestion blocks at the very end of the GitHub comment (after prose and questions).")
            break

    _check_backtick_budget(stripped, max_backticks_per_paragraph, errors, triage_mode=False)
    return errors


def lint_spectre(text: str) -> List[str]:
    errors: List[str] = []
    if SPECTRE_TRIAGE_NUM_RE.search(text):
        errors.append("Spectre capture titles/captions must not contain internal triage numbers ('Issue #N:', 'N/M').")
    if DRAWRECT_RE.search(text):
        errors.append("Ban drawRect(...) bounds overlays; use a filled contrasting iconWidth x iconHeight background tile.")
    if SYNTHETIC_INSET_SVG_RE.search(text):
        errors.append("Ban synthetic <rect x=\"1\" y=\"1\"> inset SVGs; use real repo assets or full-bleed self-identifying variant glyphs.")
    return errors


class LintTests(unittest.TestCase):
    def test_rejects_word_salad_and_bad_prompt(self) -> None:
        bad_triage = (
            "11/15 — [Low/Medium] [AI find] OBJ_SCALE == 1.0 early return\n"
            "Anchor: DataLoaderImageResourceHolder.kt Repro: [bug.png](file:///tmp/bug.png)\n\n"
            "Now that [IntelliJImageResource.kt](foo.kt) sets `devScale = 1.0`, `16x16` icon gives `factor = 1.0` "
            "and `OBJ_SCALE = 1.0`, so `sizeVariant()` bails on `width != baseDesignWidth`.\n\n"
            "Suggested fix: Drop `OBJ_SCALE == 1.0` in `sizeVariant`, or document the limitation.\n"
            "Confirm, Confirm Follow-up, Nit, Drop, Question (4 items left)"
        )
        errs = lint_triage(bad_triage)
        self.assertTrue(any("Markdown heading" in e for e in errs))
        self.assertTrue(any("severity tag" in e for e in errs))
        self.assertTrue(any("[AI find]" in e for e in errs))
        self.assertTrue(any("Too many inline backticks" in e for e in errs))
        self.assertTrue(any("Anchor:" in e for e in errs))
        self.assertTrue(any("![alt](path)" in e for e in errs))
        self.assertTrue(any("escape-hatch" in e for e in errs))
        self.assertTrue(any("standalone line" in e for e in errs))
        self.assertTrue(any("fenced kotlin" in e for e in errs))

        bold_non_heading = (
            "**3/15 — [Medium] Bold non-heading title**\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Plain summary.\n\n"
            "Suggested fix: Do the fix.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        bold_errs = lint_triage(bold_non_heading)
        self.assertTrue(any("Markdown heading" in e for e in bold_errs))
        self.assertTrue(any("severity tag" in e for e in bold_errs))

        low_nit_heading = (
            "### 4/5 — [Low/Nit] Tagged heading\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Plain summary.\n\n"
            "Suggested fix: Do the fix.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertTrue(any("severity tag" in e for e in lint_triage(low_nit_heading)))

    def test_accepts_clean_rewrite_with_code_slice(self) -> None:
        good_triage = (
            "### 9/15 — Swing validates `@WxH` variants against light dimensions\n\n"
            "Anchor: [DataLoaderImageResourceHolder.kt](file:///tmp/DataLoaderImageResourceHolder.kt#L120)\n\n"
            "When checking whether a dark variant matches 20x20 pixels, Swing loads the file without Dark Mode or Stroke "
            "modifiers, so it measures the light file instead. A valid dark variant is then rejected whenever the light "
            "icon uses a different size.\n\n"
            "```kotlin\n"
            "val actual = designSize(variant)\n"
            "```\n\n"
            "![Dark mode validation against light file](/tmp/dark.png)\n\n"
            "Suggested fix: Pass the active modifiers into both base measurement and variant validation.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertEqual([], lint_triage(good_triage))

        combined_before_after = (
            "### 4/4 — Extra allocation\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Allocates load parameters per lookup.\n\n"
            "```kotlin\n// Current (PR):\nval a = old()\n// Suggested after:\nval a = new()\n```\n\n"
            "Suggested fix: Check `stroke != null` directly.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertTrue(any("separate explicitly labeled fenced blocks" in e for e in lint_triage(combined_before_after)))

        temporal_comment_triage = (
            "### 2/4 — Order problem\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Swapping wrappers loses state during `toggle()`.\n\n"
            "```kotlin\n"
            "// Before resolving icon, keep outer modifiers intact.\n"
            "// After resolving icon, drop cached layout.\n"
            "val x = resolve(icon)\n"
            "```\n\n"
            "**Suggested options:**\n"
            "1. Keep `rawDescriptor`, `boundedFits`, `iconScale`, and `dark` canonically.\n"
            "2. Separate `DarkStateModifier` from `ForceDarkVariantModifier` in `LayerHelpers`.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertEqual([], lint_triage(temporal_comment_triage))

        suggested_fix_over_budget = (
            "### 2/4 — Extra allocation\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Allocates load parameters per lookup.\n\n"
            "```kotlin\nval x = old()\n```\n\n"
            "Suggested fix: Pass `a`, `b`, `c`, `d`, and `e` directly.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertTrue(any("Too many inline backticks" in e for e in lint_triage(suggested_fix_over_budget)))

        placeholder_media_triage = (
            "### 1/2 — Scaling mismatch\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Renders at wrong size.\n\n"
            "![Capture](https://static.sebastiano.dev/public/<uploaded-on-confirm>.png)\n\n"
            "Suggested fix: Use `designSize`.\n\n"
            "- **C** — **F** — **N** — **D** — **Q**"
        )
        self.assertTrue(any("placeholder remote upload URLs" in e for e in lint_triage(placeholder_media_triage)))

        unverified_triage_leak = (
            "### 1/5 — [Unverified AI find] Wrong attribution in §3\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\nPlain summary.\n\nSuggested fix: Fix it.\n\n- **C** — **F** — **N** — **D** — **Q**"
        )
        self.assertTrue(any("during §3 triage" in e for e in lint_triage(unverified_triage_leak)))

        standalone_suggestion_triage = (
            "### 2/4 — Calls helper improperly\n\n"
            "Anchor: [Foo.kt](file:///tmp/Foo.kt#L1)\n\n"
            "Calling `oldCall()` fails.\n\n"
            "```suggestion\nnewCall()\n```\n\n"
            "Suggested fix: Replace `oldCall()`.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertTrue(any("current-code block" in e for e in lint_triage(standalone_suggestion_triage)))

        unverified_triage = (
            "### 1/5 — [Unverified] Windows path separator assertion fails\n\n"
            "**`Anchor:`** [PathTest.kt](file:///tmp/PathTest.kt#L12)\n\n"
            "Could not run on Windows locally; serializing paths with `toString()` leaks backslashes.\n\n"
            "`Current (PR):`\n\n"
            "```kotlin\n"
            "assertEquals(expected, path.invariantSeparatorsPathString)\n"
            "```\n\n"
            "**Suggested fix**: Compare normalized path strings in the test assertion.\n\n"
            "- **C** — Confirm: Add to draft review.\n"
            "- **F** — Confirm Follow-up: Frame as follow-up.\n"
            "- **N** — Nit: Add as non-blocking `Nit:`.\n"
            "- **D** — Drop: Discard.\n"
            "- **Q** — Question:\n"
            "verification check (routing to a `roles.fast` fact-finder or Pioneer).\n"
            "_(Free-form replies are always welcome.)_"
        )
        self.assertEqual([], lint_triage(unverified_triage))

        unified_cluster_triage = (
            "### 1/1 — Canonical state eliminates scaling drift across helpers\n\n"
            "**Anchor**: [LayerLayout.kt](file:///tmp/LayerLayout.kt#L10)\n\n"
            "Pre-baking runtime scaling flags causes `CompoundSize` and `render` to diverge.\n\n"
            "- `fitArea` with `relative` measures scaled while painting unscaled.\n"
            "- `fillArea` computes `original / area` instead of `area / original`.\n"
            "- `SwingIcon` drops `iconScale` inside `FillAreaScale` chains.\n\n"
            "```kotlin\nval factor = area / original\n```\n\n"
            "Suggested options:\n1. Evaluate sizes directly against `ScalingContext`.\n\n"
            "- **C** — **F** — **N** — **D** — **Q**"
        )
        self.assertEqual([], lint_triage(unified_cluster_triage))

    def test_rejects_grab_bag_bundling_phrases(self) -> None:
        bad_variants = [
            ("Minor cleanups in FooTest", "Apply these cleanups."),
            ("Test naming", "There are a few non-blocking cleanups in this file."),
            ("Helper formatting", "Fix a couple of minor cleanups in the helper."),
            ("Test hygiene", "Address these polish/cleanup items together."),
            ("Style tweaks", "Bundle these misc nits together."),
        ]
        for title, body in bad_variants:
            card = (
                f"### 3/5 — {title}\n\n"
                "Anchor: [FooTest.kt](file:///tmp/FooTest.kt#L12)\n\n"
                f"{body}\n\n"
                "```kotlin\nval unused = 1\n```\n\n"
                "Suggested fix: Split or apply the change.\n\n"
                "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
            )
            errs = lint_triage(card)
            self.assertTrue(any("grab-bag" in e for e in errs), f"Expected grab-bag error for {title!r}/{body!r}, got: {errs}")

        allowed_variants = [
            (
                "Missing cleanup in tearDown",
                "The fixture never restores `JewelFlags` after modifying it, which leaks state across tests.",
                "JewelFlags.useCustomPopup = true",
            ),
            (
                "Shared JVM test pollution",
                "Several test cleanup methods call `IconLoader.deactivate()`, poisoning the shared JVM.",
                "IconLoader.deactivate()",
            ),
            (
                "Popup teardown ordering",
                "When multiple cleanup hooks run out of order, the popup listener leaks.",
                "disposeHook()",
            ),
            (
                "Diacritic clipping",
                "Several Polish diacritics clip at 12sp when line height is fixed.",
                "Text(text)",
            ),
            (
                "Redundant checks",
                "Various nit-picking checks duplicate the formatter rule.",
                "checkStyle()",
            ),
        ]
        for title, body, code in allowed_variants:
            card = (
                f"### 3/5 — {title}\n\n"
                "Anchor: [FooTest.kt](file:///tmp/FooTest.kt#L24)\n\n"
                f"{body}\n\n"
                f"```kotlin\n{code}\n```\n\n"
                "Suggested fix: Fix the single underlying issue.\n\n"
                "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
            )
            self.assertEqual([], lint_triage(card), f"Unexpected error for {body!r}")

    def test_comment_and_spectre_checks(self) -> None:
        self.assertTrue(lint_comment("Use <svg><rect/></svg>\n\n[AI find]", expect_ai_find=True))
        self.assertEqual(
            [],
            lint_comment(
                "[AI find] Clearing `cache` fixes the crash.\n\nCan we update this line?\n\n```suggestion\ncache.clear()\n```",
                expect_ai_find=True,
            ),
        )
        self.assertEqual(
            [],
            lint_comment(
                "[AI+human find] Canonical state fixes these cases:\n\n"
                "- Keep `ScaleModifier` and `DarkModifier` separate.\n"
                "- Evaluate `MeasurePass` per `ScalingContext` cleanly.\n"
                "- Remove `CompoundSize` wrapper flags from `LayerLayout`.",
                expect_ai_find=True,
            ),
        )
        self.assertTrue(
            any(
                "inline backtick budget" in e
                for e in lint_comment("- Overloaded `a`, `b`, `c`, `d`, `e` bullet.", expect_ai_find=False)
            )
        )
        self.assertEqual(
            [],
            lint_comment(
                "[AI find] Reject remote URLs.\n\nCan we update this guard?\n\n"
                "```suggestion\n// Before calling Files.notExists, reject non-local URLs.\nif (!isLocal(url)) return null\n```",
                expect_ai_find=True,
            ),
        )
        self.assertTrue(any("at the very start" in e for e in lint_comment("Looks buggy.\n\n[Unverified AI find]")))
        self.assertTrue(any("very end" in e for e in lint_comment("Use this:\n\n```suggestion   \nfoo()\n```\n\nThoughts?")))
        bad_before_and_suggestion = (
            "[AI find] Avoid allocating parameters.\n\n"
            "```kotlin\n// Before\nval x = old()\n```\n\n"
            "```suggestion\nval x = new()\n```\n\n"
            "Can we change this?"
        )
        bad_errs = lint_comment(bad_before_and_suggestion, expect_ai_find=True)
        self.assertTrue(any("'// Before'" in e for e in bad_errs))
        self.assertTrue(any("very end" in e for e in bad_errs))
        bad_spectre = 'title = "Issue #7b: 17x17"\ng.drawRect(0, 0, w, h)\n<rect x="1" y="1" width="14" height="14"/>'
        self.assertEqual(3, len(lint_spectre(bad_spectre)))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Lint jewel-review triage, PR comment, or Spectre harness text.")
    parser.add_argument("--mode", choices=("triage", "comment", "spectre"), default="triage")
    parser.add_argument("--file", type=Path, help="Input markdown/source file")
    parser.add_argument("--stdin", action="store_true", help="Read input from stdin")
    parser.add_argument("--issue", type=int, default=None, help="Override triage issue number (1 vs 2+)")
    parser.add_argument("--ai-find", action="store_true", help="Expect leading [AI find] in comment mode")
    parser.add_argument("--approved", action="store_true", help="Allow ready-to-merge phrasing in comment mode")
    parser.add_argument("--json", action="store_true", help="Emit JSON result")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(LintTests)
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if res.wasSuccessful() else 1

    if args.stdin:
        text = sys.stdin.read()
    elif args.file:
        text = args.file.read_text(encoding="utf-8")
    else:
        parser.error("Provide --file, --stdin, or --self-test")
        return 2

    if args.mode == "triage":
        errors = lint_triage(text, issue_num=args.issue)
    elif args.mode == "comment":
        errors = lint_comment(text, expect_ai_find=args.ai_find, approved=args.approved)
    else:
        errors = lint_spectre(text)

    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors}, indent=2))
    else:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        if not errors:
            print("OK")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
