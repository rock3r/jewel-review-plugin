#!/usr/bin/env python3
"""Deterministic, zero-dependency diff pre-scanner for JetBrains Jewel PRs.

Scans a git diff range (--base / --head / <range>), diff file (--diff-file), or
stdin (--stdin) in <3s for deterministic Jewel & IJPL monorepo review traps.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple


SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Nit": 3, "Reminder": 4}

METALAVA_VERSIONED_RE = re.compile(
    r"(?:^|/)metalava/.+-(?:api(?:-stable)?|baseline(?:-stable)?)-(\d+\.\d+\.\d+(?:-[A-Za-z0-9._-]+)?)\.txt$"
)
PUBLIC_DATA_CLASS_RE = re.compile(
    r"^\s*(?:(?:public|open|sealed|abstract|expect|actual|@[\w.]+(?:\([^)]*\))?)\s+)*data\s+class\b"
)
IMPL_FUN_START_RE = re.compile(
    r"^\s*(?:internal|private)\s+(?:inline\s+|suspend\s+|override\s+|@[\w.]+(?:\([^)]*\))?\s+)*fun\s+(?:<[^>]+>\s+)?([A-Za-z0-9_]*Impl)\s*\("
)
PARAM_DEFAULT_RE = re.compile(r"=\s*[^=>,\n]+")
VALUE_CLASS_RE = re.compile(r"@JvmInline\b|\bvalue\s+class\b")
KT_JVM_LIBRARY_RE = re.compile(r"\bkt_jvm_library\s*\(")
MAIN_RUNFILES_RE = re.compile(r"""["'][^"']*_main/[^"']*["']|_main/""")
COLON_PATH_SEP_RE = re.compile(
    r"""(?:File\.pathSeparator|pathSeparatorChar)|(?:split|joinToString)\(\s*["']:["']\s*\)|runfiles[^;\n]*["']:["']"""
)
TEE_PIPE_RE = re.compile(r"\|\s*tee\b")
PIPEFAIL_RE = re.compile(r"\b(?:pipefail|PIPESTATUS)\b")
UNUSED_IMPORT_GET_RE = re.compile(r"^\s*import\s+[\w.]+\.(get|getValue)\s*$")
SAFE_LET_RE = re.compile(r"\?\.\s*let\s*\{")
STRING_FORMAT_RE = re.compile(r"(?:String\.format|\.format)\s*\(")
REGEX_ATOMIC_PLUS_RE = re.compile(r"\(\?>[^)]+\)[+*]")
PATTERN_COMPILE_RE = re.compile(r"\bPattern\.compile\s*\(")
TODO_RE = re.compile(r"//\s*TODO\b(?!.*JEWEL-\d+)")
COLOR_TRANSPARENT_TINT_RE = re.compile(r"\b(?:iconTint|tint|contentColor)\s*=\s*Color\.Transparent\b")
IS_LOCAL_BUILD_RE = re.compile(r"\$IS_LOCAL_BUILD\$")
JNA_REF_RE = re.compile(r"\b(?:com\.sun\.jna|Foundation\.invoke|JnaLoader)\b")
FFM_REF_RE = re.compile(r"\bjava\.lang\.foreign\b")
INTELLIJ_FORK_DEP_RE = re.compile(
    r"(?:kotlinx-coroutines-[^\"'\s]*-intellij-|skiko-awt-runtime-all|\bJnaLoader\b)"
)
OPTIONAL_PLUGIN_BRIDGE_RE = re.compile(
    r"""optional\s*=\s*["']true["']|intellij\.markdown|<depends\b|<plugin\b|name=["'][^"']*markdown[^"']*["']""",
    re.IGNORECASE,
)


@dataclass
class Finding:
    rule: str
    severity: str
    file: str
    line: Optional[int]
    message: str
    snippet: str = ""


@dataclass
class DiffLine:
    kind: str  # '+', '-', ' '
    new_line: Optional[int]
    old_line: Optional[int]
    text: str


@dataclass
class DiffFile:
    old_path: str
    new_path: str
    status: str  # 'A', 'M', 'D', 'R'
    lines: List[DiffLine]

    @property
    def path(self) -> str:
        return self.new_path if self.new_path != "/dev/null" else self.old_path


def is_test_path(path: str) -> bool:
    norm = path.replace("\\", "/")
    return (
        "/test/" in norm
        or "/tests/" in norm
        or "-tests/" in norm
        or "/testFixtures/" in norm
        or "/androidTest/" in norm
        or norm.endswith("Test.kt")
        or norm.endswith("Tests.kt")
    )


def detect_release_version(repo_dir: Path, diff_files: Sequence[DiffFile]) -> Optional[str]:
    for df in diff_files:
        if df.path.endswith("platform/jewel/gradle.properties") or df.path == "gradle.properties":
            for dl in df.lines:
                if dl.kind == "+":
                    m = re.match(r"^\s*jewel\.release\.version\s*=\s*([^\s#]+)", dl.text)
                    if m:
                        return m.group(1)

    for candidate in (
        repo_dir / "platform/jewel/gradle.properties",
        repo_dir / "gradle.properties",
    ):
        if candidate.is_file():
            try:
                for raw in candidate.read_text(encoding="utf-8").splitlines():
                    m = re.match(r"^\s*jewel\.release\.version\s*=\s*([^\s#]+)", raw)
                    if m:
                        return m.group(1)
            except OSError:
                pass
    return None


def parse_unified_diff(diff_text: str) -> List[DiffFile]:
    files: List[DiffFile] = []
    current: Optional[DiffFile] = None
    old_ln = 0
    new_ln = 0
    in_hunk = False

    for raw in diff_text.splitlines():
        if raw.startswith("diff --git "):
            parts = raw.split()
            old_p = parts[2][2:] if len(parts) >= 4 and parts[2].startswith("a/") else ""
            new_p = parts[3][2:] if len(parts) >= 4 and parts[3].startswith("b/") else ""
            current = DiffFile(old_path=old_p, new_path=new_p, status="M", lines=[])
            files.append(current)
            in_hunk = False
            continue

        if current is None:
            continue

        if not in_hunk:
            if raw.startswith("new file mode "):
                current.status = "A"
            elif raw.startswith("deleted file mode "):
                current.status = "D"
            elif raw.startswith("rename from "):
                current.status = "R"
                current.old_path = raw[len("rename from ") :].strip()
            elif raw.startswith("rename to "):
                current.new_path = raw[len("rename to ") :].strip()
            elif raw.startswith("--- "):
                p = raw[4:].strip()
                if p.startswith("a/"):
                    p = p[2:]
                current.old_path = p
            elif raw.startswith("+++ "):
                p = raw[4:].strip()
                if p.startswith("b/"):
                    p = p[2:]
                current.new_path = p
            elif raw.startswith("@@ "):
                m = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
                if m:
                    old_ln = int(m.group(1))
                    new_ln = int(m.group(2))
                    in_hunk = True
            continue

        if raw.startswith("@@ "):
            m = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
            if m:
                old_ln = int(m.group(1))
                new_ln = int(m.group(2))
            continue

        if raw.startswith("+"):
            current.lines.append(DiffLine("+", new_ln, None, raw[1:]))
            new_ln += 1
        elif raw.startswith("-"):
            current.lines.append(DiffLine("-", None, old_ln, raw[1:]))
            old_ln += 1
        elif raw.startswith(" "):
            current.lines.append(DiffLine(" ", new_ln, old_ln, raw[1:]))
            old_ln += 1
            new_ln += 1
        elif raw.startswith("\\ No newline"):
            continue
        else:
            in_hunk = False

    return files


def scan_diff(diff_text: str, release_version: Optional[str] = None) -> List[Finding]:
    diff_files = parse_unified_diff(diff_text)
    findings: List[Finding] = []
    seen_keys: set[Tuple[str, str, Optional[int]]] = set()

    def add(rule: str, severity: str, file_path: str, line: Optional[int], message: str, snippet: str = "") -> None:
        key = (rule, file_path, line)
        if key in seen_keys:
            return
        seen_keys.add(key)
        findings.append(Finding(rule=rule, severity=severity, file=file_path, line=line, message=message, snippet=snippet.strip()[:160]))

    has_iml_change = any(df.path.endswith(".iml") for df in diff_files)
    diff_mentions_ffm = any(
        dl.kind in ("+", " ") and FFM_REF_RE.search(dl.text)
        for df in diff_files
        for dl in df.lines
    )
    diff_has_grey = False
    diff_has_gray = False
    maven_dep_reminder_paths: List[str] = []

    for df in diff_files:
        path = df.path
        norm = path.replace("\\", "/")
        added = [dl for dl in df.lines if dl.kind == "+"]
        removed = [dl for dl in df.lines if dl.kind == "-"]
        is_kt = norm.endswith(".kt") or norm.endswith(".kts")
        is_test = is_test_path(norm)

        # 1. Archived Metalava dumps
        m_met = METALAVA_VERSIONED_RE.search(norm)
        if m_met:
            dump_ver = m_met.group(1)
            if release_version and dump_ver != release_version:
                add(
                    "archived-metalava-edit",
                    "Critical",
                    path,
                    None,
                    f"Archived Metalava dump ({dump_ver} != current jewel.release.version {release_version}) was modified/deleted; historical dumps are immutable.",
                )
            elif not release_version and df.status in ("M", "D"):
                add(
                    "archived-metalava-edit",
                    "High",
                    path,
                    None,
                    f"Versioned Metalava dump ({dump_ver}) modified/deleted; verify {dump_ver} equals jewel.release.version.",
                )

        # 2. Stray .idea/*, RELEASE NOTES.md, README.md, $IS_LOCAL_BUILD$
        if "/.idea/" in f"/{norm}" and "/testdata/" not in f"/{norm.lower()}":
            if norm.endswith(".idea/modules.xml") and has_iml_change:
                pass
            else:
                add(
                    "stray-idea-edit",
                    "High",
                    path,
                    None,
                    "Stray .idea/ edit detected; verify it is not IDE workspace noise or an unintended project file change.",
                )

        if norm.endswith("platform/jewel/RELEASE NOTES.md") or norm == "RELEASE NOTES.md":
            add(
                "release-notes-md-edit",
                "High",
                path,
                None,
                "Direct edit to RELEASE NOTES.md (usually auto-extracted on release, or accidental AI PR-prep slop).",
            )

        for dl in added:
            if IS_LOCAL_BUILD_RE.search(dl.text):
                add(
                    "local-build-placeholder",
                    "Critical",
                    path,
                    dl.new_line,
                    "Literal $IS_LOCAL_BUILD$ placeholder added; likely local-only build config leak.",
                    dl.text,
                )

        # 3. Bazel / BUILD.bazel / .bazelrc traps
        if norm.endswith("BUILD.bazel") or norm.endswith(".bzl"):
            for dl in added:
                if KT_JVM_LIBRARY_RE.search(dl.text):
                    add(
                        "bazel-kt-jvm-library",
                        "Critical",
                        path,
                        dl.new_line,
                        "Raw kt_jvm_library used in BUILD.bazel/.bzl; always use IJPL jvm_library (kt_jvm_library defaults to JVM target 1.8 and leaks implicit deps).",
                        dl.text,
                    )

        if ".bazelrc" in norm:
            for dl in added:
                low = dl.text.lower()
                if ("windows" in low or "d:\\" in low or "c:\\" in low) and ":windows" not in low and not dl.text.lstrip().startswith("#"):
                    add(
                        "bazelrc-missing-windows-qualifier",
                        "High",
                        path,
                        dl.new_line,
                        "Windows-oriented .bazelrc line lacks ':windows' config qualifier.",
                        dl.text,
                    )

        for dl in added:
            if MAIN_RUNFILES_RE.search(dl.text):
                add(
                    "bazel-windows-main-runfiles",
                    "High",
                    path,
                    dl.new_line,
                    "Hardcoded '_main/' Bazel runfiles path fails on Windows (MANIFEST-only runfiles without _main/ symlink tree).",
                    dl.text,
                )
            if not norm.endswith(".md") and COLON_PATH_SEP_RE.search(dl.text):
                if "File.pathSeparator" not in dl.text and "pathSeparatorChar" not in dl.text:
                    add(
                        "hardcoded-colon-path-separator",
                        "High",
                        path,
                        dl.new_line,
                        "Hardcoded ':' path separator breaks Windows (use File.pathSeparator / ';').",
                        dl.text,
                    )

        # 4. ide-laf-bridge optional plugin dependency check
        if "ide-laf-bridge" in norm and (norm.endswith(".iml") or norm.endswith(".xml") or norm.endswith(".kts")):
            for dl in added:
                if OPTIONAL_PLUGIN_BRIDGE_RE.search(dl.text):
                    add(
                        "ide-laf-bridge-optional-plugin",
                        "Critical",
                        path,
                        dl.new_line,
                        "Potential optional IJ plugin dependency in ide-laf-bridge; disabling that plugin disables every plugin using Jewel.",
                        dl.text,
                    )

        # 5. Standalone POM / plugin.xml / jpackage alphabetical JAR shadowing
        is_jewel_scope = norm.startswith("platform/jewel/") or not norm.startswith("platform/")
        if (
            is_jewel_scope
            and any(seg in norm for seg in ("int-ui-standalone", "/markdown/", "/icons", "ide-laf-bridge"))
            and not is_test
            and not norm.endswith(".tests.iml")
        ):
            if norm.endswith(("build.gradle.kts", ".iml", "plugin.xml", "libs.versions.toml")):
                maven_dep_reminder_paths.append(path)

        if (is_jewel_scope and any(seg in norm for seg in ("int-ui-standalone", "markdown", "icons"))) or norm.endswith("JewelMavenArtifacts.kt"):
            for dl in added:
                if INTELLIJ_FORK_DEP_RE.search(dl.text):
                    add(
                        "standalone-intellij-fork-jar-shadowing",
                        "Critical",
                        path,
                        dl.new_line,
                        "IntelliJ-forked or IDE-only artifact (*-intellij-*, skiko-awt-runtime-all, JnaLoader) referenced in standalone packaging/module; jpackage loads JARs alphabetically and can crash with NoSuchMethodError.",
                        dl.text,
                    )

        # 6. Shell / CI | tee without pipefail
        if norm.endswith((".sh", ".yml", ".yaml", ".kts", ".py")) or "/scripts/" in norm:
            file_has_pipefail = any(PIPEFAIL_RE.search(dl.text) for dl in df.lines if dl.kind in ("+", " "))
            for dl in added:
                if TEE_PIPE_RE.search(dl.text) and not file_has_pipefail:
                    add(
                        "ci-tee-masks-exit-code",
                        "High",
                        path,
                        dl.new_line,
                        "'| tee' without 'set -o pipefail' or PIPESTATUS masks failing check exit codes (silent false-green CI).",
                        dl.text,
                    )

        # 7. FFM / JNA leftovers & grey/gray renames
        for dl in added + removed:
            low = dl.text.lower()
            if '"grey"' in low or "'grey'" in low:
                diff_has_grey = True
            if '"gray"' in low or "'gray'" in low or re.search(r"\bgray\b", low):
                diff_has_gray = True

        if diff_mentions_ffm or "ffm" in norm.lower():
            for dl in added:
                if JNA_REF_RE.search(dl.text):
                    add(
                        "ffm-leftover-jna-ref",
                        "High",
                        path,
                        dl.new_line,
                        "JNA reference (com.sun.jna / Foundation.invoke / JnaLoader) alongside FFM changes; check for unmigrated callers or tests.",
                        dl.text,
                    )
                if FFM_REF_RE.search(dl.text):
                    add(
                        "ffm-native-access-flag-reminder",
                        "Reminder",
                        "(diff-wide)",
                        None,
                        f"JBR 25 FFM/native access added (first seen in {path}:{dl.new_line}); verify --enable-native-access=ALL-UNNAMED in spectreTest, SPECTRE_JVM_FLAGS, samples, and standalone-e2e.bzl.",
                    )

        # 8. Kotlin-specific checks
        if is_kt:
            # Track multi-line *Impl signature and @InternalJewelApi/@ExperimentalJewelApi pairing
            impl_open = False
            impl_name = ""
            impl_start_line: Optional[int] = None
            paren_depth = 0

            # Scan added lines for API annotation pairing & Kotlin checks
            for idx, dl in enumerate(df.lines):
                if dl.kind != "+":
                    continue
                txt = dl.text
                stripped = txt.strip()
                if stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
                    if TODO_RE.search(txt):
                        add(
                            "todo-missing-youtrack",
                            "Nit",
                            path,
                            dl.new_line,
                            "TODO without linked JEWEL-xxxx YouTrack issue.",
                            txt,
                        )
                    continue

                if not is_test:
                    # Public data class ban
                    if PUBLIC_DATA_CLASS_RE.match(txt) and not re.search(r"\b(?:private|internal)\b", txt.split("data class")[0]):
                        add(
                            "public-data-class",
                            "Critical",
                            path,
                            dl.new_line,
                            "Public data class breaks binary compatibility when fields are added; use @GenerateDataFunctions instead.",
                            txt,
                        )

                    # @JvmInline value class ABI check (public/protected API surface)
                    if VALUE_CLASS_RE.search(txt) and not re.search(r"\b(?:private|internal)\b", txt):
                        add(
                            "value-class-abi-check",
                            "High",
                            path,
                            dl.new_line,
                            "@JvmInline value class touched: never wrap uncomparable Java/external types, and never replace nullable value-class params without preserving <init>(..., DefaultConstructorMarker).",
                            txt,
                        )

                    # Missing @ApiStatus pairing
                    for jewel_ann, ij_ann in (
                        ("@InternalJewelApi", "@ApiStatus.Internal"),
                        ("@ExperimentalJewelApi", "@ApiStatus.Experimental"),
                    ):
                        if jewel_ann in txt:
                            window = "\n".join(
                                other.text
                                for other in df.lines[max(0, idx - 4) : min(len(df.lines), idx + 5)]
                                if other.kind in ("+", " ")
                            )
                            short_ann = ij_ann.split(".")[1]
                            if not re.search(rf"@(?:ApiStatus\.)?{re.escape(short_ann)}\b", window):
                                add(
                                    "missing-apistatus-pairing",
                                    "High",
                                    path,
                                    dl.new_line,
                                    f"{jewel_ann} used without {ij_ann}; Kotlin internal/experimental markers still expose JVM/Java callers.",
                                    txt,
                                )

                    # internal/private *Impl default arguments ban
                    m_impl = IMPL_FUN_START_RE.match(txt)
                    if m_impl:
                        impl_open = True
                        impl_name = m_impl.group(1)
                        impl_start_line = dl.new_line
                        paren_depth = txt.count("(") - txt.count(")")
                        params_part = txt[m_impl.end() :]
                        if paren_depth <= 0:
                            params_part = params_part.rsplit(")", 1)[0]
                            impl_open = False
                        if PARAM_DEFAULT_RE.search(params_part):
                            add(
                                "impl-default-args",
                                "High",
                                path,
                                impl_start_line,
                                f"internal/private {impl_name}() has default parameter values; forward every argument explicitly from public overloads.",
                                txt,
                            )
                    elif impl_open:
                        paren_depth += txt.count("(") - txt.count(")")
                        check_part = txt if paren_depth > 0 else txt.split(")", 1)[0]
                        if PARAM_DEFAULT_RE.search(check_part):
                            add(
                                "impl-default-args",
                                "High",
                                path,
                                impl_start_line,
                                f"internal/private {impl_name}() has default parameter values; forward every argument explicitly from public overloads.",
                                txt,
                            )
                        if paren_depth <= 0:
                            impl_open = False

                # Regex Pattern greedy/atomic stack recursion trap
                if REGEX_ATOMIC_PLUS_RE.search(txt) or (
                    PATTERN_COMPILE_RE.search(txt) and ("+" in txt or "*" in txt)
                ):
                    add(
                        "regex-stack-recursion-check",
                        "High",
                        path,
                        dl.new_line,
                        "Inspect java.util.regex.Pattern for recursive greedy (*, +) or atomic (?>...)+ quantifiers; use possessive ++/*+/?+ and test >3,000-char inputs.",
                        txt,
                    )

                # Kotlin style & linter blind-spot nits
                m_get = UNUSED_IMPORT_GET_RE.match(txt)
                if m_get:
                    add(
                        "unused-import-get-check",
                        "Nit",
                        path,
                        dl.new_line,
                        f"Detekt & ktfmt whitelist unused 'import ...{m_get.group(1)}'; verify it is actually used.",
                        txt,
                    )
                if SAFE_LET_RE.search(txt):
                    add(
                        "prefer-if-not-null-over-let",
                        "Nit",
                        path,
                        dl.new_line,
                        "Prefer 'if (x != null)' over '?.let { ... }' per Jewel Kotlin style.",
                        txt,
                    )
                if not is_test and STRING_FORMAT_RE.search(txt) and "Locale." not in txt:
                    add(
                        "string-format-missing-locale",
                        "Nit",
                        path,
                        dl.new_line,
                        "String.format without explicit Locale (use Locale.ENGLISH for hardcoded English formatting).",
                        txt,
                    )
                if not is_test and COLOR_TRANSPARENT_TINT_RE.search(txt):
                    add(
                        "color-transparent-vs-unspecified",
                        "Medium",
                        path,
                        dl.new_line,
                        "Use Color.Unspecified (not Color.Transparent) for unset/no-tint icon or content colors.",
                        txt,
                    )

    if maven_dep_reminder_paths:
        add(
            "jewel-maven-artifacts-reminder",
            "Reminder",
            maven_dep_reminder_paths[0],
            None,
            "Dependencies/descriptors changed in standalone/bridge/markdown/icons modules; audit build/src/org/jetbrains/intellij/build/JewelMavenArtifacts.kt, plugin.xml, and transitive closures.",
        )

    if diff_has_grey and diff_has_gray:
        add(
            "grey-gray-rename-sweep",
            "Medium",
            "(diff-wide)",
            None,
            "Both 'grey' and 'gray' appear in the diff; sweep string-literal LaF/JSON keys and siblings for missed renames.",
        )

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 99), f.file, f.line or 0))
    return findings


def load_diff(args: argparse.Namespace) -> Tuple[str, Path]:
    repo_dir = Path(args.repo).resolve()
    if args.stdin:
        return sys.stdin.read(), repo_dir
    if args.diff_file:
        return Path(args.diff_file).read_text(encoding="utf-8"), repo_dir

    cmd = ["git", "-C", str(repo_dir), "diff", "--no-color", "--unified=3"]
    if args.range:
        cmd.append(args.range)
    elif args.base:
        head = args.head or "HEAD"
        cmd.append(f"{args.base}...{head}")
    else:
        cmd.append("HEAD")

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"git diff failed ({proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout, repo_dir


def format_markdown(findings: Sequence[Finding], release_version: Optional[str]) -> str:
    if not findings:
        ver_note = f" (jewel.release.version={release_version})" if release_version else ""
        return f"jewel-pr-precheck: 0 deterministic traps found{ver_note}."

    lines = [
        f"jewel-pr-precheck: {len(findings)} hit(s)"
        + (f" (jewel.release.version={release_version})" if release_version else "")
    ]
    for f in findings:
        loc = f"{f.file}:{f.line}" if f.line else f.file
        lines.append(f"- [{f.severity}] `{f.rule}` — `{loc}`: {f.message}")
        if f.snippet:
            lines.append(f"  `{f.snippet}`")
    return "\n".join(lines)


class PrecheckSelfTest(unittest.TestCase):
    def test_catches_all_core_deterministic_traps(self) -> None:
        sample_diff = """diff --git a/platform/jewel/ui/metalava/ui-api-0.37.0.txt b/platform/jewel/ui/metalava/ui-api-0.37.0.txt
index 1111111..2222222 100644
--- a/platform/jewel/ui/metalava/ui-api-0.37.0.txt
+++ b/platform/jewel/ui/metalava/ui-api-0.37.0.txt
@@ -1,1 +1,1 @@
-old
+new
diff --git a/platform/jewel/ui/src/main/kotlin/Sample.kt b/platform/jewel/ui/src/main/kotlin/Sample.kt
new file mode 100644
--- /dev/null
+++ b/platform/jewel/ui/src/main/kotlin/Sample.kt
@@ -0,0 +1,22 @@
+import org.jetbrains.jewel.foundation.state.getValue
+
+public data class BadConfig(val x: Int)
+
+@JvmInline
+value class BadWrapper(val node: Any)
+
+@InternalJewelApi
+internal fun LinkImpl(
+    enabled: Boolean = true,
+) {
+    val path = "_main/platform/jewel/test"
+    val joined = items.joinToString(":")
+    val p = Pattern.compile("(?>a+)+")
+    val msg = String.format("%.2f", 1.0)
+    val tint = Color.Transparent
+    val x = nullable?.let { it.toString() }
+    // TODO: fix later
+    iconTint = Color.Transparent
+}
+val buildTag = "$IS_LOCAL_BUILD$"
diff --git a/platform/jewel/ui/BUILD.bazel b/platform/jewel/ui/BUILD.bazel
--- a/platform/jewel/ui/BUILD.bazel
+++ b/platform/jewel/ui/BUILD.bazel
@@ -1,0 +1,3 @@
+kt_jvm_library(
+    name = "bad_target",
+)
diff --git a/platform/jewel/ide-laf-bridge/src/main/resources/intellij.jewel.ideLafBridge.xml b/platform/jewel/ide-laf-bridge/src/main/resources/intellij.jewel.ideLafBridge.xml
--- a/platform/jewel/ide-laf-bridge/src/main/resources/intellij.jewel.ideLafBridge.xml
+++ b/platform/jewel/ide-laf-bridge/src/main/resources/intellij.jewel.ideLafBridge.xml
@@ -1,0 +1,1 @@
+<module name="intellij.markdown" optional="true"/>
diff --git a/platform/jewel/int-ui-standalone/build.gradle.kts b/platform/jewel/int-ui-standalone/build.gradle.kts
--- a/platform/jewel/int-ui-standalone/build.gradle.kts
+++ b/platform/jewel/int-ui-standalone/build.gradle.kts
@@ -1,0 +1,1 @@
+implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core-jvm:1.10.2-intellij-1")
diff --git a/platform/jewel/scripts/check-api.sh b/platform/jewel/scripts/check-api.sh
--- a/platform/jewel/scripts/check-api.sh
+++ b/platform/jewel/scripts/check-api.sh
@@ -1,0 +1,1 @@
+./gradlew check | tee build.log
diff --git a/platform/jewel/RELEASE NOTES.md b/platform/jewel/RELEASE NOTES.md
--- a/platform/jewel/RELEASE NOTES.md
+++ b/platform/jewel/RELEASE NOTES.md
@@ -1,0 +1,1 @@
+* accidental line
diff --git a/.idea/workspace.xml b/.idea/workspace.xml
--- a/.idea/workspace.xml
+++ b/.idea/workspace.xml
@@ -1,0 +1,1 @@
+<change/>
diff --git a/platform/jewel/foundation/src/main/kotlin/MacFfm.kt b/platform/jewel/foundation/src/main/kotlin/MacFfm.kt
--- a/platform/jewel/foundation/src/main/kotlin/MacFfm.kt
+++ b/platform/jewel/foundation/src/main/kotlin/MacFfm.kt
@@ -1,0 +1,3 @@
+import java.lang.foreign.Arena
+val x = Foundation.invoke("grey")
+val y = "gray"
"""
        findings = scan_diff(sample_diff, release_version="0.44.0")
        rules = {f.rule for f in findings}
        expected = {
            "archived-metalava-edit",
            "public-data-class",
            "value-class-abi-check",
            "missing-apistatus-pairing",
            "impl-default-args",
            "bazel-windows-main-runfiles",
            "hardcoded-colon-path-separator",
            "regex-stack-recursion-check",
            "unused-import-get-check",
            "prefer-if-not-null-over-let",
            "string-format-missing-locale",
            "color-transparent-vs-unspecified",
            "todo-missing-youtrack",
            "local-build-placeholder",
            "bazel-kt-jvm-library",
            "ide-laf-bridge-optional-plugin",
            "standalone-intellij-fork-jar-shadowing",
            "jewel-maven-artifacts-reminder",
            "ci-tee-masks-exit-code",
            "release-notes-md-edit",
            "stray-idea-edit",
            "ffm-leftover-jna-ref",
            "ffm-native-access-flag-reminder",
            "grey-gray-rename-sweep",
        }
        missing = expected - rules
        self.assertFalse(missing, f"Missing expected rules: {sorted(missing)}")

    def test_ignores_current_metalava_and_clean_code(self) -> None:
        clean_diff = """diff --git a/platform/jewel/ui/metalava/ui-api-0.44.0.txt b/platform/jewel/ui/metalava/ui-api-0.44.0.txt
--- a/platform/jewel/ui/metalava/ui-api-0.44.0.txt
+++ b/platform/jewel/ui/metalava/ui-api-0.44.0.txt
@@ -1,1 +1,1 @@
-old
+new
diff --git a/platform/jewel/ui/src/main/kotlin/Clean.kt b/platform/jewel/ui/src/main/kotlin/Clean.kt
--- a/platform/jewel/ui/src/main/kotlin/Clean.kt
+++ b/platform/jewel/ui/src/main/kotlin/Clean.kt
@@ -1,0 +1,5 @@
+@InternalJewelApi
+@ApiStatus.Internal
+internal fun GoodImpl(enabled: Boolean) {
+    if (x != null) println(x)
+}
+diff --git a/platform/icons-api/intellij.platform.icons.api.iml b/platform/icons-api/intellij.platform.icons.api.iml
+--- a/platform/icons-api/intellij.platform.icons.api.iml
++++ b/platform/icons-api/intellij.platform.icons.api.iml
+@@ -1,0 +1,1 @@
++<orderEntry type="library" name="kotlinx-coroutines-core-jvm:1.10.2-intellij-1"/>
+diff --git a/platform/foo/testData/project/.idea/workspace.xml b/platform/foo/testData/project/.idea/workspace.xml
+--- a/platform/foo/testData/project/.idea/workspace.xml
++++ b/platform/foo/testData/project/.idea/workspace.xml
+@@ -1,0 +1,1 @@
++<component name="ChangeListManager"/>
"""
        findings = scan_diff(clean_diff, release_version="0.44.0")
        self.assertEqual(findings, [])


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Jewel PR diff pre-scanner")
    parser.add_argument("range", nargs="?", help="Optional git diff range (e.g. origin/master...HEAD)")
    parser.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    parser.add_argument("--base", help="Base git ref (compares <base>...<head>)")
    parser.add_argument("--head", default="HEAD", help="Head git ref (default: HEAD)")
    parser.add_argument("--stdin", action="store_true", help="Read unified diff from stdin")
    parser.add_argument("--diff-file", help="Read unified diff from a file")
    parser.add_argument("--release-version", help="Override current jewel.release.version")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument(
        "--fail-on-critical",
        action="store_true",
        help="Exit 1 when any Critical finding is detected",
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(PrecheckSelfTest)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1

    try:
        diff_text, repo_dir = load_diff(args)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    diff_files = parse_unified_diff(diff_text)
    release_version = args.release_version or detect_release_version(repo_dir, diff_files)
    findings = scan_diff(diff_text, release_version=release_version)

    if args.json:
        print(
            json.dumps(
                {
                    "release_version": release_version,
                    "count": len(findings),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        print(format_markdown(findings, release_version))

    if args.fail_on_critical and any(f.severity == "Critical" for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
