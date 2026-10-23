# Nirvana 0.4.0 — overnight stability checkpoint

Updated 2026-10-17. Workspace: `E:\Nirvana`. Use the current source checkout;
historical wheels remain unchanged. A local Git repository was created on
2026-10-23 (branch `main`, no remote); earlier sections predate it.

## Collection-reads design checkpoint — 2026-10-24 (current)

Design only, on branch `design/collection-reads`, which starts from
`tooling/check-runner`. [docs/COLLECTION_READS_PROPOSAL.md](docs/COLLECTION_READS_PROPOSAL.md)
proposes natural reads in English and Romanian:

- `item 2 of rewards` / `elementul 2 din rewards`;
- `the first item of rewards` and `the last item of rewards` /
  `primul element din rewards` and `ultimul element din rewards`;
- `the Bonus entry in settings` / `intrarea Bonus din settings`.

Each lowers to the existing `ir.Index`. The proposal covers grammar conflicts,
which were checked by running the current parser's split step on hypothetical
lines, plus draft diagnostics, compatibility and a test plan. **Nothing is
implemented, and it awaits owner approval of decisions D1–D9.** Romanian
wording awaits native review. No pack, parser, compiler, IR, backend, example,
test or tool file changed; the counts below still hold.

## Check runner checkpoint — 2026-10-23

Task #4 is done, on branch `tooling/check-runner`. `tools/run_checks.py` runs
every automated check in order and prints one summary; `--browser` adds the six
Edge suites, one at a time. Logs go to `.tools/checks/<timestamp>/`, and the exit
code is non-zero if any check fails. It is development tooling only: the compiler,
parser, IR, backends, packs, examples, existing tests and existing tools are
unchanged.

Verified with `tools\run_checks.py --browser` (12/12 checks passed, exit 0):

| Check | Result |
| --- | --- |
| Python suite | **427 passed** (418 existing + 9 new runner tests), 0 failures/errors/skips |
| Official Luau | **29 fixtures** passed |
| Coverage probes | **30 accepted / 12 rejected** |
| Catalog | in sync, **83 entries** |
| Bilingual examples | EN/RO IR parity passed |
| Guide programs | **13 compiled** |
| Edge | **173 distinct checks** (clarity 43 + 13, m3 16, stabilization 25, sprint 25, calls 18, overnight 33) |

The clarity and m3 scripts each rerun the original 43-check editor suite. The
runner counts that suite once, as earlier reports did. None of this verifies
Roblox Studio. Next: [NEXT_STEPS.md](NEXT_STEPS.md).

## Handoff re-verification — 2026-10-23 (historical)

Documentation only; no source, pack, example, test or tool file changed. All 40
files listed in `docs/OVERNIGHT_CHANGED_FILES.json` still match their recorded
SHA-256. Re-run: **418 tests passed** (85.2 s), **29 official Luau fixtures**,
30 accepted / 12 rejected probes, catalog sync (83 entries), EN/RO example parity
and 13 guide programs. Browser checks were not re-run (they take over the
clipboard); 173 Edge checks remain the 2026-10-17 result. Added
[AGENTS.md](AGENTS.md) for coding assistants. [NEXT_STEPS.md](NEXT_STEPS.md) now
names one implementation task (a single check runner); Studio acceptance is kept
as a separate owner gate. The checkpoint below is otherwise still current.

## Current checkpoint

- Approved Syntax #3 is implemented: `run the function called doubleNumber with 5
  and save the answer as doubledValue`. This is one source line and lowers to the
  existing Remember/Invoke IR. Zero inputs and comma-separated multiple inputs work.
- Romanian `executa functia numita ... [cu ...] si salveaza raspunsul ca ...` accepts
  both diacritic spellings and no diacritics without translating identifiers/text.
- Saving declares a local, with existing types/scopes/duplicate rules and one call.
  A declared nil-result function reports that it has no answer; explicit compact
  nil storage stays supported. A generic `value` result may still be nil at runtime.
  There is no persistence or reassignment extension.
- Six reproduced bugs fixed: nil values silently truncating lists; counted-loop
  start expressions running twice; Tab accepting autocomplete; variable corrections
  targeting quoted text/command words; hidden hint details; function suggestions
  changing spelling and offering incompatible results. See the bug log for evidence.
- Tab indents with the configured width (four spaces by default); Shift+Tab dedents
  current/selected lines. Enter and mouse completion remain available, with undo.
- Final validation: **418 tests passed**, 0 failures/errors/skips; **29 official
  Luau fixtures** and **173 Edge checks** passed; 13 guide programs compiled.
  The starting baseline was
  **388 tests / 27 official Luau fixtures / 140 Edge checks**. The fixed Luau
  checklist is still **15/21 (71.43%)**, with 30 accepted / 12 rejected probes.
- Original `.nir` examples, frozen fixtures, NIR, legacy
  runtime helper registry and fixed coverage rubric are preserved. Four generated
  collection-using examples were refreshed for the constructor fix; two bilingual
  answer examples and generated siblings were added. One original completion test
  now expects declared `doubleNumber` casing, correcting OVN-006. All tests remain.
  No release/package was built.
- Actual Roblox Studio, multiplayer and lifecycle acceptance remain outstanding.
  Standalone Luau, simulated APIs and browser checks are separate evidence layers.
- Read [overnight report](docs/OVERNIGHT_STABILITY_SPRINT.md),
  [bug log](docs/OVERNIGHT_BUG_LOG.md), [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md)
  and [NEXT_STEPS.md](NEXT_STEPS.md). No optional syntax alternatives were added.
- Recovery: `.tools/overnight-baseline` (153 original project files) and
  `.tools/overnight-baseline-hashes.json`. Logs use `.tools/overnight-*`.

## Previous natural function calls checkpoint (historical)

Updated 2026-10-16. Workspace: `E:\Nirvana`. Continue from the current source; no
Git repository, rebuilt wheel, deployment, desktop executable or Studio plugin.

### Verified at that checkpoint

- Clarity sprint 2 is complete for statement calls: `run the function called f`,
  `run the function called f with "Alex", 10`, and Romanian
  `executa functia numita f [cu ...]`, including diacritic keywords.
- Standalone compact calls such as `f()` are now accepted, explicitly approved
  after verifying that the previous baseline rejected bare call statements.
  Existing expression calls, all declaration styles and actions are preserved.
- Calls lower to existing Evaluate/Invoke, execute once, and discard the result
  without automatic output. NIR/backend/runtime helper bodies remain unchanged.
  Whole-call expression parsing retains aggregate token/depth and input limits.
- **388 tests passed**, 0 failures/errors/skips; **27 official Luau fixtures** and
  **140 Edge checks** passed. Catalog/examples/docs checks passed. The measured
  fixed checklist remains **15/21 = 71.43%**, with 30 accepted / 12 rejected probes.
- Every pre-existing example, test/fixture and coverage-checklist file is unchanged.
  New English/Romanian examples: `examples/natural_calls.nir` and `-ro.nir`, with
  generated Luau siblings. No wheel/executable/plugin/deployment was produced.
- Actual new-feature Roblox Studio/multiplayer/lifecycle verification is still
  outstanding; host/compiler/browser evidence is not engine proof.
- Read [CLARITY_SPRINT_2.md](docs/CLARITY_SPRINT_2.md),
  [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md) and [NEXT_STEPS.md](NEXT_STEPS.md).
  Exact next task: design/review one natural sentence for saving an existing
  function result into a newly declared variable; implementation is not approved.
- Before-edit snapshot: `.tools/calls-baseline`; hashes:
  `.tools/calls-baseline-hashes.json`; final log: `.tools/calls-final-tests.log`.

## Previous clarity checkpoint — sprint 1 (historical)

- Added descriptive and instruction-style function declarations in English and
  Romanian, including typed inputs, zero inputs, explicit results and no-result
  shorthand. No-result natural headers use the existing nil function type with
  implicit `return nil` only on fallthrough; actions remain distinct.
- Added one further construct: natural dictionary entry assignment with exact
  literal keys. Indexed syntax stays supported. Quote keys with spaces or overlaps.
- Added precise header diagnostics and shared compiler/editor input parsing.
- NIR, backend/helper bodies, safety limits and original examples are unchanged.
- Read [CLARITY_SPRINT.md](docs/CLARITY_SPRINT.md) for the A/B/C inventory and exact
  evidence, [NIRVANA_FEATURE_TRACKER.md](docs/NIRVANA_FEATURE_TRACKER.md) for actual
  versus planned features, and [NEXT_STEPS.md](NEXT_STEPS.md) for the single next
  development task: design/review one deterministic natural function-call syntax.
- Actual Roblox Studio acceptance remains outstanding; compiler/standalone Luau,
  simulated host and browser checks do not establish engine verification.
- Final validation: **358 tests passed**, **25 official Luau fixtures passed**,
  **122 Edge checks passed**, **30 accepted / 12 rejected unchanged coverage probes**,
  catalog/example synchronization passed, **11 complete guide programs compiled**.
  All original examples, NIR/backend/helper code and frozen fixtures byte-identical.
- Before-edit snapshot: `.tools/clarity-baseline`; original file hashes:
  `.tools/clarity-baseline-hashes.json`. Detailed final validation is recorded in
  the clarity report. Historical wheels still contain earlier code.

## Previous checkpoint — 2026-10-13 (historical)

Updated 2026-10-13. Workspace: `E:\Nirvana`. This is an additive continuation of the existing compiler/editor, not a new project. No Git repository is present. Historical wheels in dist were not rebuilt; run the current source. No deployment, extra backend or desktop application was created.

## Read first

1. `docs/SPRINT_REPORT.md`: current evidence, exact status board, bug reproductions and limits.
2. `docs/M3_LANGUAGE.md`: Instances, leaderstats, collections and typed functions.
3. `docs/M4_LANGUAGE.md`: conditions, waits/delays, hold/cooldown events, property snapshots, natural forms and the small API registry.
4. `docs/DEVELOPER_HANDBOOK.md`, especially sections 13-14; `docs/RESOURCES.md`, `docs/EDITOR.md`, `docs/LANGUAGE_PACKS.md`.
5. `docs/LUAU_COMPATIBILITY.md`: fixed rubric, starting/ending JSON and separate Roblox audit.

Earlier `STABILIZATION_REPORT.md` and `M3_STABILIZATION_REPORT.md` are historical technical evidence. Do not mistake their unfinished-feature lists or test totals for the current source.

## Status board

| Checkpoint | Status |
| --- | --- |
| A: baseline, collections and functions | Complete |
| B: conditions/logic verification, waiting and scheduling | Complete |
| C: cooldown/hold events/property snapshots | Complete |
| D: natural variants/articles/quoted names/Romanian flexibility | Complete |
| E: small structured typed API registry | Complete for the documented subset |
| F: automated stabilization, audit, examples and documentation | Complete |
| New features in actual Roblox Studio | Partial / needs verification |
| DataStores, remotes, modules/multi-file, desktop, other backends, marketplace | Not implemented |

## Verified current checkpoint

- Full live unittest suite: **328 passed, 0 failures/errors/skips**, 47.631 seconds. Includes 200 compiler/editor/API methods and 128 standalone Luau runtime/host methods; do not count host methods twice.
- Live starting baseline: 293 passed, zero failures/errors/skips. Before-edit source snapshot: `.tools/sprint-baseline`. Checkpoint A: 303 passed; D: 315 passed; E: 322 passed. Intermediate failing logs were fixed before the final result.
- Official Luau syntax: **23 fixtures passed**; both original five-Part simulated scenes passed. The complete original score-button and four new bilingual generated examples are fresh.
- Fixed language checklist: **42.86% -> 71.43%**, 9/21 -> 15/21. The baseline already exceeded the target. This measures the fixed checklist, not every possible Luau feature. All 30 accepted ending probes additionally pass syntax/simulated execution; 12 unsupported probes are rejected.
- Edge: **109 checks passed** (43 original + 16 M3 + 25 stabilization + 25 sprint). Complete/edited Luau copying, stale results, corrections, nested examples and slow identical-assistance requests are covered.
- Catalog: **74 entries**, synchronization passed. Bilingual browser example synchronization/IR parity passed. Ten complete guide programs compile.
- Four original M1 Luau files byte-match `.tools/v040-baseline/examples`. Generated examples are UTF-8/LF; historical size measurements remain unchanged. Current screenshot `.tools/editor-qa/editor-sprint.png` was visually inspected.
- Studio: user reports the original score button worked. This agent did not run Studio; new-feature/two-client/manual protocol is unverified. Do not convert simulation/browser evidence into an engine result.

Logs: `.tools/sprint-final-tests.log`, `sprint-focused-tests.log`, `sprint-browser-regression.log`, `sprint-browser-stabilization.log`, `sprint-browser-new.log`. Current changed-file inventory is `docs/SPRINT_CHANGED_FILES.json`.

## Implemented behavior and architecture

Preserved pipeline: packs -> parser -> existing IR -> semantic validator -> Luau backend/helper graph. Existing actions/calls, reference IDs, Part ordinals, default parenting, guard profiles and source comments remain. Frozen M1/M2 helper bodies are unchanged.

- `expansion_pack.py` schemas feed the existing pack loader; both JSON packs contain declarative forms/diagnostics/guides. `expansion_semantics.py` extends the lexical walker; `values.py` parses brackets, calls, property expressions and typed values.
- `ir.py` adds collections/index/length/edits/iteration, Function/Invoke/Return, Delay, property snapshots, prompt cooldown and ObjectRef/Native/Method/PropertyAccess/Evaluate. It remains the same internal representation, without a new public spec.
- `backends/expansion_luau.py` and `collection_runtime.py` extend existing emitters/helper selection. General programming operations remain distinct from Roblox registry policy and Luau runtime details.
- `interop.py` allows typed math/string/data-type calls, four service references, registered reads and Destroy/IsA/GetFullName. No raw source insertion or arbitrary API access. Generic destruction skips automatic parenting at normal/loop/function exits using a helper selected only for affected programs.
- Prompts reuse existing events with Triggered and hold signals. Per-player completion cooldown defaults to one second after the body; explicit zero releases immediately after completion/error, while a yielding body remains locked. Hold event locks are independent. Player effects revalidate after waits/delays.
- Collections are dense 1-based lists or text-key dictionaries; values/nesting may be heterogeneous; missing keys/error types do not coerce. Reference aliases share tables. Iteration snapshots are shallow; no nil entries/cycles. 256 entries, 128 invocation allocations/snapshots, 4096 lifetime user tables.
- Typed functions require one result on every path. Direct recursion max32 and shared call/operation budgets; no forward/mutual/nested/first-class functions or multiple returns. Functions have no implicit Player; existing player-dependent actions remain usable in events. Local declarations retain the 32-slot total bound.
- Delays inherit causal invocation budgets/context (128 schedules/invocation, 256 pending/script). They capture locals, execute asynchronously, and cannot return/break from an enclosing function/loop. Concurrent calls conservatively share depth/budgets.
- Romanian keywords accept no diacritics or diacritics, but identifiers/quoted strings retain accents. Optional article handling is scoped to references, after exact name lookup. Explicit grammar wins only in documented overlaps; other ambiguity is rejected.
- Browser systems example is packaged JSON generated from reviewed `.nir` sources. Luau is now editable plain text; manual drafts are unchecked, copied completely and cleared on stale source/language/example changes. The inspected baseline had only a preview. Identical pending assistance requests share a promise; request/caret/source/language protections remain.

## Complete examples

- `examples/interactive_score_button.nir`, `interactive_score_button-ro.nir`: original complete score button, preserved.
- `examples/systems_sprint.nir`, `systems_sprint-ro.nir`: functions, nested collections, conditions, hold events, per-player scores and delayed color/material restoration; identical IR and simulated repeated/multiplayer/lifecycle assertions.
- `examples/interop_tour.nir`, `interop_tour-ro.nir`: structured service/object/property/method/library/data-type access.

Each source has a complete fresh `.luau` sibling. The browser selector includes the systems example. Restoration is last-writer behavior on a shared Part, not a transaction; no global interaction lock or persistence is implied.

## Reproduce checks

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py
.\.venv\Scripts\python.exe -X utf8 tools\measure_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\measure_luau.py
node tools\verify_editor_m3.cjs
node tools\verify_editor_stabilization.cjs
node tools\verify_editor_sprint.cjs
```

Browser tools own temporary servers and share the clipboard; run them sequentially. Official Luau binaries and optional Playwright/Edge live under `.tools`, not runtime dependencies. Catalog and browser example builders are checked-in tools. `.tools/sprint_packs.py` is a local idempotent migration helper; authoritative bundled JSON needs no migration at runtime. Rebuild changed examples in their language with UTF-8/LF; never regenerate the hand-written `reverse-input.luau` fixture.

## Known limits and exact next steps

No known failing automated regression remains. Studio engine verification is the outstanding acceptance dependency. Public try/catch/raise, structural Luau annotations, repeat-until, metatables, first-class functions, multiple returns, modules/files, general coroutines, arbitrary Roblox classes/APIs, client/server remotes and DataStore persistence remain absent. Reverse translation is still M1-only. The small API registry and fixed collection/scheduling limits are intentional, documented subsets; future human-language expression orders may need explicit versioned pack extensions. No community marketplace is implemented.

1. Run and record `docs/M3_ROBLOX_STUDIO.md`, including new systems/interop examples, hold cancellation/completion, cooldown0/3, real two-client isolation, joins/leaves/respawns and restoration overlap. Preserve the distinction from the user's original score-button report.
2. Review Romanian forms with native users; preserve exact identifiers and quote/range behavior. Do not globally replace words.
3. Add useful APIs via explicit signatures/policies/runtime budgets/rejection tests; do not introduce raw Luau escapes.
4. Plan error handling/repeat-until and eventual module/file identities as separate bounded milestones, retaining the existing architecture. Do not create a desktop Explorer/script-type facade until its milestone.
5. If a release is requested, rebuild/test a fresh wheel and clearly distinguish it from old dist artifacts. No package claim is made for this sprint.
