# Nirvana 0.4.0 — pre-M3 stabilization report (historical)

This report records the earlier stabilization task. Current M3 A–C implementation/status and verification are in [M3_STABILIZATION_REPORT.md](M3_STABILIZATION_REPORT.md) and [PROJECT_STATE.md](../PROJECT_STATE.md). Claims below that general Instances/prompts/leaderstats are future work describe that earlier snapshot.

Date: 2026-10-13. This task extends the existing 0.3.0 implementation. It adds no language target, desktop application, publication, deployment, or new Roblox feature. The checkout has no Git metadata; original source/docs/examples were preserved locally under `.tools/v040-baseline` before editing.

## 1. Issues fixed

- Ambiguous comma-free coordinate arithmetic now produces `coordinate_expressions`, highlights the axes rather than `number`, explains commas in English/Romanian, and offers optional explicit boundaries. The reported example corrects to `move part number 1 to 0, height plus 5, 0`. Existing literal, variable, and compact single-token coordinate forms remain accepted. Suggestions insert commas without silently choosing a meaning.
- Structured Luau includes only helpers/state requested by emitted operations and their transitive dependencies. Dependencies are ordered and deduplicated; missing/cyclic registrations fail closed. Original helper bodies, safety checks, callback protection, source comments, and original M1 output remain intact. No branch/action elimination or unsafe constant-folding was introduced.
- The browser has an explicit **Copy Entire Luau** action with bilingual confirmation. It copies the successful program string rather than a selected/visible preview slice. Editing, language/example changes, a new compile, and failures clear code and disable copying. Stale successful responses cannot restore old output. Network/malformed responses and clipboard refusal have explicit failure states.
- The dedicated [Developer Handbook](DEVELOPER_HANDBOOK.md) covers architecture, grammar, IR, generation, safeguards, assistance, debugging, extension workflows, tests, troubleshooting, and engine verification.

## 2. Files modified or added

| Area | Files |
| --- | --- |
| Parsing and bilingual diagnostics | `nirvana/parser.py`, `nirvana/language_pack.py`, `nirvana/packs/en.json`, `nirvana/packs/ro.json` |
| Runtime generation | `nirvana/backends/m2_luau.py`, `nirvana/backends/roblox_runtime.py` |
| Existing browser editor | `nirvana/editor/index.html`, `nirvana/editor/editor.js`, `nirvana/editor/editor.css` |
| Version metadata | `pyproject.toml`, `nirvana/__init__.py` |
| Regression tests | Added `tests/test_stabilization.py`, `tests/fixtures/runtime_v030.luau`; adjusted `tests/test_expansion.py`, `tests/test_intelligence.py` |
| Developer tools | Added `tools/measure_luau.py`, `tools/verify_editor_stabilization.cjs`; updated `tools/verify_luau.py`, `tools/verify_editor.cjs` |
| Corrected examples | Added `examples/coordinate_expressions.nir`, `examples/coordinate_expressions-ro.nir`, and their generated `.luau` files |
| Refreshed generated examples | `examples/interactive_game.luau`, `interactive_game-ro.luau`, `language_tour.luau`, `language_tour-ro.luau`, `language_intelligence.luau`, `language_intelligence-ro.luau` |
| Documentation | Added this report and `docs/DEVELOPER_HANDBOOK.md`; updated `README.md`, `PROGRESS.md`, `docs/EDITOR.md`, `docs/VALIDATION.md`, `docs/LANGUAGE_PACKS.md` |

The two existing runtime tests previously called helpers absent from their Nirvana source. Their source fixtures now explicitly reference creation/property behavior so those helpers are generated; their original safety assertions remain. The four M1 generated files (`hello`, `demo`, `demo-ro`, `casa`) were rebuilt and confirmed byte-identical. `reverse-input.luau` was preserved as a reader fixture. The catalog content needed no change and still passes synchronization.

## 3. Generated Luau sizes

Counts include all runtime code, user statements, source comments, and blank lines. Bytes mean UTF-8 with LF endings, before Windows clipboard newline conversion. `tools/measure_luau.py` reconstructs the old helper policy from a frozen fixture. All six reconstructed reference outputs matched the captured original 0.3.0 outputs byte for byte.

| Representative program | 0.3.0 lines | 0.4.0 lines | 0.3.0 bytes | 0.4.0 bytes |
| --- | ---: | ---: | ---: | ---: |
| `remember height as 10` + `show height` | 133 | 25 | 7,799 | 1,239 |
| Corrected four-line coordinate example | 139 | 95 | 8,186 | 6,442 |
| Create pad + touch event that prints | 189 | 90 | 10,277 | 5,421 |
| Original M1 `hello.nir` | 5 | 5 | 196 | 196 |
| `interactive_game.nir` | 224 | 169 | 11,517 | 9,061 |
| `language_tour.nir` | 309 | 286 | 14,797 | 14,379 |

The coordinate and interactive examples retain creation/rate/live tracking, safe writes, number checks, and other required runtime code. The language tour uses many helpers, so its reduction is smaller. Line count is a generated-size measurement, not a Roblox performance benchmark.

## 4. Regression tests and results

- Baseline before edits: **187 tests passed**.
- Final Python suite: **253 passed, zero failures/skips** on CPython 3.12.14. The 66 new cases comprise 9 coordinate/diagnostic cases, 10 helper-selection cases, 43 replayed original runtime cases, and 4 additional paired runtime/security cases.
- Original and optimized runtime checks cover creation, destruction accounting, property validation, numeric/string/boolean behavior, scopes, loops/exits/actions, creation/rate/live/loop/call limits, touch and TouchEnded, damage/healing, debounce/error recovery, accessory/NPC filtering, ForceFields, respawns, leaving players, and concurrent effects. The new four paired cases additionally cover the corrected coordinates, adversarial strings, division/text-growth errors, and nonfinite/type/integer rejection.
- Each registered helper body is checked against the frozen 0.3.0 source; every registered helper's referenced shared symbols must appear in its dependency closure. Roots, order, deduplication, missing dependencies, and cycles are tested. Source-comment lists match across all delivered generated programs.
- **17 official Luau syntax fixtures passed**, including examples in both languages and 128-part/declaration/nesting boundaries. Both original M1 simulated scenes pass. Runtime cases also compile and execute their generated harnesses through official standalone Luau.
- **68 Edge browser checks passed**: 43 existing editor checks and 25 stabilization checks. The new checks cover full copying despite scrolling/partial selection, actual clipboard contents, confirmation, editing/failure/example/language invalidation, reordered and late responses, network/malformed success handling, bilingual labels, fallback cleanup, clipboard refusal, inert HTML-like text, coordinate correction, and undo. Clipboard reads normalize Windows CRLF to LF for comparison. Fallback/refusal/network/reordering cases are controlled simulations in the real browser; the primary clipboard path uses the real clipboard.
- `tools/build_catalog.py --check` passes. `.tools/editor-qa/editor-v040-copy.png` was visually inspected. Before/after counts and M1 byte comparisons pass.

Two intermediate browser runs exposed a timing race in the original scroll-geometry probe: a scheduled assistance request could supersede its explicit awaited update, leaving the popup temporarily hidden when measured. The probe now waits for visible popup rendering before reading geometry and includes bounds in assertion failures. This changes test synchronization without changing editor popup behavior.

Reproduce with the commands in [Handbook section 9](DEVELOPER_HANDBOOK.md#9-run-tests). No new wheel was built; existing `dist/` packages remain historical 0.3.0/earlier snapshots and do not contain these changes.

## 5. Security review

Reviewed the changed parser/corrections, optional message validation, helper graph/root registration, and browser output/copy state.

| Concern | Result and test evidence |
| --- | --- |
| User strings becoming Luau code | Quoting remains unchanged. Paired runtime tests preserve quotes, backslashes, controls including NUL, Unicode, HTML-like text, and helper-like names as data. User strings do not select helpers. |
| Required checks removed with unused helpers | Whole helper bodies match the frozen originals. Dependency closure, actual execution, all resource budgets, nonfinite numbers, types, integers, division by zero, and text growth are checked. |
| Browser HTML/script injection | Output, server errors, and correction labels use text nodes/`textContent`; copy buffers use `.value`. Real browser tests verify HTML-like text creates no injected elements/code. |
| Suggested corrections changing instructions unexpectedly | Coordinate suggestions preserve original expression text/reference/comment/terminator and insert explicit commas. No automatic repair or evaluation occurs. Tests cover ambiguous choices, malicious malformed expressions, Unicode names, bilingual forms, and undo. |
| Stale result copied as successful | Complete result is associated with source/language/request generation; invalidation clears it. Browser tests cover failures, late responses, and clipboard denial. |

No new exploitable issue was identified in the changed paths during this focused review. This does not establish that the system is secure. Existing potential availability risks remain: the development HTTP server has no authentication, socket timeout, or concurrency quota, so an untrusted local client could tie up threads or consume CPU. Source/request size checks, loopback binding, Origin checks, and fixed asset routing remain intact; generated Luau is never executed there.

Generated budgets protect the tracked operations and invocation/script state. They do not bound all engine workload, the total number of event connections or callbacks over a server lifetime, or repeated unmetered output/waits. The legacy M1 emitter retains its original compile-time-bounded behavior. This task did not replace it with runtime wrappers or attempt a universal sandbox. Future helper/emitter additions must register their dependencies and receive matching safety tests.

## 6. Handbook and troubleshooting

[DEVELOPER_HANDBOOK.md](DEVELOPER_HANDBOOK.md) is the dedicated entry point. It includes all requested architecture/development sections and troubleshooting for the reported coordinate diagnostic, excessive helper output, partial-code copying, and outdated compilation output. It distinguishes compiler bugs, usability problems, setup pitfalls, and unsupported features. Coordinate guidance documents the cause, workaround, implemented fix, and optional-choice behavior. Runtime code versus user instructions is explained separately.

## 7. Remaining limitations

- **0.4.0 Roblox Studio execution is unverified.** Host fixtures and official standalone Luau checks are not engine or multiplayer proof.
- Coordinates with ambiguous multiword expressions still require user-supplied commas; the compiler does not infer and accept their boundaries. Suggestions validate syntax first; semantic validation may reveal another existing source error afterward.
- Complex programs still need substantial safeguard code. Runtime selection does not remove branches, unused action definitions, or checks inside a selected helper.
- Browser clipboard access depends on the browser; refusal is reported. The editor remains a local demo without file/project management. Restart an older running server and refresh the browser to load current code.
- Reverse translation remains M1-only. General Roblox Instances, ProximityPrompt, leaderstats, Luau tables, modules/imports, multi-file projects, and a desktop project explorer remain future work. Existing parser/IR/semantic/backend/event-registry boundaries are preserved for these additions.

## 8. Manual verification

Follow [Handbook section 10](DEVELOPER_HANDBOOK.md#10-verify-generated-programs-in-roblox-studio) in a separate Baseplate place. Required checks:

1. Compile the failing coordinate program in the editor: a comma diagnostic appears, output is empty, and copying is disabled. Accept the correction and compile successfully.
2. Click **Copy Entire Luau**, confirm the copy, replace the whole server Script under ServerScriptService, and Play. Check one anchored Part at **(0, 15, 0)** and clean Output. Repeat Romanian and the existing comma-free literal form.
3. Compile and copy `examples/interactive_game.nir`. After the spawn ForceField expires, verify Health **100 → 80 → 90**, healing after about two seconds, per-player debounce, later contact after cooldown, and no old-character healing after a reset. Test two clients when available. Detailed instructions are in `M2_ROBLOX_STUDIO.md`.
4. Change source or introduce an error in the browser: old code disappears and copying disables. Fix and recompile before copying again. For disk output, use `Get-Content -Raw ... | Set-Clipboard` only after a successful CLI build.

Record the version/language, observed object properties/Health, Output, and single-/multi-client coverage. Do not mark engine verification complete from the automated results above.
