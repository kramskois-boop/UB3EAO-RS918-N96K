# Host-side regression tests (N96K P2)

No compiler, no firmware, no third-party Python packages: these tests parse the
C sources of the UB3EAO RS918 N96K firmware tree and check the invariants that are
invisible to the compiler.

Current state (v1.2 tree + B1 test tooling): **1754 checks passed, 0 failed, 3 known, 0 skipped**.
The three KNOWN entries are documented audit findings (see `known_issues.py`);
they do not fail the run.

```bash
python3 tests/run_all.py          # exit 0 = pass, 1 = failures
python3 tests/run_all.py --verbose
```

Layout:

| File | Purpose |
|---|---|
| `run_all.py` | entry point, runs every check module and aggregates the result |
| `checkbase.py` | PASS/FAIL/KNOWN/SKIP bookkeeping |
| `cparse.py` | small dependency-free C helpers (comments, `#if 0`, `#define`, initializers, arrays) |
| `check_filters.py` | FIR/IIR-lattice/biquad descriptor and coefficient tables |
| `check_iq.py` | Nizar IQ coefficient tables, descriptors and `FilterPathInfo` references |
| `check_files_mak.py` | every filter driver is in `files.mak` (P0-2 regression) |
| `check_versions.py` | UHSDR 2.9.48 / product / bootloader identity; the bootloader must be exactly **5.0.4** (a 4.1.2 rollback is a hard failure, audit F5) |
| `check_eeprom.py` | EEPROM address map consistency **and** the `ConfigEntryInfo[]` descriptor binding (F11, see below) |
| `eeprom_descriptor_map.txt` | frozen EEPROM descriptor binding snapshot used by `check_eeprom.py` (data file, not a check module) |
| `build_config_known_breakage.txt` | known-broken disabled build options for `tools/check_build_config.py` (CI gate, data file) |
| `check_vswr.py` | VSWR/PA foldback safety invariants (audit P0-4/P1-1/A1): state machine, threshold EEPROM+menu, A1 power clamp, calculation guard/caps, minimal-drive recovery, `SWR!` indication, out-of-band TX interlock |
| `check_audio.py` | static biquad instances in `audio_driver.c` |
| `known_issues.py` | documented defects accepted as KNOWN (XFAIL); delete an entry once fixed |

## EEPROM descriptor binding snapshot (F11)

`check_eeprom.py` parses `ConfigEntryInfo[]` from
`mchf-eclipse/drivers/ui/ui_configuration.c` (including the
`UI_C_EEPROM_BAND_*_PF` token-pasting rows) and verifies that every descriptor
still binds the same `EEPROM_*` address to the same `ts.*` / `swrm.*`
variable and `ConfigEntry` type.  That binding — not just the `#define` map —
is the persistence contract for the settings a user already has in flash, so it
is frozen in `tests/eeprom_descriptor_map.txt`.  The check also verifies the
table structure (one trailing `ConfigEntry_Stop`, six positional descriptor
fields, no two descriptors on one address, `ConfigEntry_Int32` occupying two
words), that the `UiConfiguration_ReadConfigEntries/WriteConfigEntries` loops
still use the table, and that `UiConfiguration_GetEntry()` keeps its sparse-map
lookup (linear search by the `.id` field).

A swap, deletion or re-addressing of a descriptor row (e.g. moving the VSWR
threshold from 426 to `EEPROM_EXPFLAGS1` = 427) fails the test.  Adding a new
setting at the end of the map is a legitimate change but also changes the
contract: review the diff and regenerate the snapshot explicitly:

```bash
python3 tests/check_eeprom.py --update-golden   # writes tests/eeprom_descriptor_map.txt
```

Never regenerate the snapshot just to make a red CI green.

Adding a check: create `check_<name>.py` with `run(repo) -> Results`, add it to
`CHECK_MODULES` in `run_all.py`.  Failures must be actionable: print
`file:line` and the expected/actual values.  Do not fail on things that cannot
be resolved statically - use `res.skip()` instead.

## Build-config gate (disabled `#define` options)

The firmware has feature switches that are commented out in
`mchf-eclipse/hardware/uhsdr_board.h` / `uhsdr_board_config.h`
(`//#define USE_CONVOLUTION`, `//#define OBSOLETE_NR`, ...).  Some of them no
longer compile when uncommented, so `tools/check_build_config.py` turns that
into a CI gate.  It is a *host tool*, not part of `run_all.py`: it needs
`build/compile_commands.json` and the ARM GCC that produced it.

```bash
python3 tools/build.py firmware                    # once: writes compile_commands.json
python3 tools/check_build_config.py build          # exit 0 = pass, 1 = new/stale breakage
python3 tools/check_build_config.py build --verbose
```

For every commented-out boolean switch it recompiles the units that include the
switch (the include closure comes from the `.d` files) with
`-fsyntax-only -D<OPTION>` and compares the failing unit list with
`tests/build_config_known_breakage.txt`.  The contract is two-way: a failure
that is not listed fails, and a listed pair that starts compiling also fails
(the entry is stale and must be removed in the same change).  The current
baseline has 6 boolean options, 17 known failures (`USE_CONVOLUTION` 16 units,
`OBSOLETE_NR` 1 unit) - both are pre-existing, intentionally disabled code.

Commented-out *parameter* macros (`//#define DAC1 GPIO_PIN_5`, ...) are
reported but not checked: `-DNAME` does not reproduce uncommenting a valued
define, and those board-pin constants are not feature switches.

CI runs the same check inside the pinned build image
(`docker run ... python3 tools/check_build_config.py artifacts`, see
`.github/workflows/build.yml`) after the firmware artifacts and their `.d`
files have been extracted.
