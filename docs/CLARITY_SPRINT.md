# Clarity-first syntax sprint — 2026-10-16

Historical first-clarity report. [Clarity sprint 2](CLARITY_SPRINT_2.md) now implements
natural and standalone compact function-call statements, superseding the call-design
next-step notes below. Earlier test counts remain evidence for their own checkpoint.

## Inspected baseline

The live source at `E:\Nirvana` was inspected before editing: project state and
compatibility reports; both packs and operation-scoped aliases; template matcher,
block parser, values/precedence, NIR, lexical validator, Luau emitters/helper graph;
diagnostics; editor symbol recovery, guides and browser tests. No Git repository is
present. Before-edit source is in `.tools/clarity-baseline`; hashes (including all
original examples) are in `.tools/clarity-baseline-hashes.json`.

The starting full suite passed **328 tests** in 41.289 seconds, with no failures,
errors or skips (`.tools/clarity-baseline-tests.log`). The existing fixed compatibility
rubric and original fixtures are preserved; this sprint makes no coverage claim.
Historical reports are historical evidence, not current engine verification.

## Readability inventory at the start

A = readable sentence; B = partly natural or domain terminology needs explanation;
C = notation or grammar requires programming knowledge. Ratings concern syntax,
not a claim of usability testing with beginners. This groups every current command
family; actual forms and aliases remain authoritative in the language packs.

| Family and existing syntax | Class | Finding / action |
| --- | --- | --- |
| Creation/name: `build a part called Door`, `name Door as Gate` | A | Existing create/make/name aliases already communicate intent; preserve. |
| Basic properties: `color Door red`, `anchor Door`, `put Door inside GameData`, `destroy Door` | A | Preserve. Object reference articles and quoted names already work. |
| Position/size/RGB: `move Door to x, y, z`, `size Door to 4 5 6`, `paint Door rgb 1 2 3` | B | Axis names and coordinate boundaries need teaching; existing ambiguity diagnostics reject guesses. |
| Variables/output: `remember score as 0`, `set score to 1`, `increase score by 1`, `decrease score by 1`, `show score` | A | Preserve; expression inside sentence can still be difficult. |
| Arithmetic/concatenation: `price * quantity`, `x ^ 2`, `text .. other` | B/C | `plus`, `multiplied by`, `divided by`, `to the power of`, `joined with` already exist. Parentheses/precedence remain advanced. |
| Comparisons/conditions: `if score >= 50`, `otherwise if`, `otherwise`, `end` | B | `is at least`, `is less than`, `else if`, `else` already exist. No duplicate comparison feature needed. |
| Boolean logic: `and`, `or`, `not`, parentheses | B | Typed booleans, precedence and short-circuiting are deterministic; preserve. |
| Loops: `repeat 3 times`, `while condition`, `count n from 1 to 5`, `for each item in rewards` | A/B | Repetition and iteration readable; count bounds, `break`/`continue` and block endings need explanation. |
| Actions/calls: `action award with amount`, `do award with 10` | B | Distinct procedures with at most one numeric input and event context; preserve. |
| Functions: `function reward with list amounts returns number`, `return value`, `reward([2,3])` | C | First priority: add descriptive/instruction headers. Calls and return statements remain existing syntax. |
| Empty collections/mutation: `create a list named rewards`, `create a dictionary named settings`, `append 2 to rewards`, `insert 2 at 1 in rewards`, `remove item 1 from rewards` | A/B | Already explicit; preserve 1-based indexing, bounds and snapshot iteration. |
| Literals: `[2,3,5]`, `{"Bonus":1}`, `a list of 2,3,5` | C/B | Natural list expression already exists; bracket/brace structure remains harder. |
| Item/key access and mutation: `rewards[1]`, `settings["Bonus"]`, `set/increase/decrease settings["Bonus"] ...` | C | One small second batch: natural dictionary entry assignment only. Reads/ordinals remain a next-task candidate. |
| Dictionary iteration: `for every key key and value item in settings` | B | Key/value roles are explicit, but terms require explanation. |
| Events: touch/stop-touch, interact, start/stop holding | A | Existing `when player ...` sentences communicate triggers; preserve. |
| Scheduling: `wait 1 seconds`, `after 1 seconds` | A/B | Preserve bounded waiting/delay; asynchronous capture and overlap need explanation. |
| Player effects/stats: damage/heal, stat declaration/set/increase/decrease/reset/read | A/B | Existing intent readable; leaderboard, player scope and lifecycle are domain concepts. |
| Prompts: attach, key, cooldown, hold duration, `configure prompt ... property ...` | A/B | Core sentences readable; generic property vocabulary remains technical. |
| Instances/lookup/properties: `create instance Folder named data`, `find ... as alias`, `change ... property ...` | B | Registered classes/types and exact lookup are intentionally bounded. |
| Property snapshots/restoration: `color of Door`, `restore color of Door from original` | A/B | Preserve; explain shared-object overlap separately. |
| Typed interop: `math_abs(-2)`, `method(ref,"IsA","Part")`, `read_property(...)`, service/object/vector/material calls | C | Deliberate advanced subset. No new API or compatibility category this sprint. |
| Diagnostics/editor | B | Existing source ranges, corrections, selected-phrase explanations and contextual advice work. Add header-specific diagnostics and symbol support only. |
| English/Romanian | A/B | Pack-defined aliases, accent-insensitive keywords; identifier accents, case spelling and quoted strings are not translated. Review new forms with native beginners later. |

## Batch 1 — natural function declarations

Both styles preserve `Function`, typed parameter symbols, `Invoke`, `Return`, the
existing backend and helper budgets. Compact declarations remain valid.

```nirvana
the function totalReward with a list called amounts returns a number
    return length of amounts
end

create a function called doubleNumber that takes a number called value and gives back a number
    return value * 2
end
```

Inputs are explicit `[article] type called identifier` clauses. Separate them with
commas, `and`, or a final `, and`. Articles are scoped to type positions; words are
never removed globally. Supported existing types are unchanged. A no-input result
header is `the function answer returns a number` or
`create a function called answer that gives back a number`.

Without a result clause, a **natural** header denotes the existing `nil` result
type and adds `return nil` only on fallthrough. This is explicit shorthand for a
compact `returns nil` function with an explicit final `return nil`. It remains a
function called through `name(...)`, including when its result is ignored by
`show name(...)`; it is not an action and cannot use `do name`. Compact functions,
and natural functions with an explicit result clause (including explicit `nil`),
still require a return on every path. A no-result function cannot return a number
or text. Player context is not implicitly available in either form of function.

```nirvana
create a function called openDoor
    show "Opening door"
end

create a function called greetPlayer that takes text called playerName
    show playerName
end
```

Romanian equivalents include `funcția reward cu o listă numită amounts returnează
un număr` and `creează o funcție numită reward care primește o listă numită amounts
și returnează un număr`. Diacritic and no-diacritic keywords work; identifiers and
strings stay exact. The same input separators use `și` / `si`.

Header-specific diagnostics distinguish missing input names, missing `called`,
unsupported/nil input types, invalid separators, more than 16 inputs, and a missing
or unsupported result type. They carry source spans and input examples where useful.
An example name is offered as an example, not applied as an inferred correction.

Function batch evidence: **351 tests passed** in 45.852 seconds, including 23 new
methods (4 standalone Luau/host methods). Subsequent edge-case checks cover keyword
names such as a no-result input called `returns`. New full validation is recorded
below at the final checkpoint.

Generic test maintenance: the old M3 alias test replaced a header while keeping its
body/calls, even when a new header omitted all inputs or the result. It now compares
forms with the same defaults and slot shape; dedicated clarity tests compare new
shapes against explicit compact equivalents. `build_catalog.sample` now actually
formats each function rule, rather than returning the same example for every form.
Original compatibility programs and hand-written reverse input are untouched.

## Batch 2 — dictionary entry assignment

Only entry assignment changed; no new collection behavior, indexing rule or backend
was added. The literal key is checked by the existing text-value parser before
lowering to the same `CollectionEdit('set', dictionary, key, value)` as indexed
assignment. This preserves exact case/Unicode, string guards, nil/cycle checks,
allocation/operation budgets and shared-table behavior.

| Existing | Natural English | Romanian |
| --- | --- | --- |
| `set settings["Bonus"] to 1` | `set the Bonus entry in settings to 1` | `seteaza intrarea Bonus din settings la 1` |
| `set settings["Player Bonus"] to 1` | `set the "Player Bonus" entry in settings to 1` | `seteaza intrarea "Player Bonus" din settings la 1` |

English also accepts `set Bonus entry in settings to 1` and the explicit base form
`set dictionary entry Bonus in settings to 1`. Romanian's explicit base form is
`setează intrarea din dicționar Bonus din settings la 1`. Diacritic/no-diacritic
keywords are equivalent. Keys are literal text, not variable expressions. Nested
dictionary expressions and arbitrary already-supported value expressions work.
Known overlap: bare `set the to entry ...` also begins the old assignment to a
variable named `the`; ambiguity is rejected. Write `set the "to" entry ...`.
Reads and computed-key assignments keep their original indexed syntax.

## Final verified checkpoint

| Layer | Actual result |
| --- | --- |
| Full Python regression | **358 passed**, 0 failures/errors/skips, 48.099 seconds; baseline 328, 30 new methods including 6 official Luau/host methods. |
| Official Luau fixture validation | **25 files passed** (23 existing plus 2 new bilingual examples); original five-Part scenes both pass simulated-host assertions. |
| Existing fixed coverage probes | **30 accepted**, syntax-checked and executed without simulated-host warnings; **12 rejected**. No checklist/coverage increase claimed. |
| Edge browser | **122 checks passed**: 43 original, 16 M3, 25 stabilization, 25 sprint, 13 clarity. Real browser/clipboard plus existing explicitly simulated error paths. |
| Catalog / packaged systems examples | **79 catalog entries**, synchronization passes; existing bundled systems examples unchanged/fresh and bilingual IR parity passes. |
| Documentation | **11 complete guide programs compiled**. |
| New examples | English/Romanian NIR parity, fresh Luau, official syntax and simulated-host result assertions pass. No-result functions additionally called/checked in the host test. |
| Preservation audit | Every original example byte-identical, including hand-written `reverse-input.luau`; NIR, backend/helper code, frozen fixtures and fixed coverage checklist byte-identical. Both original bundled packs still load with the updated compiler. |
| Roblox Studio | **Not run for these changes.** Earlier user-reported score-button success does not verify this sprint. |

Logs: `.tools/clarity-baseline-tests.log`, `clarity-functions-tests.log`,
`clarity-final-tests.log`, `clarity-browser.log`, `clarity-browser-m3.log`,
`clarity-browser-stabilization.log`, `clarity-browser-sprint.log`, and
`clarity-validation.log`. Intermediate encoding/sample-assumption failures were
corrected before the final passing runs. No known failing regression remains.

### Reproduce

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py
node tools\verify_editor_clarity.cjs
node tools\verify_editor_m3.cjs
node tools\verify_editor_stabilization.cjs
node tools\verify_editor_sprint.cjs
```

Run browser scripts sequentially: they own temporary servers and use the clipboard.
The clarity script also runs the original 43-check browser suite on its own server.
Local optional tools remain in `.tools`; production dependencies stay unchanged.

### Remaining work and boundaries

Function call parentheses, explicit `return`/`end`, list/dictionary literals and
indexed reads, precedence, generic property/method/API vocabulary and several loop
terms remain B/C. No Simple/Intermediate Live Explain modes, indentation redesign,
block connectors, executable/plugin, persistence, remotes, modules, compatibility
category, AI interpretation or second compiler was implemented. No wheel rebuilt.

The exact next task is the **design and review of one natural function-call
sentence**, including no-result calls, before implementing that proposed grammar.
See [NEXT_STEPS.md](../NEXT_STEPS.md). The Studio protocol remains an independent
acceptance dependency. The complete source/document/example change inventory is
[CLARITY_CHANGED_FILES.json](CLARITY_CHANGED_FILES.json); local logs/caches and
screenshots are excluded from that review inventory.
