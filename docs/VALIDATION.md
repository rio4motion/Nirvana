# Validation

## Current 0.4.0 stabilization — 2026-10-13

- **253 Python tests passed, zero failures/skips** on CPython 3.12.14. The previous 187 remain, plus 66 stabilization cases: 9 coordinate diagnostics, 10 helper selection/source/dependency checks, 43 existing runtime cases replayed with the frozen original runtime, and 4 additional paired runtime/security cases.
- **17 official Luau syntax fixtures passed**, including refreshed bilingual examples and quantity/nesting boundaries; both original M1 simulated scenes pass. Runtime tests also compile and execute their harnesses with the official standalone tools.
- **68 actual Edge browser checks passed**: all 43 original checks and 25 stabilization checks. The main clipboard path reads the real browser clipboard; fallback/refusal/network/reordering paths use explicit controlled test conditions. Generated code/error strings remain text. The new screenshot `.tools/editor-qa/editor-v040-copy.png` was visually inspected.
- Catalog synchronization passes. Four existing M1 generated examples retain identical bytes. Before/after counts are reproducible through `tools/measure_luau.py`; its reconstructed six baseline outputs were compared byte for byte against original 0.3.0 captures.

No publication/deployment was performed. No new wheel was built for this task; older wheels remain historical snapshots. These results establish compiler, syntax, host-simulation, and browser behavior. **0.4.0 Roblox Studio execution remains unverified.** See [the stabilization report](STABILIZATION_REPORT.md) and [manual Studio protocol](DEVELOPER_HANDBOOK.md#10-verify-generated-programs-in-roblox-studio).

The 0.3.0 results below are historical.

Current v0.3.0 language-intelligence update, 2026-10-13: **187 Python tests passed, 0 failures, 0 skipped** on CPython 3.12.14. This retains the 139-test expansion baseline and adds 48 tests (37 intelligence/compiler/API tests and 11 standalone-Luau runtime tests). One original spelling-error input changed from `colour` to the actual typo `colur`, because `colour` is now supported; assertions remain. Existing legacy-pack coverage was extended.

- All 297 registered sentence forms (171 English, 126 Romanian) are compared with their canonical operation traces inside the Python suite. Tests cover all 31 operation definitions, localized examples, context-specific synonyms, duplicate-meaning edits, accent folding, quoted words, incomplete/error ranges, position expressions, guide metadata, safe contextual insertions, dismissal fingerprints and bounded configuration.
- Runtime regressions use official Luau 0.742 and explicit simulated Roblox APIs: nested action/event accounting, repeated events, live capacity release, rate refill, successful/failed allocations, object reuse, loop/call budgets, advanced profiles, position updates and both new delivered examples.
- **43 Microsoft Edge browser checks passed**, including automatic activation, above/upper-right geometry, narrow/scroll boundaries, selected-expression descriptions, expanded Language Guide, duplicate edits, optional Part fixes, undo, keyboard/mouse interaction, dismissal until relevant edits, and Romanian behavior. Screenshots in `.tools/editor-qa/` were visually inspected.
- **15 official Luau syntax fixtures passed** (11 delivered examples and four boundaries), plus **two original M1 simulated scene checks**. Catalog synchronization passed. Original M1 generated hashes remain unchanged.
- **23 clean offline installed-wheel smoke checks passed**, outside repository imports; all **35 packaged source/asset files match the workspace**. Checks include ten delivered EN/RO programs, guide/typo/duplicate support, profiles, reverse compatibility, HTTP assets and API selection/compilation. No runtime dependency was added.

Updated wheel: `dist/0.3.0-language-intelligence/nirvana_lang-0.3.0-py3-none-any.whl`; SHA256 `f834b2df75174f64fb6a50501856c1b7b84eda9905f46bbb136ab34286352ed6`. The older root-level 0.3.0 wheel is preserved as the previous expansion snapshot and does not contain this update. No package was published or deployed.

Roblox Studio execution of the extensions remains **unverified**. These results demonstrate compiler behavior, official Luau syntax/execution with simulated APIs, and an actual local browser editor demonstration. They do not establish engine physics/touch behavior or Studio editor integration. See [Language Intelligence](LANGUAGE_INTELLIGENCE.md), [resource configurations](RESOURCES.md), and the reproduction commands below.

## Earlier validation snapshots

Earlier typed-value expansion validation on 2026-10-13: **139 Python tests passed, 0 failures, 0 skipped**, on CPython 3.12.14. This preserves the original 70 tests and adds 69 extension/editor tests. The Romanian explain test now expects localized output. Official Luau 0.742 compiled **13 example/boundary files**; both M1 scene simulations passed. Actual Microsoft Edge browser automation passed **25 UI checks**. A clean offline installed wheel passed **12 smoke checks** outside the source import path. No extension behavior has been verified in Roblox Studio.

The suite contains 37 original M1 tests, 33 M2 tests, 30 language/regression tests, 19 extension runtime tests, 16 assistance tests and 4 local-server tests. The 13 M2 and 19 extension runtime tests use the official standalone Luau interpreter with explicit test doubles; several methods cover multiple cases/languages. Pure numeric programs also execute without Roblox service doubles. New cases cover quoted reverse tokens, typed expressions and depth limits, reassignment, grouped/else-if conditions, loops/exits/default parenting, dynamic Part properties, TouchEnded, destruction/recreation identity, localized diagnostics, static allocation analysis and runtime creation/rate/live/call budgets. The simulated scheduler now provides a deterministic clock and Destroying signals for budget checks.

Catalog tests cover all **38 grammar forms plus two expression topics**, including equivalent English/Romanian examples. The syntax script checks both language tours, original interactive demos, M1/M2 declaration boundaries, and 128 parts inside 16 nested loops with 32 declarations. M1 generated files retain their previous bytes; the five-part demo hash remains `316b2f3c05bba07ab16adbbe92249104d4d683579ff8716ee4d2f32187d4e250` in both languages. The M1 Studio scene has user-confirmed earlier engine execution; the extensions still require manual [interactive acceptance](M2_ROBLOX_STUDIO.md).

The browser checks exercise typing-triggered automatic suggestions, above/upper-right positioning, first-line/scroll/narrow-editor boundaries, highlighting, correction-only edits, Tab/Enter/mouse acceptance, arrows, Escape, caret movement, undo, ordinary typing, Romanian explanations and compilation through the UI. Screenshots were visually inspected. See [EDITOR.md](EDITOR.md) for reproduction. These verify a real local browser demonstration, not a Roblox Studio plugin.

Built wheel: `dist/nirvana_lang-0.3.0-py3-none-any.whl`, SHA256 `4c69e91bbb4c867f41066aac24ef31f76555d05f4a14ba9970b2e0f8d451d2c5`. The isolated `.tools/v030-package-smoke` installation compiled six EN/RO programs with output matching delivered files, checked Romanian corrections and M1 reverse translation, served all three packaged editor assets, and exercised the packaged completion endpoint. Building the wheel required downloading the build backend once; installation and all smoke checks then ran offline. Runtime dependencies remain empty.

The paragraph below records the original M1 delivery evidence.

Verified locally on Windows with **CPython 3.12.14** (37 tests) and official **Luau 0.742** binaries (seven syntax fixtures, two simulated scenes). The package setup and console entry point were exercised, as was a clean offline wheel installation with Romanian build/reverse/check outside the source import path. Compilation requires no Luau installation; the external toolchain below is for development verification.

## Automated tests

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

The suite covers English/Romanian grammar, names and quantities, colors and RGB, size/position/anchoring, source order and selections, unknown/ambiguous references, renamed references, safe generated locals, diagnostics, malformed/conflicting packs, different word order, reverse parsing, identity-preserving round trips, UTF-8 CLI behavior, and output preservation on failure.

## Official Luau toolchain

Download the Windows binaries from the [official 0.742 release](https://github.com/luau-lang/luau/releases/tag/0.742). To reproduce this workspace's tool installation:

```powershell
New-Item -ItemType Directory -Force .tools\luau | Out-Null
Invoke-WebRequest https://github.com/luau-lang/luau/releases/download/0.742/luau-windows.zip -OutFile .tools\luau-windows.zip
Expand-Archive -LiteralPath .tools\luau-windows.zip -DestinationPath .tools\luau -Force
```

Rebuild the examples, then verify:

```powershell
.\nirvana.cmd build examples\hello.nir
.\nirvana.cmd build examples\demo.nir
.\nirvana.cmd build examples\demo-ro.nir --language ro
.\nirvana.cmd build examples\casa.nir --language ro
.\nirvana.cmd build examples\interactive_game.nir
.\nirvana.cmd build examples\interactive_game-ro.nir --language ro
.\nirvana.cmd build examples\language_tour.nir
.\nirvana.cmd build examples\language_tour-ro.nir --language ro
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
```

`verify_luau.py` first checks that generated examples match their sources. It runs `luau-compile --null` against every delivered `.luau` example, an edge case with Unicode/escaped quotes/reserved names/RGB/scientific numbers, and the supported 128-part boundary with property changes. It then executes each demo in the standalone Luau interpreter with explicit test doubles for Instance, Color3, Vector3, and Workspace. Assertions check all five parts' names, colors, sizes, positions, anchored state, parenting, and the final placement order.

**These are syntax and simulated host checks. They do not run Roblox Studio or establish engine runtime behavior.** Manual acceptance guides: [M1](ROBLOX_STUDIO.md), [M2](M2_ROBLOX_STUDIO.md).

The standalone Luau analyzer does not provide the Roblox engine environment by default. Syntax compilation plus the narrow host fixtures give useful local evidence; Studio's actual API checks and execution are a separate step.

## Round trips

The tests compare canonical IR operation traces (creation identities and ordered property writes, ignoring source line numbers):

```text
Nirvana → IR → Luau → IR
Nirvana → Luau → English/Romanian Nirvana → IR
Supported Luau → IR → Nirvana → IR
```

The comparison expands multi-object operations into ordered writes, so named/unnamed identity and source order are checked without requiring identical formatting. Unsupported meaningful Luau fails before any output is written.
