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
FENCED_BLOCK_RE = re.compile(r"```([a-zA-Z0-9_-]*)\n.*?```", re.DOTALL)
INLINE_BACKTICK_RE = re.compile(r"`[^`\n]+`")
PROSE_FILE_LINK_RE = re.compile(
    r"\[[^\]]+\.(?:kt|kts|java|bzl|xml|py|mjs|md)(?:[^\]]*)\]\([^)]+\)|\b[A-Za-z0-9_]+\.(?:kt|kts|java)(?::\d+|#L\d+)\b"
)
NON_IMAGE_MEDIA_LINK_RE = re.compile(
    r"(?<!!)\[[^\]]+\]\([^)]+\.(?:png|webp|svg|gif)(?:\?[^)]*)?\)",
    re.IGNORECASE,
)
DOC_HEDGE_RE = re.compile(
    r"\bor\s+(?:just\s+)?document\s+(?:the|this)\s+(?:bug|limitation|broken|behavior|quirk)\b",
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


def _strip_fenced_blocks(text: str) -> tuple[str, List[str]]:
    langs: List[str] = []

    def _repl(match: re.Match[str]) -> str:
        langs.append(match.group(1).strip().lower())
        return ""

    stripped = FENCED_BLOCK_RE.sub(_repl, text)
    return stripped, langs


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
        if "[ai find]" in text.lower():
            errors.append("Do not show '[AI find]' during §3 triage (keep for §5 GitHub comments).")
    elif "[ai find]" in text.lower():
        errors.append("Do not show '[AI find]' during §3 triage (keep for §5 GitHub comments).")

    if "Suggested fix:" not in text and "Suggested options:" not in text:
        errors.append("Missing mandatory 'Suggested fix:' (or 'Suggested options:').")
    elif DOC_HEDGE_RE.search(text):
        errors.append("Do not propose 'or document the bug/limitation' as an escape-hatch Suggested fix.")

    if NON_IMAGE_MEDIA_LINK_RE.search(text):
        errors.append("Embed Spectre captures inline with ![alt](path), not as a [file](path) link.")

    if TALLY_ID_LEAK_RE.search(text):
        errors.append("Do not expose internal tally/suspect IDs (e.g., 'Issue #N', 'comment #N').")

    stripped, fence_langs = _strip_fenced_blocks(text)
    prose_lines = [
        ln
        for ln in stripped.splitlines()
        if not ln.lstrip().startswith("Anchor:")
        and not ln.lstrip().startswith("Suggested fix:")
        and ln.strip() != COMPACT_PROMPT_LINE
        and not HEADER_RE.match(ln)
    ]
    prose_body = "\n".join(prose_lines)

    backticks = INLINE_BACKTICK_RE.findall(prose_body)
    if len(backticks) > max_inline_backticks:
        errors.append(
            f"Too many inline backticks in prose ({len(backticks)} > {max_inline_backticks}): {backticks[:6]}..."
        )

    plain_num_bt = BACKTICK_PLAIN_NUM_RE.findall(prose_body)
    if plain_num_bt:
        errors.append(f"Do not wrap plain numbers/dimensions in backticks: {plain_num_bt}.")

    if PROSE_FILE_LINK_RE.search(prose_body):
        errors.append("Keep file/line citations strictly on the 'Anchor:' line, not mid-prose.")

    has_code_or_diagram = any(lang in {"kotlin", "java", "suggestion", "diff", "mermaid"} for lang in fence_langs)
    needs_code = (
        require_code_slice
        if require_code_slice is not None
        else bool(CODE_MECHANICS_RE.search(prose_body))
    )
    if needs_code and not has_code_or_diagram:
        errors.append(
            "Prose discusses code calls/expressions without a fenced kotlin/suggestion/mermaid block."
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
    if expect_ai_find:
        if not (trimmed.startswith("[AI find]") or trimmed.startswith("[Unverified AI find]")):
            if "[ai find]" in trimmed.lower():
                errors.append("'[AI find]' must be at the very start of the GitHub comment, never appended.")
            else:
                errors.append("Missing leading '[AI find]' / '[Unverified AI find]' prefix on AI-originated comment.")

    if RAW_SVG_HTML_RE.search(text):
        errors.append("Raw inline <svg> HTML is stripped by GFM; use ```mermaid or upload PNG/SVG.")

    if TALLY_ID_LEAK_RE.search(text):
        errors.append("Do not leak internal triage/tally numbers ('Issue #N', 'comment #N') in GitHub comments.")

    if not approved and READY_TO_MERGE_RE.search(text):
        errors.append("Do not write 'ready to merge' while blockers remain or PR is not approved.")

    stripped, _ = _strip_fenced_blocks(text)
    for idx, para in enumerate(re.split(r"\n\s*\n", stripped), start=1):
        if para.lstrip().startswith(">"):
            continue
        bt = INLINE_BACKTICK_RE.findall(para)
        if len(bt) > max_backticks_per_paragraph:
            errors.append(
                f"Paragraph {idx} exceeds inline backtick budget ({len(bt)} > {max_backticks_per_paragraph})."
            )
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
            "and `OBJ_SCALE = 1.0`, so `sizeVariant` bails on `width != baseDesignWidth`.\n\n"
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
            "val actual = designSize(variant, imageModifiers = activeModifiers)\n"
            "```\n\n"
            "![Dark mode validation against light file](/tmp/dark.png)\n\n"
            "Suggested fix: Pass the active modifiers into both base measurement and variant validation.\n\n"
            "**C**onfirm, Confirm **F**ollow-up, **N**it, **D**rop, **Q**uestion"
        )
        self.assertEqual([], lint_triage(good_triage))

        unverified_triage = (
            "### 1/5 — [Unverified] Windows path separator assertion fails\n\n"
            "Anchor: [PathTest.kt](file:///tmp/PathTest.kt#L12)\n\n"
            "Could not run on Windows locally; serializing paths with `toString()` leaks backslashes.\n\n"
            "```kotlin\n"
            "assertEquals(expected, path.invariantSeparatorsPathString)\n"
            "```\n\n"
            "Suggested fix: Compare normalized path strings in the test assertion.\n\n"
            "- **C** — Confirm\n- **F** — Follow-up\n- **N** — Nit\n- **D** — Drop\n- **Q** — Question"
        )
        self.assertEqual([], lint_triage(unverified_triage))

    def test_comment_and_spectre_checks(self) -> None:
        self.assertTrue(lint_comment("Use <svg><rect/></svg>\n\n[AI find]", expect_ai_find=True))
        self.assertEqual(
            [],
            lint_comment(
                "[AI find] Clearing `cache` fixes the crash.\n\n```kotlin\ncache.clear()\n```",
                expect_ai_find=True,
            ),
        )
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
