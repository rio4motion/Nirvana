# Nirvana 0.4.0 M3 — A–C working checkpoint

> Historical snapshot: this report describes the earlier M3 A-C checkpoint. Current implementation/evidence is in [SPRINT_REPORT.md](SPRINT_REPORT.md) and [PROJECT_STATE.md](../PROJECT_STATE.md).

Date: 2026-10-13. **This is a partial milestone, not a completed M3 release.** Phases A–C are implemented and stabilized in the source checkout. D/E have no partial implementation. Full-milestone Phase F remains unfinished. No desktop application, deployment, DataStore persistence or new package was produced.

## Status

| Phase / evidence | Status |
| --- | --- |
| A — shared typed Instance registry, properties, parenting, lookup, destruction | Complete |
| B — ProximityPrompt creation/configuration and guarded server events | Complete |
| C — session leaderstats and integrated bilingual score button | Complete in compiler and simulated host |
| Browser assistance, examples, copying and A–C documentation | Complete |
| D — Luau tables/arrays | Not implemented |
| E — parameters/return-value functions | Not implemented; existing actions retained |
| F — full-milestone regression/documentation/stabilization | Partial; A–C checkpoint checks passed |
| Actual Roblox Studio single-/multi-client execution | Partial / needs verification; no execution performed |

## Delivered behavior

Eight closed classes share typed validation: Part, Folder, Model, IntValue, NumberValue, BoolValue, StringValue and ProximityPrompt. Named objects retain stable internal IDs; Part selectors filter out other classes. Lookup is direct-child/exact-name/exact-class in the three supported services or a typed container. Missing/duplicated/wrong-class objects fail with a source-line diagnostic. Parenting checks supported types and runtime ancestor cycles. New allocations use the existing creation/rate/live budgets.

Prompt attachment lowers into existing creation/parent operations. `interact` extends the existing event registry and emits server `Triggered` handling. Context checks cover living Player/character identity, root Part, enabled prompt, Workspace ancestry, server distance, per-player locks, error recovery and delayed invalidation. Connections are deduplicated and bounded; destruction disconnects them.

Leaderstats are session-only IntValue/NumberValue objects under each Player's `leaderstats` Folder. Existing/new players initialize without duplicate/reset behavior. Stat reads create local numeric snapshots; set/increase/decrease/reset operations target only the supplied Player. Respawns retain the Player's score. Departures clean this script's owned stats. Old delayed contexts cannot modify replacements or write through an invalid prompt. There is no DataStore implementation.

Complete sources: `examples/interactive_score_button.nir`, `interactive_score_button-ro.nir`. Complete generated files: corresponding `.luau` files, **265 LF lines** each, **14,648 / 14,647 UTF-8 bytes** respectively. These include all required helpers and source comments. Their English/Romanian IR is equivalent. The browser includes a shorter equivalent-behavior example and preserves the language-basics example.

## Verification performed

| Evidence layer | Result |
| --- | --- |
| Full unittest discovery | **293 passed; 0 failures, 0 errors, 0 skips**, final run 34.150 seconds |
| Compiler/editor/API test methods within that total | 186 |
| Standalone Luau host test methods within that total | 107; included in 293, not additional Python tests |
| New M3 test methods | 40: 18 compiler/grammar/semantics/helper tests, 5 assistance/example tests, 17 Luau host methods |
| Official Luau syntax tool | **19 files passed**: delivered examples plus M1/M2 quantity/nesting boundaries; new host harnesses also syntax-check before execution |
| Original M1 simulated scenes | Both English/Romanian five-Part fixtures passed |
| Original editor browser suite | **43 Edge checks passed** |
| Existing stabilization browser suite | **25 Edge checks passed** |
| New M3 browser suite | **16 Edge checks passed**; **84 total**, zero browser failures |
| Catalog | 54 entries; `tools/build_catalog.py --check` passed |
| Documented syntax table | 24 English/Romanian instruction rows recognized with matching operation kinds |
| Compatibility / measurements | All four original M1 delivered outputs byte-match the captured baseline; historical representative measurements retained |
| Actual Roblox Studio | **Not executed. No engine/multiplayer performance claim.** |

Runtime coverage includes repeated interactions, separate players, existing/new players, departures/rejoins, respawns, delayed/destroyed/disabled/distant contexts, whole/fractional numeric rules, resets and reads, type/range rejection, duplicate initialization/connections, connection capacity/cleanup, creation/loop/action budgets and dependency closure. The original M1/M2/0.3.0/0.4.0 regressions and frozen helper replays remain active. Standalone Luau runs with simulated Roblox APIs; the extended host is not Roblox Studio.

Browser coverage includes bilingual example selection/compilation, actual whole-program clipboard contents, selector/edit invalidation, late example-response rejection, typed property/value/stat suggestions, class correction, property highlights, narrow layout and JavaScript errors. The original stale/failing/reordered compilation, fallback/clipboard refusal, correction/undo and inert-string checks pass. `.tools/editor-qa/editor-m3-score.png` was visually inspected.

Logs: `.tools/m3-all-tests.log`, `.tools/m3-browser-tests.log`, `.tools/m3-browser-stabilization.log`. Phase A passed 263 tests; Phase B passed 272. Final totals supersede intermediate failing logs.

## Reproducible issues fixed during implementation

| Reproduction | Cause and fix | Regression evidence |
| --- | --- | --- |
| `fly house` after adding a grammar field named key | Diagnostic sample formatting assumed a fixed field list and raised KeyError instead of NirvanaError | Schema-derived fallback arguments; M3 invalid-line test and existing CLI failure tests |
| `assist('create')` after adding leaderboard creation | Alphabetical completion placed a leaderboard before the original Part default | Existing object-creation default retains priority; original partial-statement tests |
| A Folder created before `part number 1` | General object lists must not shift historical Part numbering | Shared Part-form classification plus typed filtering; compiler/editor tests |
| `change p property keyboardkeycode to ß` | Uppercasing can turn one Unicode character into two (`SS`), which is not a supported enum key | Require one character after uppercasing; prompt key regression |
| Prompt-triggered wait, then disable/destroy/reset before a player effect | Character validation alone does not establish prompt-source availability | Recheck prompt context for stat operations and prompt-caused damage/healing; delayed lifecycle tests |
| Rebuilding delivered files with native Windows text-newline translation | LF examples acquired CRLF bytes despite unchanged program text | Final examples written as UTF-8/LF; four original files rechecked byte-for-byte and official syntax rerun |

Broad existing arithmetic/reference grammar conflicts informed the documented wording: `attach` rather than `add`, `create instance` rather than an ambiguous generic creation phrase, and `increase player stat` rather than adding a second broad `increase` pattern. Conflicting tentative forms were not shipped or advertised. [M3_LANGUAGE.md](M3_LANGUAGE.md) lists the accepted forms and alternatives.

## Changed files

| Area | Added / changed |
| --- | --- |
| Closed class model and schemas | Added `nirvana/instances.py`, `nirvana/m3_pack.py`; changed `m2_pack.py`, `language_pack.py` |
| IR, validation and references | `nirvana/ir.py`, `m2_semantics.py`, `references.py`, `parser.py` |
| Luau runtime/generation | Added `nirvana/backends/m3_runtime.py`; changed `m2_luau.py`, `roblox_runtime.py` |
| Language definitions/catalog | `nirvana/packs/en.json`, `ro.json`, `nirvana/data/instructions.json`, `tools/build_catalog.py` |
| Assistance/browser | `nirvana/assistance.py`, `contextual.py`, `editor_server.py`, `editor/index.html`, `editor/editor.js` |
| Tests/tools | Added `tests/test_m3.py`, `tools/verify_editor_m3.cjs`; extended `tests/fixtures/roblox_m2_host.luau`, `tools/verify_luau.py` |
| Integrated program | Added bilingual `.nir` and complete `.luau` score-button files |
| Documentation/checkpoint | Added this report, `M3_LANGUAGE.md`, `M3_ROBLOX_STUDIO.md`, `PROJECT_STATE.md`; updated handbook, language/resources/editor/pack guides, historical report banner and README |

`compiler.py`, the expression parser, original action system, original flat backend and frozen runtime bodies did not need rewriting. Existing generated examples were verified; unchanged outputs retain their content. The local `.tools/implement_m3_packs.py` is an implementation migration helper, not a runtime dependency. Historical packages in `dist/` remain older snapshots and do not contain M3.

## Remaining work and limitations

- **D/E are not implemented.** No table/index/iteration syntax or return-value function syntax is accepted or documented as working. Existing actions still accept zero/one numeric parameter, have no return and cannot recurse.
- Complete Studio verification using [M3_ROBLOX_STUDIO.md](M3_ROBLOX_STUDIO.md), including actual player-list rendering, two-client isolation, joins/leaves and resets. The expected observations are instructions, not results.
- Prompt parents are Parts only; letters A–Z are the key subset; hold 0–60 seconds and distance 0–100 are compiler policy. Hold/line-of-sight properties use normal engine behavior; no independent hold-duration proof or server raycast is claimed.
- Lookup is direct-child only and exact class/name. No arbitrary class/property/service access, recursive lookup or wait-for-object is implemented.
- Stat names are exact/case-sensitive and definitions must precede uses. No explicit arbitrary-player selector, persistence, client script/module support or desktop project model exists.
- New connection capacity is fixed at 256. Existing named resource profiles are preserved; `live_parts` counts all newly supported owned Instances despite its historical name.
- Budget errors can leave partial initialization with an explicit diagnostic. They do not raise limits or retry indefinitely. Independently copied/restarted scripts do not share quotas.

Exact continuation steps are recorded in [PROJECT_STATE.md](../PROJECT_STATE.md). Do Phase D before E, then complete whole-milestone Phase F. No unfinished phase is marked complete.
