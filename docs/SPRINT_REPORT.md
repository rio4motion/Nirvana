# Nirvana continuation sprint — 2026-10-13

Nirvana remains the existing 0.4.0 language/compiler with a Roblox Luau backend. M3 collections/functions and continuation checkpoints A–F are implemented and stabilized within the explicit subsets below. No compiler/editor replacement, public IR specification, desktop architecture or extra backend was introduced. Historical wheels in `dist` were not rebuilt and do not contain this sprint.

## Starting and ending evidence

The repository was inspected first, including PROJECT_STATE, handbook/language/stabilization/resources, parser/IR/semantics/backend/helper registry, packs, editor and tests. The starting repository had working M3 Instances/prompts/stats but no collections or return-value functions. A pristine source snapshot was copied to `.tools/sprint-baseline` before changes; there is no Git repository here.

| Evidence | Starting live baseline | Ending live result |
| --- | ---: | ---: |
| Full Python unittest suite | 293 passed; 0 failures/errors/skips; 37.131 s | 328 passed; 0 failures/errors/skips; 47.631 s |
| Compiler/editor/API test methods | 186 | 200 |
| Standalone Luau runtime/host methods included in that suite | 107 | 128 |
| Delivered/generated official Luau syntax fixtures | 19 historical; not reused as current proof | 23 passed; both original five-Part host scenes passed |
| Fixed Luau checklist | 9/21 = 42.86% | 15/21 = 71.43% |
| Accepted ending checklist probes | — | 30 syntax-checked and run without simulated warnings; 12 rejected |
| Edge UI checks | 84 historical | 109 passed: 43 original + 16 M3 + 25 stabilization + 25 sprint |
| Generated command catalog | 54 | 74 entries; synchronization passed |
| Complete guide programs | — | 10 compiled |

The 128 runtime methods are already part of 328; do not add them again. Python compiler tests, standalone Luau syntax, simulated Roblox behavior, browser behavior and actual Studio execution are separate evidence. A category score of 1 does not mean every feature in that Luau category is supported. The fixed rubric/results are in [LUAU_COMPATIBILITY.md](LUAU_COMPATIBILITY.md); it was not changed to meet the target. The baseline already exceeded 30%.

The user reports successful original score-button execution in Studio. This agent did not run Studio. No new-feature, real two-client, physics/raycast, rendering or performance result is claimed. [M3_ROBLOX_STUDIO.md](M3_ROBLOX_STUDIO.md) gives exact remaining engine checks.

## Status board

| Checkpoint / capability | Status | Delivered scope |
| --- | --- | --- |
| A — baseline and M3 | Complete | Dense lists/arrays, text-key dictionaries, nested values, mutation/insert/remove/length/snapshot iteration; typed functions/results/local scope/nested calls/32-frame recursion |
| B — gameplay logic | Complete | Existing if/else-if/else and short-circuit precedence preserved/tested; decimal waits and nested bounded after callbacks |
| C — interactions | Complete | Per-player configurable cooldown including zero; hold duration/start/stop/completion; typed property snapshots/restoration |
| D — natural language | Complete | Supported creation/color alternatives, optional articles, quoted names, Romanian keyword diacritic flexibility with identifier/text preservation |
| E — advanced capability | Complete for the deliberately small registry | Parsed math/string/data-type calls, four service references, property reads, Destroy/IsA/GetFullName; no raw code escape |
| F — stabilization and handoff | Complete for automated/repository work | Full suite, syntax, host/browser checks, audit, bilingual examples/catalog, documentation and reproducible state |
| New features in Roblox Studio | Partial / needs verification | User-reported original score-button success; new manual protocol not independently executed |
| DataStores/remotes/modules/desktop/other backends | Not implemented | Future work, no partial UI architecture |

## Exact syntax and examples

The complete bilingual references are [M3_LANGUAGE.md](M3_LANGUAGE.md) and [M4_LANGUAGE.md](M4_LANGUAGE.md). Romanian without diacritics is the recommended style; diacritic keywords remain accepted.

| Intent | English | Romanian |
| --- | --- | --- |
| Empty list | `create a list named Enemies` | `creeaza o lista numita Enemies` |
| Append | `add "Zombie" to Enemies` | `adauga "Zombie" la Enemies` |
| Dictionary write | `set data["Coins"] to 100` | `seteaza data["Coins"] la 100` |
| Iteration opener | `for each enemy in Enemies` | `pentru fiecare enemy in Enemies` |
| Function header | `function double with number n returns number` | `functie double cu numar n returneaza numar` |
| Result and call | `return n * 2`; `remember result as double(5)` | `returneaza n * 2`; `retine result ca double(5)` |
| Scheduling opener | `after 0.5 seconds` | `dupa 0.5 secunde` |
| Zero cooldown | `set interaction cooldown of Door to 0 seconds` | `seteaza pauza interactiunii pentru Door la 0 secunde` |
| Snapshot | `remember saved as color of Door` | `retine saved ca culoarea lui Door` |
| Restore | `color Door saved` | `coloreaza Door saved` |
| Method | `invoke method IsA on Door with "BasePart"` | `apeleaza metoda IsA pe Door cu "BasePart"` |

Use declared variables/objects, close blocks with `end` / `sfarsit`, and define functions before calling. The guides explain complete programs and errors; these table rows are individual syntax examples, not one combined program.

- Original complete [English score button](../examples/interactive_score_button.nir) and [Romanian score button](../examples/interactive_score_button-ro.nir) are preserved. Their `.luau` siblings contain complete freshly generated server programs. Default cooldown stays one second after completion.
- New [English systems example](../examples/systems_sprint.nir) and [Romanian systems example](../examples/systems_sprint-ro.nir) combine collections/functions/conditions/scheduling/hold events/stats/restoration, with equivalent IR. Runtime assertions cover repeated interactions, player separation, joins/leaves/respawn and restoration. Shared appearance remains last-writer behavior.
- New [English interop tour](../examples/interop_tour.nir) and [Romanian interop tour](../examples/interop_tour-ro.nir) exercise approved service/object/method/property/data-type/library calls with equivalent IR.
- The browser exposes the systems example and editable plain-text Luau. Manual edits are explicitly unchecked, copy completely, and clear with stale source/language/example changes. The inspected baseline only had a preview; editing was implemented here to match the reported expectation.

## Architecture and changed files

See [DEVELOPER_HANDBOOK.md section 14](DEVELOPER_HANDBOOK.md#14-continuation-collections-functions-scheduling-and-interop). The existing compiler entrypoint remains unchanged. Additive schemas/IR/validation/emitters keep universal operations separate from Roblox policy and Luau runtime details. Old actions/packs/reference identities and frozen M1/M2 helper bodies remain intact. New helpers participate in the same dependency selector. Source-mapping comments remain.

The exact source/docs/example/tool inventory is [SPRINT_CHANGED_FILES.json](SPRINT_CHANGED_FILES.json), compared with the pristine starting snapshot. Main surfaces:

- New `nirvana/expansion_pack.py`, `expansion_semantics.py`, `interop.py`, `backends/expansion_luau.py`, `backends/collection_runtime.py`.
- Extended `ir.py`, `values.py`, `parser.py`, `references.py`, `instances.py`, `m2_semantics.py`, `m2_pack.py`, `m3_pack.py`, `language_pack.py`, `assistance.py`, `backends/m2_luau.py`, `backends/roblox_runtime.py`, both bundled JSON packs.
- Browser/server assets, generated `data/instructions.json` and `data/sprint_examples.json`.
- New `tests/test_sprint.py` (35 methods); the existing `roblox_m2_host.luau` is extended rather than replaced. Browser stabilization checks now select the output textarea's actual text selection and exclude permanent source/output fields when checking temporary clipboard-buffer removal.
- Coverage rubric/measurement/execution tools; documentation/example synchronization tools; new browser sprint checks; extended syntax validator and catalog builder.
- PROJECT_STATE, README, language/handbook/resource/editor/pack references, M3 manual Studio protocol, current coverage/report and historical-report notice. Original detailed technical references are retained.

Machine-local migration helper `.tools/sprint_packs.py` regenerates bundled additive pack definitions, but is not required at runtime. The authoritative shipped JSON and source/catalog/example builders are in the repository. Four original M1 Luau artifacts byte-match the preserved baseline; all generated artifacts use UTF-8/LF. Old size measurements are unchanged. No source code was committed/pushed or deployed.

## Fixed bugs and reproductions

| Reproduction / symptom | Fix and regression evidence |
| --- | --- |
| New indexed targets could be swallowed by scalar `set`/numeric aliases | Explicit indexed slots and structured Index/CollectionEdit IR; nested/indexed/parity/rejection tests |
| New grammar fields caused diagnostic sample lookups to fail | Schema-derived diagnostic samples; original invalid-line regression remains active |
| `remove item 1 from xs` overlapped broad object-removal synonyms | Explicit collection removal outranks legacy destroy; quoted object references retain their meaning |
| `coloreaza Door rgb 1 2 3` / `coloreaza Door in saved` overlapped a bare stored-color fallback | Explicit RGB and more-specific preposition forms take precedence; full registered-form regression and focused source tests |
| `anchor the ` completion lost quotes around `"Score Button"` | Preserve quote syntax when rendering the remaining reference tokens; Python and actual Edge checks |
| Stored color was absent from `color pad ori` completion | Suggest visible color-typed locals; actual browser and Python assertions |
| Generic `Destroy` before block exit warned while trying to automatically parent the destroyed object | New guarded finalization selected only for programs containing generic Destroy; tests cover normal block, loop break and function return; coverage probe exposed the bug |
| Slow analysis let a typing timer supersede an explicitly awaited identical request | Share the in-flight promise for identical source/caret/language, cancel queued duplicate timer; delayed-route Edge regression and all original checks |
| Declaring `nil` as a variable made its value unreachable once the pack enabled the nil literal | Reserve the pack's declared nil keyword; older packs without that literal retain their previous identifier meaning; explicit compiler/old-pack regression; missing optional expression messages fall back to a normal bilingual diagnostic |

Intermediate logs can contain failures fixed later. Use final logs/results, not an early run. No known failing automated regression remains in the final checkpoint.

## Limits and next priorities

Lists are 1-based/dense; dictionaries use text keys; missing keys error; nil cannot be stored; mutations reject cycles; iteration snapshots are shallow. Functions require typed comma-separated inputs and one result on every path; no spaced names, forward/mutual recursion, first-class/nested functions, multiple returns, defaults or variadics. Functions cannot access an implicit Player; use computations in functions and apply player effects in events or existing actions. Recursion/concurrent callbacks share conservative invocation budgets. Lifetime collection allocations are capped at 4096; see [RESOURCES.md](RESOURCES.md).

Property restoration is not atomic across concurrent users. Cooldown is per player and begins after completion/error, defaults to one, and zero still locks a yielding body. The generic API layer is intentionally allowlisted; no arbitrary engine classes/properties/methods or source execution. Public try/catch, structural annotations, metatables, require/modules, repeat-until and general coroutines remain missing. Reverse translation remains M1-only. No DataStore persistence, RemoteEvents, script-type selection, Explorer, multi-file project architecture, marketplace or other backend is implemented.

Next: execute and record the manual Studio protocol; review Romanian grammar with native users; add capability-driven API entries with dedicated policy/tests; consider structured user errors, repeat-until and module/file identities in separate milestones. Do not spend a future sprint rewriting the compiler to pursue a percentage.

## Reproduce current validation

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py
.\.venv\Scripts\python.exe -X utf8 tools\measure_luau.py
node tools\verify_editor_m3.cjs
node tools\verify_editor_stabilization.cjs
node tools\verify_editor_sprint.cjs
```

Logs: `.tools/sprint-baseline-tests.log`, `sprint-checkpoint-a.log`, `sprint-checkpoint-d.log`, `sprint-checkpoint-e.log`, `sprint-final-tests.log`, `sprint-focused-tests.log`, `sprint-browser-regression.log`, `sprint-browser-stabilization.log`, `sprint-browser-new.log`. Current screenshot: `.tools/editor-qa/editor-sprint.png`. Official toolchain and optional Edge/Playwright live under `.tools` and are not runtime package dependencies. The source version remains 0.4.0; no release package was produced.
