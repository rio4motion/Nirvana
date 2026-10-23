# Nirvana — v0.4.0

An offline, beginner-first programming language that compiles structured English or Romanian sentences into Roblox Luau. This is a working compiler with a shared IR and deterministic, validated commands. It uses no AI service and has no runtime dependencies beyond Python 3.12 or newer.

The [clarity sprint](docs/CLARITY_SPRINT.md) adds natural function headers such as `create a function called doubleNumber that takes a number called value and gives back a number`, plus `set the Bonus entry in settings to 1`. Existing syntax remains supported. Try the [English](examples/natural_functions.nir) and [Romanian](examples/natural_functions-ro.nir) examples; consult the [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md) and [next task](NEXT_STEPS.md) for exact status. New syntax is tested in the compiler, standalone Luau and browser; Roblox Studio verification remains outstanding.

[Clarity sprint 2](docs/CLARITY_SPRINT_2.md) adds `run the function called openDoor` and `run the function called greetPlayer with "Alex"`, with comma-separated inputs when needed. Romanian uses `executa functia numita ... [cu ...]`, also accepting diacritics. Standalone compact calls such as `openDoor()` now work too. Both statement forms execute the function once and discard its result without automatically printing nil. Try the complete [English](examples/natural_calls.nir) and [Romanian](examples/natural_calls-ro.nir) call examples.

The [overnight stability sprint](docs/OVERNIGHT_STABILITY_SPRINT.md) adds the approved sentence `run the function called doubleNumber with 5 and save the answer as doubledValue`. It declares a local variable holding the returned value, just like `remember doubledValue as doubleNumber(5)`. Zero and multiple inputs work too; separate inputs with commas. Romanian: `executa functia numita doubleNumber cu 5 si salveaza raspunsul ca doubledValue`, also with diacritics. Functions declared to return nil explain that there is no answer to save; explicit compact nil storage remains supported. Try [English](examples/natural_answers.nir) or [Romanian](examples/natural_answers-ro.nir). Saving an answer does not persist data.

Nirvana 0.4.0 now includes bounded lists/dictionaries, typed functions with results, nested scheduling, configurable prompt cooldowns/hold events, property snapshots and structured API calls. Typed Instances, session leaderstats, existing actions/conditions/loops and the bilingual browser editor are preserved. Start with the [Developer Handbook](docs/DEVELOPER_HANDBOOK.md), [M3 language guide](docs/M3_LANGUAGE.md), [M4 syntax](docs/M4_LANGUAGE.md), [sprint report](docs/SPRINT_REPORT.md), and [continuation state](PROJECT_STATE.md). The [Luau checklist audit](docs/LUAU_COMPATIBILITY.md) separates language coverage from Roblox API coverage. Earlier stabilization reports retain historical measurements.

Nirvana supports typed number/text/boolean variables, reassignment, arithmetic expressions, grouped conditions, else-if, repeat/while/counted loops, break/continue, reusable actions, guarded player contact events, and validated Part properties. Existing M1/M2 programs and CLI commands remain supported. See the [current language guide](docs/LANGUAGE.md), [editor demonstration](docs/EDITOR.md), and [interactive Studio guide](docs/M2_ROBLOX_STUDIO.md).

The local editor provides automatic, grammar-aware completions, a built-in Language Guide, contextual Part advice and optional range corrections in English and Romanian. Operation-scoped synonyms and natural sentence variations share the compiler’s command definitions; see [Language Intelligence](docs/LANGUAGE_INTELLIGENCE.md). Resource safeguards have [explicit bounded profiles](docs/RESOURCES.md). Its popup appears above the caret; Enter or a click accepts, Tab indents, Shift+Tab dedents, arrows navigate, Escape dismisses, and Ctrl+Z undoes edits. Run:

```powershell
.\nirvana.cmd editor
```

Open `http://127.0.0.1:8765`. The editor uses only this computer and does not execute generated Luau. [Language-tour examples](examples/language_tour.nir) demonstrate typed values/control flow. New [English](examples/language_intelligence.nir) and [Romanian](examples/language_intelligence-ro.nir) intelligence examples demonstrate alternative phrasing and position expressions.

After successful compilation, use **Copy Entire Luau** beside the generated preview. It copies all helpers and instructions regardless of scrolling or selection, then confirms success. Editing or failed compilation clears previous output and disables copying; compile again before using it. Restart an already-running editor server after upgrading.

```powershell
.\nirvana.cmd check examples\interactive_game.nir
.\nirvana.cmd build examples\interactive_game.nir --target luau
Get-Content -Raw -Encoding UTF8 examples\interactive_game.luau | Set-Clipboard
.\nirvana.cmd explain "when player touches danger"
```

Paste into a new server Script under ServerScriptService and press Play. The accessible red platform damages the touching player by 20, waits two seconds, then heals that same living character by 10. A per-player lock prevents repeated hits while the body runs and for one second afterward. Wait for Roblox's spawn ForceField to disappear when testing damage.

## Try it now on Windows

The generated [five-part demo](examples/demo.luau) is ready to paste into Roblox Studio. Follow [the Studio guide](docs/ROBLOX_STUDIO.md).

To edit and compile your own program, open PowerShell in `E:\Nirvana`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\nirvana.cmd check examples\demo.nir
.\nirvana.cmd build examples\demo.nir --target luau
Get-Content -Raw -Encoding UTF8 examples\demo.luau | Set-Clipboard
```

Setup uses Python 3.12 via `uv` if available, or `py -3.12`. Otherwise install [Python 3.12 for Windows](https://www.python.org/downloads/windows/) first. Setup may download installation tools; compilation itself works offline.

If Python 3.12 is already installed, no package installation is necessary when running from this folder:

```powershell
py -3.12 -m nirvana build examples\demo.nir --target luau
```

After setup, the standard `nirvana` command is available in `.venv\Scripts`. To use it directly in the current PowerShell session:

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
nirvana build examples\hello.nir --target luau
nirvana build examples\hello.nir --target luau --out game.luau
nirvana check examples\hello.nir
nirvana translate examples\reverse-input.luau --to nirvana
```

The Windows wrapper `.\nirvana.cmd` accepts the same arguments. Default outputs are beside the input with `.luau` or `.nir` extensions. Successful builds replace the chosen output file atomically. Errors leave it untouched; using the input file as output is rejected. Exit status is `0` on success, `1` for compile/file errors, `2` for invalid CLI arguments.

## Write Nirvana

```nirvana
build a part called house
color house green
size house to 8 8 8
move house to -16 4 -20
anchor house
place house in workspace
```

```powershell
.\nirvana.cmd build examples\casa.nir --language ro
```

```nirvana
creează o piesă numită casă
colorează casa în verde
pune casa în workspace
```

Select a language explicitly with `--language en` (default) or `--language ro`. Save `.nir` files as UTF-8. Each nonblank line is one instruction; `#` starts a comment outside a quoted name. Keywords and references are case insensitive; names retain their original spelling and Unicode in Roblox. Multiword names use JSON-style double quotes, such as `"My house"`.

| English | Romanian |
| --- | --- |
| `build a part` | `creează o piesă` |
| `build a part called house` | `creează o piesă numită casă` |
| `build 5 parts` | `creează 5 piese` |
| `color house green` | `colorează casa în verde` |
| `color all parts blue` | `colorează toate piesele în albastru` |
| `place house in workspace` | `pune casa în workspace` |
| `size house to 4 6 8` | `dimensionează casa la 4 6 8` |
| `move house to -10 4 0` | `mută casa la -10 4 0` |
| `anchor house` / `unanchor house` | `ancorează casa` / `dezancorează casa` |
| `paint house rgb 12 34 56` | `pictează casa rgb 12 34 56` |
| `name the part as tower` | `numește piesa ca turn` |

Colors: green, blue, red, yellow, white, black, orange, purple, pink, gray. Romanian: verde, albastru, roșu, galben, alb, negru, portocaliu, mov, roz, gri. Use `paint … rgb` for other integer RGB values.

## Predictable behavior

The Part rules below describe the original subset. M3 adds explicit typed object lookup; a Part found by a program participates in its visible Part references. Folders, Models, Value objects and prompts never consume numbered Part positions. See [M3 syntax and boundaries](docs/M3_LANGUAGE.md) for general object behavior.

- Objects are real `Part` instances. Unnamed parts retain `Name = "Part"`; internal identifiers are separate, safe Luau locals.
- `all parts` selects only parts created earlier by this program. It never searches or changes pre-existing Workspace objects.
- A name selects a unique, currently named object. Renaming removes its old name from later references. Duplicate live names are ambiguous. After an unconditional same-block destroy/recreate, the name selects the new object; numbered references keep their original identities. Conditional destruction remains conservative; see the language guide.
- `the part` requires exactly one created part. With multiple parts, use `part number 1`, `part number 2`, and so on, in creation order. Romanian uses `piesa` and `piesa numărul 1`.
- A quoted reference bypasses selectors and Romanian suffix aliases. For example, `color "all parts" green` selects an object literally named `all parts`. Duplicate normalized names still require numbered references.
- Romanian adds the reference alias `ă` → `a` at the end of a name, so `casa` can refer to `casă`. It does not strip accents generally. Ambiguous aliases produce an error.
- Explicit instructions execute in source order. At the end, each part without any explicit placement is automatically parented to Workspace. No implicit positioning, naming, coloring, or anchoring is added.
- To keep a part unparented, use `build a part without a parent` or `build a part called house without a parent`. Romanian: `creează o piesă fără părinte` / `creează o piesă numită casă fără părinte`.
- Quantities: 1–128; at most 128 lexical creation slots per program. Loops/actions may instantiate a slot repeatedly, with runtime creation, rate and live-instance budgets. Sizes: 0.001–2048 studs per axis. Positions: finite numbers within ±1,000,000. RGB: integers 0–255. Axis values can be numeric variables; separate full expressions with commas, such as `move box to 0, height + 2, 0`. Names: 1–128 characters without control characters.

Five unnamed parts start at Roblox's default position and overlap. The demo explicitly positions and anchors its five parts so you can see them separately.

M2 introduces lexical blocks: declarations created inside a block are referenced within that block, while inherited references retain their identities. See the M2 guide for scoping, numeric limits, the shared repetition budget, and action/player context rules. Parts unplaced in a block receive default parenting at that block's end.

## Translate supported Luau back

```powershell
.\nirvana.cmd translate examples\demo.luau --to nirvana --out roundtrip.nir
.\nirvana.cmd translate examples\demo.luau --to nirvana --language ro --out roundtrip-ro.nir
```

The reader tokenizes and structurally parses local `Instance.new("Part")` creation and direct Name, Color, Parent, Size, Position, and Anchored assignments. It supports `Color3.fromRGB`, `Vector3.new`, `workspace` / `game.Workspace`, and an optional Workspace constructor parent. Comments and semicolons are accepted; comments and formatting are not reproduced.

Reverse translation remains the M1 subset. M2-generated control-flow/event code is explicitly rejected by the reverse reader; it is never silently reduced to object creation.

The output uses numbered references when needed to preserve object identity, even for unnamed or identically named parts. An unparented input stays unparented. Unsupported statements, expressions, properties, escapes, or API shadowing stop translation with a line diagnostic; no meaningful code is silently discarded. Loops, functions, arbitrary expressions, additional object classes, `Color3.new`, and general Luau decompilation are outside v0.1.

## Development and verification

Run every automated check with one command. Add `--browser` to include the Edge
editor suites, which use the clipboard. Logs go to `.tools/checks/`. See
[AGENTS.md](AGENTS.md#running-tests).

```powershell
.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py
```

Individual checks:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools\verify_luau.py
.\.venv\Scripts\python.exe tools\build_catalog.py --check
```

See [validation details](docs/VALIDATION.md), [language-pack specification](docs/LANGUAGE_PACKS.md), [implementation report](docs/IMPLEMENTATION_REPORT.md), and [progress](PROGRESS.md).

The user confirmed the M1 five-part scene executed correctly in Roblox Studio. M2 has compiler, syntax and simulated event validation. **M2 Roblox Studio execution remains unverified.** Follow the interactive Studio guide to confirm it in the engine.

## Architecture

```text
English/Romanian JSON pack → generic parser → semantic resolver → shared ordered IR
                                                               ↓
                                                         Luau generator

Supported Luau → tokenizer + structural reader → shared IR → pack-driven Nirvana writer
```

`nirvana/compiler.py` exposes `compile_ir`, `compile_source`, and `translate_luau`. `language_pack.py` validates data-only packs; `parser.py` contains no English grammar. `semantics.py` owns references and value constraints. `ir.py` contains immutable Create/SetProperty operations with stable IDs and source lines. `backends/` is the independent target registry. Only Luau is implemented. Studio synchronization and other backends are deferred.

The structured IR includes typed expressions, lexical bindings and nested statement bodies. `values.py` parses expressions; `m2_semantics.py` validates them independently of target APIs. `backends/m2_luau.py` emits them through the existing event registry; `backends/roblox_runtime.py` owns runtime guards. Numeric-only programs omit player services. Flat M1 programs retain their original emitter and byte-compatible generated format, including its legacy v0.1 header. `assistance.py` reuses packs, expression parsing and compiler validation; the machine-readable instruction catalog is `nirvana/data/instructions.json`.
