# Clarity sprint 2 — natural function calls

2026-10-16. Scope: call existing user-defined functions naturally, with directly
related diagnostics, editor support, tests and documentation. The compiler remains
Nirvana 0.4.0; no binary release or desktop/plugin package was built.

## Baseline verified before editing

Inspected PROJECT_STATE, NEXT_STEPS, feature tracker, the first clarity report,
packs/aliases, parser, shared expression parser, semantic validator, NIR,
Evaluate/Invoke emitter, resource checks, compiler tests and browser checks.

The live baseline passed **358 tests**, 0 failures/errors/skips, in 53.613 seconds
(`.tools/calls-baseline-tests.log`). All three function declaration styles worked.
Calls such as `show openDoor()` or `remember ignored as openDoor()` already worked;
a bare `openDoor()` statement was **rejected**. `show` printed the result, including
nil. The existing `Evaluate(Invoke(...))` nodes/emitter already supported evaluating
an invocation without displaying its result. Actions were a separate operation.

The user explicitly selected support for standalone compact calls too after this
baseline difference was reported. Before-edit snapshot: `.tools/calls-baseline`;
140-file SHA-256 manifest: `.tools/calls-baseline-hashes.json`. No Git repository.

## Exact accepted forms

| Inputs | English | Romanian with diacritics | Romanian without diacritics |
| --- | --- | --- | --- |
| None | `run the function called openDoor` | `execută funcția numită openDoor` | `executa functia numita openDoor` |
| One | `run the function called greetPlayer with "Alex"` | `execută funcția numită greetPlayer cu "Alex"` | `executa functia numita greetPlayer cu "Alex"` |
| Multiple | `run the function called giveReward with "Alex", 10` | `execută funcția numită giveReward cu "Alex", 10` | `executa functia numita giveReward cu "Alex", 10` |

These are two sentence templates per language; multiple inputs use the second
template with comma-separated expressions. No `and` / `și` input-list alias was
added: those words retain boolean-expression meaning. Compact user-function calls
are now also accepted as complete statements: `openDoor()` and
`giveReward("Alex", 10)`. Existing call expressions are unchanged.

```nirvana
create a function called greetPlayer that takes text called playerName
    show playerName
end

run the function called greetPlayer with "Alex"
```

Defining a function does not execute its body. Each statement executes one call,
evaluates inputs once in written order, and discards the result. The function body
alone controls output; nil and ordinary returned values are **not automatically
printed**. Functions with explicit results may be called this way too. Existing
`remember result as doubleNumber(5)` still captures results; no natural capture
sentence was added.

Full English/Romanian programs and generated Luau are
[natural_calls.nir](../examples/natural_calls.nir) and
[natural_calls-ro.nir](../examples/natural_calls-ro.nir), with `.luau` siblings.
They produce exactly six body outputs under the simulated host; declarations and
discarded results add none.

## Determinism and compatibility

- Fixed pack templates feed the existing matcher. There is no global word removal,
  substring substitution, arbitrary-English interpretation or second compiler.
- `function_call` is a parser/validator operation lowering to the **existing**
  Evaluate/Invoke NIR. NIR and every backend/runtime-helper file are byte-identical
  to the baseline. Expression call signature/type validation was factored into one
  shared validator method; valid statement calls use that same method and parser.
- A compact statement is considered only after registered forms fail. The complete
  expression must be one user-function Invoke; arbitrary arithmetic/property/native
  expression statements are not added. Existing native calls remain available in
  their existing expression positions, including within inputs.
- Functions must be declared before a call. Compact, descriptive and instruction
  declarations all work. Top-level definitions, lexical captures, local scope,
  recursion depth 32, 16 typed inputs, call/loop/creation budgets and callback
  protections are preserved. Calls work inside supported branches/loops, actions,
  functions, events and delays. They do not supply implicit Player context.
- Actions stay separate: `do` / `execută` still call actions. `run the function
  called` / `execută funcția numită` select only user-defined functions.
- Function identifiers and quoted text are preserved. Names still need to be valid
  identifiers; natural calls may quote an otherwise valid identifier, matching the
  existing declaration/name convention. Quoting does not enable spaced/dynamic
  function names. Romanian accent folding applies to keywords only.
- Commas in quoted strings, nested calls, bracketed lists and dictionaries stay
  inside their expressions. Whole-call parsing preserves aggregate expression
  token/depth bounds, not merely a separate limit for each input.
- Existing `a list of 1,2` is a greedy list expression, including when it has more
  than 16 entries but is one input. Its existing meaning is preserved. Use brackets
  when passing a list alongside other inputs: `run the function called f with
  [1,2], 3`. The compiler never repairs a rejected call by choosing a different
  comma split. Editor comma-position predictions are most precise with brackets.
- Older packs without function_call rules still load with their previous compact
  expression behavior; they do not silently acquire statement-call grammar.

## Diagnostics and editor support

| Diagnostic | What is explained |
| --- | --- |
| `function_call_unknown` | Function unavailable at this point; declare it before the call. Action/native names are separate. |
| `function_call_name` | Missing or invalid identifier; source insertion point or invalid name is marked. |
| `function_call_inputs` | `with` / `cu` needs an expression. |
| `function_call_missing` | Missing declared input names and types, expected/received count, comma guidance. |
| `function_call_unneeded` | The selected function takes no inputs. |
| `function_call_extra` | More inputs than this signature accepts. |
| `function_call_type` | Which named input needs which type; its expression range is marked. |
| `function_call_separators` | Incomplete expressions, wrong commas or unbalanced delimiters; no guessed boundary repair. |
| `function_call_limit` | The existing 16-input expression-call limit. |
| `function_call_syntax` | Unsupported sentence suffix or standalone expression shape. |

Nested expression errors retain existing diagnostics when appropriate. Unknown-name
suggestions come only from already accessible declarations with compatible inputs;
the corrected complete call is checked against the real expression parser before
offering a source-range edit. Suggestions preserve identifier spelling and quotes.
No edits are automatically applied. Forward declarations or action names are not
offered as substitutes for functions.

The existing editor recognizes the new sentences through pack definitions. It
suggests actual function names with original casing and predicts typed inputs,
including after top-level commas. Missing-name/input drafts use existing hint
behavior; genuine wrong types, unknown names and malformed separators remain
diagnostics. The UI controls/layout are unchanged; no Live Explain mode or redesign
was added. Compiler validation remains authoritative over conservative previews.

## Validation

Final full suite: **388 passed**, **0 failures/errors/skips**, 82.061 seconds
(`.tools/calls-final-tests.log`), up from the verified 358-test baseline. Focused
function-call suite: **30 methods passed**, including **9 official Luau/host
methods**. Boundary cases cover aggregate tokens/depth, all 16 inputs, existing
unbracketed-list semantics and validated spelling corrections.

Official Luau fixtures: **27 passed** (25 before plus two delivered examples).
Fixed coverage probes: **30 accepted**, syntax-checked and simulated without
warnings; **12 rejected**. The **81-entry catalog** and bundled examples synchronize;
**12 complete guide programs compile**. The measured
fixed Luau checklist remains **15/21 = 71.43%**; its rubric is unchanged.

Edge: **140 passed** (43 original + 16 M3 + 25 stabilization + 25 sprint + 13 first
clarity + 18 function-call checks). The latest call checks include actual clipboard
copying, Tab acceptance, typed comma-position suggestions, source highlights,
declaration-name corrections, both Romanian forms and standalone compact calls.
Old browser suites also passed; no JavaScript errors were reported.

All pre-existing examples, tests/fixtures, NIR/backend/runtime helpers and the fixed
coverage checklist are byte-identical. No compatibility fixture was weakened.
The first full run exposed a quoted-name convention in an existing alias test;
natural calls now honor that identifier convention. Test-only sample mistakes
(vector versus the existing vector3, and a rejection code) were corrected. Final
results supersede intermediate logs.

Reproduce:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py
.\.venv\Scripts\python.exe -X utf8 tools\measure_coverage.py --out .tools\calls-coverage.json
node tools\verify_editor_clarity.cjs
node tools\verify_editor_m3.cjs
node tools\verify_editor_stabilization.cjs
node tools\verify_editor_sprint.cjs
node tools\verify_editor_calls.cjs
```

Run browser scripts sequentially because they use the clipboard. Logs are
`.tools/calls-baseline-tests.log`, `calls-focused-tests.log`, `calls-final-tests.log`,
`calls-validation.log`, `calls-browser-*.log`; the measured checklist is
`.tools/calls-coverage.json`. Local verification artifacts/caches are not release
assets. No package was rebuilt.

## Progress and remaining work

| Area | Current evidence/status |
| --- | --- |
| Luau checklist | 15/21, 71.43%, unchanged under the existing fixed rubric; not whole-language/API coverage. |
| Real Roblox Studio | Not run for this sprint. Prior user-reported original score-button success remains a separate limited result. |
| Nirvana readability | Function declarations and statement calls now have deterministic natural alternatives; no readability percentage or beginner study claimed. |
| Desktop executable | Not implemented or packaged. |
| Roblox Studio plugin | Not implemented or packaged. |

Natural return-value capture remains planned and unimplemented. The next small task
is its grammar/design review for storing one existing result in one newly declared
variable; implement only after that review. Indexed reads, collection literals,
generic API vocabulary and some control-flow terms remain confusing. RemoteEvents,
gamepass checks, modules, new services/APIs/control flow/collection capabilities,
Live Explain, connectors, executable/plugin and compatibility expansion remain
deferred. See [NEXT_STEPS.md](../NEXT_STEPS.md) and
[NIRVANA_FEATURE_TRACKER.md](NIRVANA_FEATURE_TRACKER.md).

Roblox Studio execution and multiplayer/lifecycle acceptance remain outstanding.
Standalone Luau and simulated APIs do not provide engine verification. Complete
source/document/example inventory: [CLARITY_CALLS_CHANGED_FILES.json](CLARITY_CALLS_CHANGED_FILES.json).
