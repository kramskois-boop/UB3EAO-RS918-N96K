#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_build_config.py - host-side gate for the *disabled* build options.

The firmware has a number of build options that are stored as commented-out
defines in the board configuration headers, e.g.

    mchf-eclipse/hardware/uhsdr_board.h
        //#define USE_CONVOLUTION
        //#define OBSOLETE_NR
    mchf-eclipse/hardware/uhsdr_board_config.h
        //#define DAC1    GPIO_PIN_5

Most of these are switched off on purpose, and some of them no longer compile
when someone uncomments them (the code behind the flag has rotted since the
option was disabled).  This script turns that silent risk into a CI gate:

  1. scan both board headers for commented-out '#define' lines;
  2. collect the translation units that can actually see each option - the
     units whose source or one of its included files mentions the name (the
     include dependencies come from the '.d' files written by tools/build.py);
     when no '.d' file is available for a unit, that unit is checked for every
     option (safe fallback);
  3. re-run the unit's own compile command from build/compile_commands.json with
     '-fsyntax-only' plus '-D<OPTION>' and a temporary directory only - the
     build directory, the object files and the artifacts are never touched;
  4. compare the set of (OPTION, source) pairs that fail with the manifest
     tests/build_config_known_breakage.txt (format: 'OPTION  repo/relative/path'
     lines, '#' comments).
     A new failure fails the gate; a manifest entry that no longer fails also
     fails it (the manifest is a two-way contract: it must not hide regressions
     and it must be pruned when a known breakage gets fixed).

Only boolean feature switches are checked by default ('//#define NAME' with no
value).  Commented-out parameter macros ('//#define NAME value') are reported
but not compiled: telling the compiler '-DNAME' would not mimic uncommenting
them and the valued defines in uhsdr_board_config.h are board-pin constants,
not feature switches.

Usage: 
    python3 tools/check_build_config.py                 # check <repo>/build
    python3 tools/check_build_config.py build-b7        # any build directory
    python3 tools/check_build_config.py artifacts      # CI: extracted artifacts
    python3 tools/check_build_config.py build --verbose
    python3 tools/check_build_config.py build --jobs 8 --timeout 60
    python3 tools/check_build_config.py build --manifest /tmp/other.txt

The script only needs Python 3.8+ and the same compiler that produced
compile_commands.json.  Exit code: 0 = pass, 1 = new/stale breakage,
2 = the check itself could not run (missing compile_commands.json, toolchain...).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
DEFAULT_REPO_ROOT = SCRIPT_PATH.parent.parent

BOARD_HEADERS = (
    Path("mchf-eclipse") / "hardware" / "uhsdr_board.h",
    Path("mchf-eclipse") / "hardware" / "uhsdr_board_config.h",
)
DEFAULT_MANIFEST = Path("tests") / "build_config_known_breakage.txt"
DEFAULT_BUILD_DIR = "build"
DEFAULT_JOBS = min(32, max(4, (os.cpu_count() or 4) * 2))
DEFAULT_TIMEOUT = 180.0

# a commented-out define: optional whitespace, '//', optional whitespace,
# '#define NAME' and everything else on the line is the value (if any)
DISABLED_DEFINE_RE = re.compile(r"^\s*//\s*#\s*define\s+([A-Za-z_]\w*)(.*)$")

# compile-command flags that are removed before '-fsyntax-only' is added:
#   -o/-MF/-MT/-MQ take the next argument, the others are standalone.
DROP_FLAGS_WITH_VALUE = {"-o", "-MF", "-MT", "-MQ"}
DROP_FLAGS = {"-c", "-MMD", "-MP", "-MD", "-M", "-MM"}


class CheckError(Exception):
    """the check itself cannot run (exit code 2)"""


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def strip_c_comments(text):
    """replace /*...*/ and //... comments with blanks, keep line structure

    Needed because the disabled options are literals in the board headers: a
    plain string search finds '#define USE_CONVOLUTION' inside the comment for
    every unit that includes the header.  String and character literals are
    skipped so that a '//' inside a string is not treated as a comment.
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            end = text.find("\n", i)
            if end < 0:
                end = n
            out.append(" " * (end - i))
            i = end
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(re.sub(r"[^\n]", " ", text[i:end]))
            i = end
        elif ch in "\"'":
            quote = ch
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == quote:
                    j += 1
                    break
                j += 1
            out.append(text[i:j])
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def parse_make_words(text):
    r"""split a make dependency list into words

    gcc writes bare '\' as a path separator but escapes a space inside a path
    as '\ ', so a plain .split() tears Windows paths apart.  Same helper as in
    tools/build.py (which parses the same .d files for incremental builds). 
    """
    words = []
    current = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt.isspace() or nxt in "\\#":
                current += nxt          # escaped character, e.g. a space
            else:
                current += ch + nxt     # ordinary Windows path separator
            i += 2
            continue
        if ch.isspace():
            if current:
                words.append(current)
                current = ""
        else:
            current += ch
        i += 1
    if current:
        words.append(current)
    return words


def parse_depfile(dep_path):
    """return the dependency paths listed in one .d file (first rule only)"""
    try:
        text = dep_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\\\n", " ")
    marker = ".o:"
    pos = text.find(marker)
    if pos < 0:
        return []
    right = text[pos + len(marker):].split("\n", 1)[0]
    result = []
    for token in parse_make_words(right):
        token = token.strip()
        if token:
            result.append(Path(token.replace("\\", "/")))
    return result


def resolve_depfile(entry, build_dir):
    """locate the .d file that belongs to one compile_commands.json entry

    Normally it sits next to the object file as recorded in "output" (this is
    what tools/build.py writes).  When the compile database was produced in the
    Docker image and only the small dependency files were copied into the
    artifact directory, the absolute image path is not valid any more - then
    the part after 'obj/' is looked up below <build_dir>/obj/ instead.
    """
    output = entry.get("output")
    if not output:
        return None
    path = Path(output)
    candidates = []
    if path.suffix == ".o":
        candidates.append(path.with_suffix(".d"))
    else:
        candidates.append(Path(str(path) + ".d"))
    normalised = str(output).replace("\\", "/")
    marker = "/obj/"
    pos = normalised.rfind(marker)
    if pos >= 0:
        relative = normalised[pos + len(marker):]
        if relative.endswith(".o"):
            relative = relative[:-2] + ".d"
        candidates.append(build_dir / "obj" / Path(relative))
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def relative_source(source, repo_root):
    """repo-relative POSIX path used both in the manifest and in the report"""
    try:
        return Path(source).resolve().relative_to(repo_root).as_posix()
    except (ValueError, OSError):
        return Path(str(source).replace("\\", "/")).as_posix()


# ---------------------------------------------------------------------------
# header scan
# ---------------------------------------------------------------------------

def scan_disabled_defines(header_paths):
    """return {name: (header, line)} for every commented-out boolean define"""
    options = {}
    valued = {}
    for header in header_paths:
        try:
            text = header.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise CheckError("cannot read board header %s: %s" % (header, exc))
        for lineno, line in enumerate(text.splitlines(), 1):
            match = DISABLED_DEFINE_RE.match(line)
            if not match:
                continue
            name = match.group(1)
            value = match.group(2).strip()
            if value:
                valued[name] = (header, lineno)
            else:
                options[name] = (header, lineno)
    return options, valued


# ---------------------------------------------------------------------------
# affected translation units
# ---------------------------------------------------------------------------

class Unit(object):
    """one compile_commands.json entry plus its dependency information"""

    __slots__ = ("file", "arguments", "directory", "depfile", "tokens")

    def __init__(self, entry, build_dir):
        self.file = Path(entry["file"])
        self.arguments = list(entry.get("arguments") or [])
        if not self.arguments:
            command = entry.get("command")
            if not command:
                raise CheckError("compile_commands.json entry without arguments: %r"
                                 % (entry,))
            import shlex
            self.arguments = shlex.split(command)
        self.directory = entry.get("directory")
        self.depfile = resolve_depfile(entry, build_dir)
        self.tokens = None          # set of option names seen; None = unknown


def load_units(compile_db, build_dir):
    try:
        data = json.loads(Path(compile_db).read_text(encoding="utf-8"))
    except OSError as exc:
        raise CheckError("cannot read %s: %s" % (compile_db, exc))
    except ValueError as exc:
        raise CheckError("%s is not valid JSON: %s" % (compile_db, exc))
    if not isinstance(data, list) or not data:
        raise CheckError("%s does not contain a non-empty compile database" % compile_db)
    units = []
    seen = set()
    for entry in data:
        if "file" not in entry:
            raise CheckError("compile_commands.json entry without 'file': %r" % (entry,))
        # the same source can be a translation unit of several build targets
        # (firmware and bootloader compile some HAL files with different flags),
        # so only exact duplicate entries are dropped - keying by source path
        # alone would silently skip a target
        key = (str(entry["file"]), str(entry.get("output")))
        if key in seen:
            continue
        seen.add(key)
        units.append(Unit(entry, build_dir))
    return units


def compute_affected_units(units, options, verbose=False):
    """annotate every unit with the set of disabled options it can see

    A unit's visibility comes from its own source file and from the files listed
    in the matching .d dependency file (the exact include closure used by the
    compiler).  Sources are read once per unique path and searched for all
    option names in one regular expression pass.

    unit.tokens is None when the dependency information is missing or unusable:
    such a unit is checked with every option (the documented fallback) instead
    of being silently skipped.
    """
    if not options:
        return
    token_re = re.compile(r"\b(?:%s)\b" % "|".join(re.escape(name) for name in sorted(options)))
    text_cache = {}
    file_tokens = {}

    def tokens_of(path):
        """(readable, option names) for one source/header file, cached"""
        key = str(path)
        if key in file_tokens:
            return file_tokens[key]
        if key not in text_cache:
            try:
                text_cache[key] = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text_cache[key] = None
        text = text_cache[key]
        if text is None:
            result = (False, frozenset())
        else:
            result = (True, frozenset(match.group(0) for match in
                                      token_re.finditer(strip_c_comments(text))))
        file_tokens[key] = result
        return result

    with_deps = 0
    usable = 0
    for unit in units:
        dependencies = []
        if unit.depfile is not None:
            with_deps += 1
            dependencies = parse_depfile(unit.depfile)
        paths = []
        seen_files = set()
        for path in [unit.file] + dependencies:
            key = str(path)
            if key in seen_files:
                continue
            seen_files.add(key)
            paths.append(path)
        found = set()
        readable = True
        for path in paths:
            ok, tokens = tokens_of(path)
            if not ok:
                readable = False
            found |= tokens
        # usable only when the whole dependency closure (the source file and
        # every listed include) could actually be read - otherwise the unit is
        # compiled for every option instead of being silently skipped
        if unit.depfile is not None and dependencies and readable:
            unit.tokens = found
            usable += 1
        else:
            unit.tokens = None
    if verbose:
        print("[build-config] dependency files usable for %d of %d units (%d have a .d file)"
              % (usable, len(units), with_deps))
    if usable < len(units):
        print("[build-config] WARNING: %d unit(s) without usable dependency data - "
              "they are checked against every disabled option (safe fallback)"
              % (len(units) - usable))


def affected(unit, option):
    return unit.tokens is None or option in unit.tokens


# ---------------------------------------------------------------------------
# syntax-only compile
# ---------------------------------------------------------------------------

def syntax_only_command(unit, option):
    """the unit's own compile command, reduced to a -D<option> syntax check"""
    arguments = list(unit.arguments)
    command = [arguments[0]]
    i = 1
    while i < len(arguments):
        arg = arguments[i]
        if arg in DROP_FLAGS_WITH_VALUE:
            i += 2
            continue
        if arg in DROP_FLAGS:
            i += 1
            continue
        if arg.startswith("-MF") and len(arg) > 3:
            i += 1
            continue
        command.append(arg)
        i += 1
    command.extend(["-fsyntax-only", "-D" + option])
    return command


def run_syntax_check(unit, option, timeout):
    command = syntax_only_command(unit, option)
    cwd = unit.directory if unit.directory and Path(unit.directory).is_dir() else None
    try:
        proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                              errors="replace", timeout=timeout)
        return proc.returncode, proc.stderr or ""
    except subprocess.TimeoutExpired:
        return "timeout", "timed out after %.0f s" % timeout
    except OSError as exc:
        return "error", "cannot run the compiler: %s" % exc


def first_error_lines(stderr, limit=2):
    lines = []
    for line in (stderr or "").splitlines():
        if "error:" in line or "fatal error:" in line:
            lines.append(line.strip())
            if len(lines) >= limit:
                break
    if not lines:
        lines = [line.strip() for line in (stderr or "").splitlines() if line.strip()][:limit]
    return lines


def run_checks(units, options, jobs, timeout, verbose=False):
    """compile every (option, affected unit) pair; return option -> failures"""
    failures = {}
    total = 0
    start = time.time()
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        for option in sorted(options):
            selected = [unit for unit in units if affected(unit, option)]
            if not selected:
                failures[option] = []
                if verbose:
                    print("[build-config]   %-40s no compiled unit references it (dead option)"
                          % option)
                continue
            started = time.time()
            failed = []
            futures = [(unit, executor.submit(run_syntax_check, unit, option, timeout))
                       for unit in selected]
            for unit, future in futures:
                code, stderr = future.result()
                if code != 0:
                    failed.append((unit, code, stderr))
            failures[option] = failed
            total += len(selected)
            if verbose or failed:
                print("[build-config]   %-40s units=%-4d failed=%-3d (%.1f s)"
                      % (option, len(selected), len(failed), time.time() - started))
    if verbose:
        print("[build-config] %d syntax-only compile command(s) in %.1f s"
              % (total, time.time() - start))
    return failures


# ---------------------------------------------------------------------------
# manifest
# ---------------------------------------------------------------------------

def load_manifest(path):
    """return {(option, repo/relative/path): (line number, reason comment or None)}"""
    entries = {}
    if not Path(path).is_file():
        return entries
    reason = None
    for lineno, raw in enumerate(Path(path).read_text(encoding="utf-8",
                                                      errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            reason = line.lstrip("#").strip()
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            raise CheckError("%s:%d: expected 'OPTION path', got %r"
                             % (path, lineno, raw))
        option, source = parts
        source = source.replace("\\", "/").strip()
        key = (option, source)
        if key in entries:
            raise CheckError("%s:%d: duplicate manifest entry %s  %s"
                             % (path, lineno, option, source))
        entries[key] = (lineno, reason)
    return entries


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def format_seconds(seconds):
    if seconds < 1.0:
        return "%.2f s" % seconds
    return "%.1f s" % seconds


def main(argv):
    parser = argparse.ArgumentParser(
        description="check that the disabled build options still compile")
    parser.add_argument("build_dir", nargs="?", default=None,
                        help="build directory with compile_commands.json "
                             "(default: <repo>/build)")
    parser.add_argument("--repo-root", default=None,
                        help="repository root (default: the parent of tools/)")
    parser.add_argument("--manifest", default=None,
                        help="known-breakage manifest "
                             "(default: tests/build_config_known_breakage.txt)")
    parser.add_argument("--jobs", type=int, default=DEFAULT_JOBS,
                        help="parallel compile workers (default: %(default)s)")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT,
                        help="per-compile timeout in seconds (default: %(default)s)")
    parser.add_argument("--verbose", action="store_true",
                        help="print every option and its affected unit count")
    args = parser.parse_args(argv)

    start = time.time()
    repo_root = Path(args.repo_root).resolve() if args.repo_root else DEFAULT_REPO_ROOT
    build_dir = Path(args.build_dir).resolve() if args.build_dir else repo_root / DEFAULT_BUILD_DIR
    manifest = Path(args.manifest).resolve() if args.manifest else repo_root / DEFAULT_MANIFEST
    compile_db = build_dir / "compile_commands.json"

    print("[build-config] repo      : %s" % repo_root)
    print("[build-config] build dir : %s" % build_dir)
    if not compile_db.is_file():
        raise CheckError("missing %s - run 'python3 tools/build.py firmware' first"
                         % compile_db)

    header_paths = [repo_root / relative for relative in BOARD_HEADERS]
    for header in header_paths:
        if not header.is_file():
            raise CheckError("missing board header %s" % header)
    options, valued = scan_disabled_defines(header_paths)
    print("[build-config] disabled boolean options: %d (%s)"
          % (len(options), ", ".join(sorted(options)) or "none"))
    if valued:
        print("[build-config] skipped commented-out parameter macros (not boolean "
              "switches): %s" % ", ".join(sorted(valued)))

    units = load_units(compile_db, build_dir)
    print("[build-config] compile database: %d units" % len(units))
    compute_affected_units(units, options, verbose=args.verbose)
    if not options:
        print("[build-config] PASS: no disabled boolean build option found")
        return 0

    missing_compilers = sorted({unit.arguments[0] for unit in units
                                if not Path(unit.arguments[0]).is_file()})
    if missing_compilers:
        raise CheckError("ARM compiler not found: %s (run the check where the "
                         "toolchain that produced the build is installed)"
                         % ", ".join(missing_compilers))

    failures = run_checks(units, options, max(1, args.jobs), args.timeout,
                          verbose=args.verbose)
    # the "clean"/"dead" summary is only meaningful when the dependency
    # information is complete; in the all-units fallback mode every option is
    # compiled against every unit and nothing can be called "dead"
    deps_complete = all(unit.tokens is not None for unit in units)
    clean = [option for option in sorted(options)
             if deps_complete and not failures[option]
             and any(option in unit.tokens for unit in units)]
    dead = [option for option in sorted(options)
            if deps_complete and not any(option in unit.tokens for unit in units)]
    if clean:
        print("[build-config] options that still compile cleanly: %s"
              % ", ".join(clean))
    if dead:
        print("[build-config] disabled options not referenced by any compiled unit "
              "(nothing to check): %s" % ", ".join(dead))
    actual = {}
    for option, failed in failures.items():
        for unit, code, stderr in failed:
            actual[(option, relative_source(unit.file, repo_root))] = (code, stderr)

    expected = load_manifest(manifest)
    if not Path(manifest).is_file():
        print("[build-config] manifest %s not found - every failure is new" % manifest)
    else:
        print("[build-config] manifest %s: %d known failure(s)"
              % (manifest, len(expected)))

    new_failures = sorted(set(actual) - set(expected))
    stale_entries = sorted(set(expected) - set(actual))
    if not new_failures and not stale_entries:
        print("[build-config] PASS: %d option(s) checked, %d known breakage(s) still "
              "reproduce; no new or stale entries (%s)"
              % (len(options), len(expected), format_seconds(time.time() - start)))
        return 0

    if new_failures:
        print("")
        print("[build-config] NEW FAILURES (option became broken, or manifest incomplete):")
        for option, source in new_failures:
            code, stderr = actual[(option, source)]
            detail = "timeout" if code == "timeout" else "exit %s" % code
            print("  %-40s %s  (%s)" % (option, source, detail))
            for line in first_error_lines(stderr):
                print("      %s" % line.replace(str(repo_root) + os.sep, ""))
    if stale_entries:
        print("")
        print("[build-config] STALE MANIFEST ENTRIES (no longer fail, remove them):")
        for option, source in stale_entries:
            lineno, reason = expected[(option, source)]
            print("  %-40s %s  (line %d)" % (option, source, lineno))
    print("")
    print("[build-config] FAIL: %d new failure(s), %d stale manifest entr(y/ies)"
          % (len(new_failures), len(stale_entries)))
    if new_failures:
        print("[build-config] if these breakages are pre-existing and accepted, add them to %s:"
              % manifest)
        for option, source in new_failures:
            print("    %s  %s" % (option, source))
    if stale_entries:
        print("[build-config] if a fix was intentional, drop the matching line(s) from %s"
              % manifest)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except CheckError as exc:
        sys.stderr.write("[build-config] ERROR: %s\n" % exc)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit(130)
