# Nirvana Developer Handbook

**Clarity sprint 2:** [Natural statement calls](CLARITY_SPRINT_2.md) now lower to
the existing `Evaluate(Invoke(...))`, discarding a result without output. The existing
signature/type checks are shared through `Validator.invoke`; successful natural
calls are parsed as one complete existing call expression, preserving aggregate
limits. `function_calls.py` supplies bounded comma-boundary diagnostics and checked
declaration-name corrections. Pack forms/editor symbols are shared. Standalone
compact user-function calls are also accepted; NIR/backend/helper files are unchanged.

**2026-10-16 clarity update:** [CLARITY_SPRINT.md](CLARITY_SPRINT.md) and
[NIRVANA_FEATURE_TRACKER.md](NIRVANA_FEATURE_TRACKER.md) supersede older syntax/status
notes where stated. Natural function headers and dictionary entry assignment are
additive. `function_syntax.py` shares bounded input-clause parsing between semantics
and editor symbol recovery; language words stay in packs. Natural headers without a
result clause lower to the existing nil function type and a final Return(nil) only
on fallthrough. NIR and all backend/helper bodies remain unchanged. See
[NEXT_STEPS.md](../NEXT_STEPS.md) before choosing further work.

**Current checkpoint:** M3 collections/functions and the M4 continuation are implemented. Read [M3_LANGUAGE.md](M3_LANGUAGE.md), [M4_LANGUAGE.md](M4_LANGUAGE.md), [SPRINT_REPORT.md](SPRINT_REPORT.md) and [PROJECT_STATE.md](../PROJECT_STATE.md). The original detailed M1/M2 reference remains below; sections 13–14 describe the additive extensions. Earlier stabilization reports describe earlier snapshots.

This handbook describes Nirvana 0.4.0. Start here if you can read a short program but are new to working on a compiler. A compiler translates a program into another language; it does not run your Roblox game. Nirvana accepts defined English or Romanian sentence forms and produces Luau for a server Script.

For the supported language, see [LANGUAGE.md](LANGUAGE.md). For this release's measured results and changed files, see [STABILIZATION_REPORT.md](STABILIZATION_REPORT.md). Older implementation reports describe earlier versions and may contain superseded limits.

## 1. Compiler architecture

The compiler uses small stages so that a grammar change does not require rewriting Roblox code:

```mermaid
flowchart LR
    S[English or Romanian source] --> P[Pack-driven parser]
    P --> V[Meaning and safety validation]
    V --> IR[Shared intermediate representation]
    IR --> G[Luau generator]
    G --> H[Required helpers plus user instructions]
    H --> R[Manual Roblox Studio verification]
```

An intermediate representation, or IR, is a Python description of what the program means. It lets English and Romanian reach the same generator. The public entry points in `nirvana/compiler.py` are:

| Function | Result |
| --- | --- |
| `compile_ir(source, language="en")` | Validated operations, without Luau text |
| `compile_source(source, language="en")` | Complete generated Luau |
| `translate_luau(source, language="en")` | Nirvana for the supported M1 Luau subset |

`nirvana/cli.py` implements `check`, `build`, `translate`, `explain`, and `editor`. Successful CLI builds replace the chosen file atomically. A failed build leaves an existing output file untouched, so always check the exit status and terminal diagnostic before copying that file. The browser instead clears previous output on failure or edits.

## 2. Language definitions and parser behavior

`nirvana/packs/en.json` and `ro.json` contain sentence templates, vocabulary, references, rendering forms, descriptions, and diagnostic text. `language_pack.py` validates these data files. Packs cannot provide executable Python or regular expressions.

For example, a position template contains `{reference}`, `{x}`, `{y}`, and `{z}`. Braces mark arguments supplied by the user. `parser.py` breaks a source line into words, quoted strings, and comma tokens, then matches those against the selected pack. Object references can take several words: `part number 1` is one reference, not three coordinates.

`definitions.py` expands synonyms and alternative forms within one operation. A synonym for creation does not become a global text replacement. Matching forms collapse only when their operations and arguments agree. Conflicting interpretations produce an error. Keywords are case insensitive; Romanian command matching also supports the pack's accent-insensitive alternatives. Names and string contents retain their identity.

One nonblank line is one instruction. `#` begins a comment outside a string. Names with spaces use double quotes. Optional sentence terminators are handled without removing decimal points or changing existing punctuated object names. `nest()` groups block openers, alternatives, and endings into nested bodies. It reports misplaced or missing endings.

Expressions use `values.py`, which reads operators and parentheses without evaluating Python. It checks precedence, operand types, expression size, and depth. `expressions.py` retains the earlier numeric expression utilities. `m2_pack.py` defines language-neutral operation schemas and block/event kinds. Actual English and Romanian words belong in packs.

### Coordinate expressions: the confirmed diagnostic bug

This program was reported failing during real Studio workflow testing:

```nirvana
remember height as 10
create a part
move part number 1 to 0 height plus 5 0
anchor part number 1
```

The original comma-free grammar assigns one word/token to each axis. `height plus 5` occupies several words, so that grammar cannot establish the intended boundaries. After matching failed, generic grammar guidance treated the multiword reference too narrowly and misleadingly blamed `number`. This is a compiler diagnostic bug, rather than evidence that numbered references are unsupported.

Use commas around complete axis expressions:

```nirvana
remember height as 10
create a part
move part number 1 to 0, height plus 5, 0
anchor part number 1
```

The equivalent Romanian command is `mută piesa numărul 1 la 0, height plus 5, 0`. The corrected examples are in `examples/coordinate_expressions.nir` and `coordinate_expressions-ro.nir`.

In 0.4.0, coordinate-specific guidance runs before generic hints. It recognizes the actual command/reference prefix, highlights the coordinate portion, and explains commas in the selected language. It proposes up to three explicit comma insertions whose groups are complete numeric expressions. Suggestions preserve the original tokens, indentation, quoted name, comment, and terminator; they are never applied automatically. When several splits are possible, compilation still fails until the user chooses boundaries. Suggestions establish expression syntax; normal validation still checks names, types, and property ranges after acceptance.

Existing `0 15 0`, `-1.5 +2 3e2`, and simple variable axes remain valid. Existing compact single-token expressions also keep their behavior. Prefer commas for arithmetic so another reader can see the intended axes. Size and RGB expression diagnostics use the same mechanism. Older community packs can omit the new optional `coordinate_expressions` message; they receive their generic ambiguity message and explicit candidate examples.

## 3. Intermediate representation

`nirvana/ir.py` holds immutable data classes. A data class is a small Python object that stores named fields. For example, `Create` stores an internal object ID, object kind, and source line; `SetProperty` stores target IDs, a property name, and a value.

Validation resolves `part number 1` or a unique name into a stable ID such as `obj1`. That ID stays separate from Roblox's displayed `Name`. Renaming an object must not silently redirect a previously resolved instruction to another object.

Structured operations include `Remember`, `Assign`, `Show`, `If`, `Repeat`, `While`, `Count`, `Action`, `Call`, `Event`, `Destroy`, and `DynamicProperty`. Expressions include number/text/boolean values, variables, arithmetic, comparisons, and logic. Blocks own tuples of operations; lexical scope limits where variables and newly created objects can be referenced.

`semantics.py`, `references.py`, and `m2_semantics.py` turn parsed arguments into this IR and reject invalid meanings: unknown names, ambiguous references, incorrect types, out-of-range properties, unavailable player context, and invalid nesting. `resources.py` conservatively counts guaranteed allocations; uncertain execution paths retain runtime budgets.

To inspect a problem without generating Luau:

```python
from nirvana.compiler import compile_ir
from nirvana.ir import trace

print(trace(compile_ir('remember height as 10\nshow height')))
```

Compare English and Romanian with `ir.trace()` when adding equivalent forms. Source line comments in generated output support tracing a runtime error back to the original program.

## 4. Luau generation

`backends/__init__.py` registers the existing Luau target. `backends/luau.py` preserves the original flat M1 emitter, its output format, and the shared string-quoting function. Structured programs and explicitly configured resource profiles use `backends/m2_luau.py`.

The structured generator walks the IR in order and emits statements. It uses safe internal variable IDs instead of inserting arbitrary user names into Luau identifiers. Quoted user text passes through `quote()`, including backslashes, quotation marks, newlines, and control characters. Unicode remains UTF-8.

`-- Nirvana line X` comments remain in the structured output. They show where generated statements came from; removing them would make runtime investigation harder. Implicit end-of-block parenting and loop-exit finalizers remain part of the output.

Luau-to-Nirvana translation is a separate tokenizer/structural reader in `luau_reader.py`, followed by `human_writer.py`. It handles the documented M1 subset. It rejects structured helper/event code and other unsupported Luau; it must never silently drop statements.

## 5. Runtime helpers and safeguards

User instructions describe the requested game behavior. Runtime code supplies checks needed when that behavior runs: a number can change, a character can respawn during a wait, or an object can be destroyed by another script. These conditions cannot all be decided while compiling.

For example, `move ...` produces the requested position assignment plus numeric validation when axes are expressions. `_nv_create` checks creation, rate, and live-object budgets before allocating a Roblox Part. `_nv_write` guards late object writes. `_nv_damage` validates an amount and rechecks that the player still owns the same living character before calling `TakeDamage`.

`backends/roblox_runtime.py` now registers each helper or shared state fragment with explicit dependencies. The generator calls `require()` when emitting an operation or expression. `select_helpers()` recursively includes each requested helper's dependencies, orders dependencies before their users, and emits each fragment once. Unknown dependencies or cycles stop generation. Selection does not search user strings for helper names and does not remove individual checks from helper bodies.

For example, `_nv_damage` needs `_nv_number` and `_nv_live`. Those need the diagnostic helper and Players service. A touch handler that only prints still needs player resolution, debounce, and protected callback execution, but does not need damage or healing functions. An unused action definition still needs all helpers referenced by its generated body; 0.4.0 does not remove action definitions or branches.

The original helper function bodies are retained verbatim in the registry. `tests/fixtures/runtime_v030.luau` is a frozen test reference, not a runtime asset to paste into production. Regression tests check every helper's source against that fixture, check dependency closure, and replay existing runtime assertions with both preludes.

Safeguards retained include finite numbers, type/range/integer checks, division-by-zero rejection, the 4096-byte dynamic text limit, protected property writes, exact-once destruction accounting, and bounded creation/rate/live/loop/action budgets. Touch events retain current-player resolution through ancestors, a living Humanoid requirement, per-player locking through the handler plus one second, error recovery, and identity checks after waits. See [RESOURCES.md](RESOURCES.md) for configuration; limits cannot be disabled.

When adding a helper, register all dependencies and record its root at every emitter path that uses it. Test it alone and inside actions/events. Add graph and runtime regression cases. Keep API-specific event emission in `EVENT_EMITTERS`; do not put Roblox API strings in language-neutral validation.

## 6. Autocomplete and diagnostics

`assistance.py` uses shared definitions, expression parsing, visible symbols, and compiler validation. `guide.py` supplies explanations. `contextual.py` adds conservative optional Part advice. The editor is in `nirvana/editor/`; `editor_server.py` provides loopback HTTP APIs. No generated Luau executes in the browser or Python server.

Diagnostics have a code, source line, message, optional range, and optional corrections. Python ranges count Unicode characters; the server converts these to browser UTF-16 offsets so emoji do not move highlights onto the wrong word. Correction edits are optional and use editor undo. Assistance reports the first compiler error and may analyze temporarily closed draft blocks; a full compile remains authoritative.

Output has its own persistent status next to **Copy Entire Luau**. A successful result is stored with the exact source and selected language. Editing, accepting/undoing a correction, changing language, loading an example, or starting another compile clears it and disables copying. Failed/network/malformed responses leave output empty. Request numbers prevent late successful replies from restoring outdated output. Assistance saying “Valid Nirvana” describes the source analysis; the output status tells you whether generated code is available.

Copying uses the stored complete Luau string, including helpers and comments. It does not read a visible selection. Clipboard confirmation appears after success. A browser without the Clipboard API uses a temporary textarea selecting the whole program; refusal reports failure and the buffer is removed. Windows may normalize clipboard newlines.

## 7. Reproduce and investigate a bug

1. Save the smallest failing `.nir` file and record English/Romanian, resource profile/overrides, the exact command, and the complete diagnostic. Include actual behavior and the expected result.
2. Run `.\nirvana.cmd --version` and confirm the workspace/interpreter being used. An older installed wheel or still-running editor server can serve an earlier compiler. Restart the local server after Python changes; refresh the browser after asset changes.
3. Run `check` and `build` from this folder. If parsing fails, inspect `words()`, recognized forms, and the diagnostic range. If the wrong object/type is selected, inspect `compile_ir()` and `ir.trace()`. If Luau is wrong, compare the generator body and selected helper graph.
4. Compile generated text with the official Luau syntax checker. Syntax success means Luau accepts the program; it does not establish Roblox physics or engine API behavior.
5. Add a minimal failing test, implement a focused fix, and run related tests plus the full suite. Preserve original examples as compatibility evidence.
6. For an engine-only failure, record Studio Output, Script location, copied code completeness, object properties, player state, and reproduction steps. Use the manual protocol below. Record engine results separately from host simulations.

The CLI intentionally preserves an existing `.luau` file after a failed build. That is file protection, but it can cause an old-file copy mistake. The browser clears output to make this easier to avoid. Check the successful build message before using a disk file.

## 8. Add a command or synonym

For another wording of an existing command:

1. Find the operation in both packs' `intelligence.commands`. Add a prefix alternative, an operation-scoped word alternative, or an explicit form with the same argument meanings. Keep the canonical render form stable unless intentionally changing it.
2. Update beginner-facing explanations/examples if necessary. Load both packs to check metadata and conflicts. Do not substitute synonyms globally; strings and object names must stay unchanged.
3. Add tests comparing the new form's IR with its canonical form in both languages, including punctuation and quoted names. Check completion, guide, diagnostics, and undo if affected.
4. Run `tools/build_catalog.py` to regenerate `nirvana/data/instructions.json` when definitions change, then run it with `--check`.

For new behavior, first define a language-neutral schema/IR operation and semantic checks, then add bilingual templates, generation, helpers/dependencies, tests, catalog entries, and documentation. Validate types, scopes, limits, and unsupported cases explicitly. M3 follows this extension path; the original 0.4.0 stabilization alone added no Roblox feature.

## 9. Run tests

**Current single command (2026-10-23):** `.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py`
runs all six automated checks in order, and `--browser` adds the six Edge
suites, one at a time. It prints one summary and exits non-zero on any failure.
Logs go to `.tools/checks/`. The commands below are the original individual
steps.

From `E:\Nirvana`, with the existing Python environment:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools\verify_luau.py
.\.venv\Scripts\python.exe tools\build_catalog.py --check
.\.venv\Scripts\python.exe tools\measure_luau.py
```

The official standalone Luau tools belong in `.tools/luau`; see [VALIDATION.md](VALIDATION.md). Runtime test classes skip when their required toolchain is unavailable, so read the skip count. The host in `tests/fixtures/roblox_m2_host.luau` simulates objects, players, events, time, and damage. Those simulations are useful regression checks and do not prove Roblox execution.

The original editor suite needs a running current server:

```powershell
.\nirvana.cmd editor --port 8766
# In another terminal:
$env:NIRVANA_EDITOR_URL = 'http://127.0.0.1:8766'
node tools\verify_editor.cjs
node tools\verify_editor_stabilization.cjs
```

The stabilization browser script launches and stops its own temporary server, so it can also run alone. Both scripts use installed Edge and developer-only Playwright under `.tools/editor-qa/node_modules`; install as described in [EDITOR.md](EDITOR.md) if missing. The stabilization test writes the local clipboard while verifying the real copy path. Its fallback/denial/network/reordering cases are explicitly controlled browser tests.

After changing the generator, rebuild delivered `.nir` examples in their correct language before `verify_luau.py`; it rejects stale generated files. Do not regenerate `reverse-input.luau`, which is a hand-written reader fixture. `tools/measure_luau.py` reproduces UTF-8 byte and LF line counts against the frozen 0.3.0 helper policy.

## 10. Verify generated programs in Roblox Studio

Engine verification is still manual. Codex has not executed these 0.4.0 programs in Studio. The user reported the coordinate issue during real workflow testing; that does not verify this fix in the engine.

1. Create a separate Baseplate place. Open Explorer, Properties, and Output. Insert an enabled ordinary **Script** under **ServerScriptService**. Keep unrelated scripts intact.
2. Start the current browser editor, select English, and paste the four-line failing coordinate program above. Compile: expect a comma explanation, no generated code, and disabled copying. Accept the correction, compile again, and click **Copy Entire Luau**. Expect confirmation. Scroll the preview first if desired; its visible portion must not affect copying.
3. Replace the Script contents with the clipboard. Confirm the generated header/helpers and the final parenting statement were pasted. Press Play. During Play, one anchored Part should exist at **X=0, Y=15, Z=0**. Inspect Position and Anchored in Properties. There should be no Nirvana warnings for this valid program.
4. Stop. Repeat with the Romanian corrected example and the Romanian language selector. Repeat with literal comma-free axes `0 15 0`; those must still compile and create the same scene.
5. Compile `examples/interactive_game.nir`, copy the entire result, replace only the test Script, and Play. Follow [M2_ROBLOX_STUDIO.md](M2_ROBLOX_STUDIO.md): after the spawn ForceField disappears, touch the red platform; expect **100 → 80 → 90** Health, with healing after roughly two seconds. Default health regeneration can affect later readings.
6. Verify rapid limb contacts do not multiply the first hit; after the handler and one-second cooldown, a later contact should work again. If available, test two clients with independent locks. Reset a character during the wait; an old handler must not heal the replacement character. Record actual Output and Health observations.
7. Back in the browser, edit valid source, introduce an error, and compile. Expect empty output and disabled copy. Fix it and recompile before pasting again. For CLI copying use the full-file command below only after a successful build.

```powershell
.\nirvana.cmd build examples\coordinate_expressions.nir
Get-Content -Raw -Encoding UTF8 examples\coordinate_expressions.luau | Set-Clipboard
```

Record the Nirvana version, language, Studio version, actual object properties/Health, Output text, and whether a server with multiple clients was tested. Separate “syntax passed,” “host simulation passed,” and “Studio Play passed.”

## 11. Troubleshooting confirmed workflow issues

| Symptom | Classification and cause | Action / 0.4.0 result |
| --- | --- | --- |
| `move part number 1 to 0 height plus 5 0` blames `number` | Compiler diagnostic bug: multiword expression boundaries fail, then generic reference guidance points at the wrong word | Use `0, height plus 5, 0`; 0.4.0 explains commas in English/Romanian and offers explicit insertions |
| A tiny structured program produces 140–190 lines | Generator overhead/usability: all core helpers, and all player helpers when an event exists, were emitted | 0.4.0 selects required helpers and dependencies; retained checks can still make a short program lengthy |
| Pasted script fails with missing `_nv_*` functions or stops before the final instructions | Copying mistake: only a visible/selected preview portion was copied | Use **Copy Entire Luau** or `Get-Content -Raw ... | Set-Clipboard`; replace the whole test Script |
| Old output appears usable after changing code or a failed/late compile | Editor usability/state problem | 0.4.0 clears output, disables copying, explains its state, and rejects stale responses |
| Old behavior remains after upgrading | Existing server or installed package may still be from an older version | Confirm `--version`, restart your local editor server, refresh the page, and check which wheel/environment was launched |

Other existing documented testing pitfalls include overlapping Parts at default positions, spawn ForceFields preventing damage, and generated structured code being rejected by the M1 reverse reader. Set positions explicitly, let the shield expire, and use the documented reader subset respectively. These are behavior/setup limitations, not additional newly confirmed compiler bugs from this task.

Unsupported features include modules/imports, multi-file projects, first-class function values, multiple returns, metatables and arbitrary APIs. Tables/arrays, return-value functions, Instances, prompts and leaderstats have the bounded support in sections 13–14. An unsupported command must produce a diagnostic; do not ignore it. Do not describe a simulation or compiled file as an engine test.

## 12. Security review and future development

The focused review covers changed diagnostics/corrections, runtime selection, and browser output. Strings remain quoted data; helpers retain their original guards; user text is displayed with `textContent`/text nodes; copy buffers use `.value`. Regression tests include adversarial strings, HTML-like output, division by zero, text growth, resource limits, helper graph failures, clipboard denial, and late responses. See the release report for findings and evidence. This is a scoped regression review, not a claim that Nirvana is secure.

Remaining exposure: the local development HTTP server has no authentication, per-request socket timeout, or concurrency quota; an untrusted local client could tie up threads or cause CPU work despite size limits. It binds to loopback, checks foreign Origins and fixed assets, and never executes Luau. Treat deployment/authentication/server hardening as separate work. Generated resource budgets bound the operations they track; they do not sandbox all Roblox engine work or all repeated event callbacks. These constraints predate helper elimination.

Keep future additions behind the existing layers: Instance classes/properties in semantics; events through the event schema/emitter registry; values through typed expression nodes; modules/files through explicit project/source identities. A future desktop explorer should call compiler/assistance APIs and manage file state separately. Multi-file errors will need file identities. No new backend, public IR specification, module/project architecture or desktop application was introduced.

## 13. M3 A–C architecture and extension workflow

`instances.py` is the shared closed class/property registry. `PropertySpec` describes a property's type, numeric range and integer requirement. `can_parent()` records the supported hierarchy; ProximityPrompt is limited to Part parents until Model PrimaryPart and Attachment support have their own model/tests. Validation rejects unknown classes, class-incompatible properties and arbitrary writes. `m3_pack.py` contributes optional schemas/messages to the existing pack system. Older data-only packs without M3 operations still load; packs that opt into M3 must provide its diagnostics. Literal English/Romanian phrases remain in the JSON packs.

`m2_semantics.Validator` retains lexical scoping and assigns a class to each stable object ID. `references.is_part_form()` lets both compilation and assistance distinguish historical numbered/all/single Part forms from named general Instances. `Find` stores a typed direct-child lookup and a local alias; it does not rewrite the found Name or Parent. General creations and attachments use the existing `Create`; they consume the same creation/rate/live budgets as Parts. Implicit parenting remains a block-finalization step. Model/Folder/Value references must not acquire Part-only writes through shorthand.

The validator lowers attachment to a ProximityPrompt creation, Name assignment and parenting operation. It records a Part-to-prompt association and rejects duplicate attachment/interaction blocks. `interact` extends `EVENTS` and `EVENT_EMITTERS`; no second event architecture is introduced. Generation uses `Triggered` with an actual Player parameter, obtains a guarded invocation context and retains protected callbacks, per-player locking, cooldown/error recovery and source comments. Prompt-caused player effects recheck character/source validity after waits. Named manually created/found prompts can be handled directly without an implicit name-based search.

`StatDefinition`, `StatRead` and `StatWrite` are explicit IR nodes. Top-level declarations generate IntValue/NumberValue specs, one shared pair of PlayerAdded/PlayerRemoving subscriptions and existing-player initialization. No player is stored as a global “current player.” Operations receive the event/action context and update only that Player's stat. Definitions are capped at 16. Ordinary stats are whole numbers; numeric stats allow fractions. Reads lower to a locally declared numeric snapshot, keeping the existing expression parser and action semantics intact. Definitions must precede uses. Duplicate names/classes fail rather than creating competing leaderstats folders. Respawns retain Player stats; invalid delayed contexts cannot write them.

`backends/m3_runtime.py` extends the helper dependency registry. Whole frozen M1/M2 helper bodies remain unchanged. The selector merges the new fragments only for normal generation; explicitly supplied test registries keep their existing isolation. New helpers provide typed scalar writes, guarded parenting, checked lookup, bounded/deduplicated observations/connections, prompt contexts and leaderstat lifecycle. They call the original numeric/write/create/destroy guards. New connections have a fixed 256-active cap and release on destruction; accounting listeners remain subject to the existing live-object limit. Every referenced helper/state name must be declared in the dependency closure, including aliases declared with their shared state fragment.

Assistance keeps visible object classes with names, filters property/value suggestions, preserves Part numbering, recognizes stat-read locals and player-dependent actions, and exposes bilingual class/stat corrections and guide metadata. The browser adds only an example selector. Its output and example requests remain guarded against stale edits/language/selection changes. It does not run Roblox or manage projects/script types.

Focused tests are in `tests/test_m3.py`; the existing `roblox_m2_host.luau` was extended with disconnectable signals, tree queries/destruction, prompt/vector fixtures and Player lifecycle signals rather than replaced. The simulated vector/distance logic and lifecycle are test doubles. Run the full Python suite, catalog check, official Luau validation and all three editor scripts; [M3_ROBLOX_STUDIO.md](M3_ROBLOX_STUDIO.md) is the separate engine acceptance protocol.

Collections and functions were subsequently completed as described in section 14. The original A–C implementation/report remains useful history; use the sprint report for current evidence.

## 14. Continuation: collections, functions, scheduling and interop

The pipeline remains `packs → parser → existing IR → semantics → Luau generator/helper graph`. `expansion_pack.py` adds optional language-neutral schemas/messages; `expansion_semantics.py` plugs into the existing lexical walker; `backends/expansion_luau.py` supplies additive emitters; `backends/collection_runtime.py` extends helper selection. Original Action/Call and frozen M1/M2 helper bodies are preserved. No textual substitution or source execution is used. General operations (collections/functions/delays) and Roblox operations (property/prompt/interop policies) use distinct IR nodes even though this milestone has one backend.

`values.py` is the shared Pratt expression parser. Collection, Index, Length, Checked and Invoke nodes preserve types/evaluation order. Lists are dense 1-based arrays; dictionaries use text keys; Index results are generic `value` with checked narrowing. Metadata in weak-key runtime tables distinguishes list/dictionary and tracks entry counts. Collection aliases share references. Edits reject nil/cycles and consume operation budgets. Iteration snapshots keys/values once, preventing mutation from extending a traversal. Dictionary order is unspecified.

Function declarations retain signatures before walking their body for direct recursion, but forward/mutual recursion is unsupported. Parameters/locals use existing lexical variable slots. Conservative return-path analysis requires a returning else or a later unconditional return. Return finalizes active function-local parenting scopes without finalizing the caller's scopes. Invocation uses protected calls for depth cleanup, a 32-frame bound and the existing action-call counter. Player effects are rejected in function bodies; player-dependent actions remain supported. Existing static creation accounting remains conservative for expression calls; every generated creation still executes the runtime allocation/live/rate guards.

Delay nodes emit bounded `task.delay` closures. They retain the same invocation context so asynchronous work cannot refresh budgets, with 128 schedules per causal invocation and 256 outstanding callbacks per script. Errors release outstanding capacity. Returning functions keep captured locals alive. Delayed callbacks have their own lexical blocks and cannot return/break out of enclosing function/loop boundaries. Overlapping yielding calls conservatively share a recursion-depth counter as well as budgets.

Prompt events extend the same event registry with hold-start/stop signals. Handler deduplication keys include object identity and signal kind. Completion cooldown uses weak prompt metadata with an explicit nil test, preserving a configured zero. Default is still one second after body completion. All signals use the server prompt-context checks. PropertyRead/PropertyAccess nodes read only class-registry properties and return Color3/Vector3/Material/scalar types; vector writes validate each axis. Restoration is an ordinary write, not an atomic transaction.

`interop.py` is the small allowlist of parsed library calls, four services, three methods and property reads. ObjectRef retains a static class and stable ID. Native/Method/PropertyAccess/Evaluate are structured IR, not raw Luau. Arguments/results are checked; Destroy uses existing ownership/accounting and cannot destroy services. Extend signatures, runtime branches, ranges, pack guidance and rejection tests together. Collections/functions can carry approved references as generic values, but dynamic class selection is deliberately not available. Public try/catch, type aliases, require, arbitrary code, coroutines and extra backends remain future work.

Parser specificity is narrowly scoped: explicit RGB/literal colors beat stored-color fallbacks, explicit prepositions beat their optional variants, and collection removal beats the broad legacy destroy synonym. Other ambiguity remains an error. Optional article removal happens only in reference resolution after an exact name failed. Keyword matching may ignore accents; identifier/quoted-text matching never strips them. Pack metadata stores per-operation sentence forms, types, expression phrases and articles, leaving future human-language word order independent of English. No marketplace is implemented.

Assistance previews collection/function/native result types, recovers scoped parameters/locals, and preserves quotes in reference completions. The browser bundles reviewed bilingual `.nir` sources as package JSON via `tools/build_sprint_examples.py`; it keeps existing request/version/full-copy protections. Tests extend the existing host, with real standalone Luau syntax/runtime plus Edge UI checks. Run the commands in PROJECT_STATE and preserve the separate manual Studio protocol. Historical wheels were not rebuilt; source remains 0.4.0.
