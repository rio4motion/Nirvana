# Nirvana overnight stability and clarity sprint

Date: 2026-10-17. Repository: `E:\Nirvana`. Primary backend: Roblox Luau.
The owner's overnight instruction explicitly approved Syntax #3, superseding the
earlier design-only handoff. Work extended the existing packs/parser/validator/
editor/backend pipeline. No architecture replacement or release was attempted.

## A. Starting baseline

Before source edits, read PROJECT_STATE, NEXT_STEPS, the feature tracker and
CLARITY_SPRINT_2, then inspect parser, expression grammar, typed functions/scopes,
Luau generation/helpers, editor/API, tests and example validation tools.

There is no Git repository (`git status` reports that fact). A snapshot of 153
original source/document/example/test/tool files and SHA-256 manifest was created
at `.tools/overnight-baseline` and `.tools/overnight-baseline-hashes.json` before
editing. Existing `.tools`, virtual environment, historical build/dist, caches and
egg-info were left outside that source snapshot. No reset, cleanup or package
rebuild was performed.

| Evidence layer | Verified starting result |
| --- | --- |
| Automated Python suite | 388 passed, 0 failures/errors/skips, 67.213 seconds |
| Official Luau syntax | 27 fixtures passed, including quantity/nesting boundaries |
| Simulated original scenes | Both original five-Part scene fixtures passed |
| Edge browser | 140 distinct existing checks passed: 43 original + 16 M3 + 25 stabilization + 25 sprint + 13 clarity + 18 calls |
| Fixed coverage rubric | Existing 15/21 (71.43%); remeasured later without changing rubric or probes |

The original browser script initially lacked its required running server and
reported connection refused. It passed with a test-owned loopback server; the
other scripts own their servers. This was harness setup, not a compiler defect.
Baseline logs: `.tools/overnight-baseline-tests.log`, `-luau.log`, and
`overnight-baseline-editor*.log`. Existing browser assertions reproduced Tab
acceptance before the keyboard fix.

## B. Syntax #3

Implemented English:

```nirvana
create a function called doubleNumber that takes a number called value and gives back a number
    return value * 2
end

run the function called doubleNumber with 5 and save the answer as doubledValue
show doubledValue
```

Verified output in official standalone Luau with the controlled host: exactly
`10`, with no additional automatic output or warnings. Delivered examples:
[English](../examples/natural_answers.nir),
[Romanian](../examples/natural_answers-ro.nir), and their fresh `.luau` siblings.

| Case | Accepted form after the function is declared |
| --- | --- |
| Zero inputs | `run the function called answer and save the answer as result` |
| One input | `run the function called doubleNumber with 5 and save the answer as doubledValue` |
| Multiple inputs | `run the function called addNumbers with 2, 3 and save the answer as total` |
| Romanian | `executa functia numita doubleNumber cu 5 si salveaza raspunsul ca doubledValue` |
| Romanian with diacritics | `execută funcția numită doubleNumber cu 5 și salvează răspunsul ca doubledValue` |

For functions with an answer, this lowers to the same existing Remember/Invoke IR
as `remember doubledValue as doubleNumber(5)`. Evaluation occurs once in written
argument order. Existing result types, aliasing of returned collections, lexical
scope, direct recursion depth 32, call/operation budgets and invocation guards are
preserved. It declares a new local; same-scope duplicates remain errors and inner
scope shadowing follows existing rules. It is not reassignment or persistence.

The exact literal answer suffix wins over the older statement call's open input
slot. Pack overlap validation permits only the identical call template extended by
a literal suffix and final answer-name slot; other overlapping base rules still
fail. No global word removal or Boolean splitting was introduced. Both compiler
and editor locate the clause outside quotes and nested delimiters. Ordinary
`true and save`, with a Boolean variable named `save`, still works. Inputs retain
comma boundaries, nested calls, strings, identifiers, collection literals and the
existing greedy `a list of` behavior. No guessed comma-boundary repair is accepted.

Missing function/answer names, missing inputs, malformed/incomplete clauses,
invalid names, unknown functions, extra/missing inputs and incorrect types receive
specific diagnostics. Function spelling corrections preserve the remainder of the
sentence and are checked against the actual call parser. The editor recovers typed
saved-result symbols and stops input suggestions at the answer clause.

Declared `nil` functions intentionally reject this new answer-saving sentence with
a clear "no answer" diagnostic. Plain calls and explicit `remember result as f()`
retain their old nil semantics. A generic `value` result may contain nil at runtime;
this sprint does not narrow that type or claim a non-nil guarantee. Use an explicit
non-nil result signature when required. This is a documented limitation, not an
invented return value or a new runtime/storage system.

## C–D. Bugs discovered and fixed

Six existing defects: **0 Critical, 2 High, 4 Medium**. All are repaired with
reproductions and regression checks. The concise
[bug log](OVERNIGHT_BUG_LOG.md) contains IDs, exact cases, causes, status and limits.

| ID | Severity | Change and reason |
| --- | --- | --- |
| OVN-001 | High | Preserve generic list slots with `table.pack` and validate every slot; nil can no longer silently truncate a list. |
| OVN-002 | High | Save a nontrivial counting-loop start in one local; user function side effects no longer occur twice. |
| OVN-003 | Medium | Handle Tab/Shift+Tab indentation before popup completion; keep Enter/mouse acceptance and undo. |
| OVN-004 | Medium | Locate unknown variables using expression tokens and the existing lexer; preserve literal text/comments, correct casing/exponent/command spans, and honor compiler spans. |
| OVN-005 | Medium | Show detailed incomplete-statement hints in the existing popup instead of hiding the explanation. |
| OVN-006 | Medium | Preserve declared function spelling in expression suggestions and omit known incompatible return types. |

Initial failing reproductions are retained under `.tools/overnight-*-before*.log`.
New feature test drafts exposed a Romanian header wording mistake, corrected to
the already supported `și returnează` form. An intermediate 407-test run exposed
a canonical-form lookup error for the new with-input template; registering both
canonical capture forms with the narrow precedence rule fixed it without weakening
the existing test. A full regression also exposed an old
test expecting buggy lowercased `doublenumber(`; its expectation now checks the
declared `doubleNumber(` spelling, justified by OVN-006. The test was retained.
Browser completion assertions changed from Tab to Enter to match the owner's
explicit keyboard requirement; their source-edit, suffix, quote and undo assertions
remain. No failing test was deleted, skipped or weakened to obtain a pass.

## E. Remaining issues and evidence limits

- No known failing automated regression remains after final verification. Actual Roblox Studio execution,
  engine events, multiplayer and lifecycle acceptance were not run in this sprint.
- Generic `value` results can still be nil. Typed functions should declare their
  intended result when absence is inappropriate. Existing nil storage remains.
- The local browser demonstration still has no file/draft persistence. Refresh
  loads its demonstration example; save a `.nir` file before refreshing. Asset
  responses retain `Cache-Control: no-store`; no stale-cache workaround was added.
- Diagnostics still report the first compiler error. Unknown-variable ranges were
  repaired; other categories retain existing fallbacks where no explicit span is
  available. Autocomplete remains conservative; compilation is authoritative.
- Existing shared-object restoration is documented last-writer behavior. Delayed
  callbacks retain causal budgets/context; the sprint does not add transactions or
  a global interaction lock.
- No native beginner study or Romanian speaker acceptance study was conducted.

## F. Readability review, separate from fixes

No optional natural-syntax alternative was implemented beyond approved Syntax #3.

| Construct | Category and decision |
| --- | --- |
| Existing variable/output/empty collection creation/core Part/event commands | A or narrow B: keep established readable forms. |
| Existing arithmetic/comparisons and literal dictionary-entry assignment | A/B for simple uses; preserve semantics and existing synonyms, without speculative connectors. |
| Nested literals, function expressions and generic Roblox API vocabulary | C where technical notation is central; retain the existing bounded grammar. |
| Proposed `create a list called rewards containing 2, 3, and 5` | C: comma/Boolean-and ownership, zero/nested inputs and quoted data need an explicit grammar decision. Proposal only. |
| Proposed `show the first item in rewards` | C: ordinals, 1-based indexes, variable/nested collection boundaries and invalid-index messages need owner review. Proposal only. |

Simple/Intermediate Live Explain, connector lines and Enter/block autoindent are
separate planned editor work. No implementation or approval is implied by this review.

## G. Regression evidence

The complete final checks passed. Host, compiler and browser evidence remain
separate from real Studio execution.

| Check | Final result / log |
| --- | --- |
| Complete Python suite | **418 passed**, 0 failures/errors/skips, **62.403 seconds**; `.tools/overnight-final-tests.log` |
| Focused answer syntax | 22 methods passed, including 5 official Luau/host methods; `.tools/overnight-answer-tests.log` |
| Focused stability regressions | 8 methods passed; `.tools/overnight-bugs-tests.log` |
| Official Luau syntax/examples | 29 fixtures passed; rerun recorded in `.tools/overnight-validation.log` |
| Fixed compatibility probes | 30 accepted syntax-checked/simulated without warnings; 12 rejected |
| Fixed checklist measurement | 15/21 = 71.43%, unchanged; `.tools/overnight-coverage.json` |
| Edge browser | **173 distinct checks passed**, 0 failures: 43 original + 16 M3 + 25 stabilization + 25 sprint + 13 clarity + 18 calls + 33 overnight; `.tools/overnight-browser*.log` |
| Catalog | 83 entries, synchronized with packs; all catalog samples compile in regression |
| Bilingual bundled examples | Source synchronization and IR parity passed |
| Complete guide programs | **13 compiled**; `.tools/overnight-validation.log` |

Coverage includes existing English/Romanian syntax, natural and compact function
declarations/calls, answer saving, nested calls/collections, Boolean conjunction,
scopes/duplicates/shadowing, recursion/call budgets, events/delays, arithmetic,
invalid values, original Roblox operations and generated Luau. Constructor tests
cover generic nil in four list positions and preserve false. Count tests assert
one evaluation and order with observable side effects. Browser checks exercise
keyboard input, configured indentation, selected nested blocks, undo, caret/range
behavior, correction and error clearing, both languages, full clipboard output,
refresh and JavaScript errors.

Bounded property testing: seed **20261017**, **32** generated arithmetic expressions
compared through compact and natural capture IR. Those programs are compiled only.
Runtime cases run solely through the existing bounded official-Luau/test-host
mechanism; no arbitrary generated source is executed outside that mechanism.

Reproduce from the repository (browser scripts sequentially; clipboard is shared):

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py
.\.venv\Scripts\python.exe -X utf8 tools\measure_coverage.py --out .tools\overnight-coverage.json
node tools\verify_editor_clarity.cjs
node tools\verify_editor_m3.cjs
node tools\verify_editor_stabilization.cjs
node tools\verify_editor_sprint.cjs
node tools\verify_editor_calls.cjs
node tools\verify_editor_overnight.cjs
```

`verify_editor_clarity.cjs` runs the original 43 checks on its owned server before
its 13 focused checks. Do not count that original suite twice.

## H. Backward compatibility

Original `.nir` examples, frozen runtime/host fixtures, hand-written
`reverse-input.luau`, NIR definitions, legacy `roblox_runtime.py` helper bodies and
fixed coverage checklist are checked against the before-edit hashes. Existing
Python tests are retained; only the justified function-casing expectation changed.
Four generated `.luau` examples containing the repaired collection constructor
were refreshed: `natural_functions` / `-ro`, `systems_sprint` / `-ro`. Original
source examples and unchanged generated examples stay byte-identical.

Final hash review checked 32 protected files with zero changes, including all
pre-existing `.nir` examples, fixtures, NIR/expression grammar, the legacy validator
and runtime helper registry, package metadata and the fixed coverage rubric. Both
language packs retain every prior rule, vocabulary entry, diagnostic and metadata
entry. No original source file was deleted. The final full run passed after the
documented casing-expectation correction; the earlier failing log is retained as
`.tools/overnight-final-tests-first.log`.

Compact calls/results, plain calls that discard results, actions, typing/scope and
guard/resource behavior remain covered. No version/dependency/CLI command change,
new backend, wheel rebuild or historical package claim is made.

## I. Scope confirmation

No RemoteEvents/RemoteFunctions, gamepass system, new Roblox service/API,
persistence/DataStore system, new multiplayer capability, language modules, Luau
compatibility category, second compiler, AI interpretation, desktop executable,
Studio plugin, community contribution system, Live Explain panel or connector-line
system was implemented. No publishing, deployment, release or external-service
modification occurred. The community system remains far-future, after desktop.

## J. Specific next task for the owner

Review and run the existing [Roblox Studio protocol](M3_ROBLOX_STUDIO.md), starting
with the bilingual answer example and then repeated interactions, cooldown/hold,
two-client isolation and lifecycle cases. Record actual engine evidence. This is
the next acceptance task; no new syntax or API milestone is silently approved.
See [NEXT_STEPS.md](../NEXT_STEPS.md).

## K. Time and resource reporting

Reliable local clock: first observed **2026-10-17 01:02:51 +03:00**. A UTC start
timestamp is also saved in `.tools/overnight-start.txt`. Final verification/handoff snapshot: **2026-10-17 01:23:40 +0300**;
measured elapsed **20 minutes 49 seconds**. Three hours is a maximum, not a minimum; this bounded
sprint stops early once the feature, fixes, checks and handoff are complete. No
subscription/token usage, remaining budget or measurable reasoning setting is
claimed. No sub-agents or extra services were started; test servers were temporary.

## L. Changed files and recoverability

The complete created/modified file list, statuses and SHA-256 hashes are in
[OVERNIGHT_CHANGED_FILES.json](OVERNIGHT_CHANGED_FILES.json). No original source
file was deleted. `.tools/overnight-baseline` and its original hash manifest are
the recovery copy; `.tools/overnight-diff.txt` contains a reviewable source diff.
Local verification logs, recovery snapshot, temporary helpers and caches are not
release artifacts and are separate from the deliverable file inventory.

Deliverable files (created or modified):

- `NEXT_STEPS.md` (modified)
- `PROJECT_STATE.md` (modified)
- `README.md` (modified)
- `docs/EDITOR.md` (modified)
- `docs/M3_LANGUAGE.md` (modified)
- `docs/NIRVANA_FEATURE_TRACKER.md` (modified)
- `docs/OVERNIGHT_BUG_LOG.md` (created)
- `docs/OVERNIGHT_CHANGED_FILES.json` (created)
- `docs/OVERNIGHT_STABILITY_SPRINT.md` (created)
- `examples/natural_answers-ro.luau` (created)
- `examples/natural_answers-ro.nir` (created)
- `examples/natural_answers.luau` (created)
- `examples/natural_answers.nir` (created)
- `examples/natural_functions-ro.luau` (modified)
- `examples/natural_functions.luau` (modified)
- `examples/systems_sprint-ro.luau` (modified)
- `examples/systems_sprint.luau` (modified)
- `nirvana/assistance.py` (modified)
- `nirvana/backends/collection_runtime.py` (modified)
- `nirvana/backends/expansion_luau.py` (modified)
- `nirvana/backends/m2_luau.py` (modified)
- `nirvana/data/instructions.json` (modified)
- `nirvana/editor/editor.js` (modified)
- `nirvana/editor/index.html` (modified)
- `nirvana/expansion_pack.py` (modified)
- `nirvana/expansion_semantics.py` (modified)
- `nirvana/function_calls.py` (modified)
- `nirvana/language_pack.py` (modified)
- `nirvana/packs/en.json` (modified)
- `nirvana/packs/ro.json` (modified)
- `nirvana/parser.py` (modified)
- `tests/test_clarity.py` (modified)
- `tests/test_function_answers.py` (created)
- `tests/test_overnight_stability.py` (created)
- `tools/build_catalog.py` (modified)
- `tools/verify_editor.cjs` (modified)
- `tools/verify_editor_calls.cjs` (modified)
- `tools/verify_editor_clarity.cjs` (modified)
- `tools/verify_editor_m3.cjs` (modified)
- `tools/verify_editor_overnight.cjs` (created)
- `tools/verify_luau.py` (modified)
