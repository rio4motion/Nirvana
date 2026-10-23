# Offline completion and editor demonstration

The 2026-10-17 [overnight sprint](OVERNIGHT_STABILITY_SPRINT.md) adds function-answer saving and its typed result symbols. Tab always inserts the configured indentation (four spaces by default); a selection indents each affected line. Shift+Tab removes up to one indentation level or an existing tab at the beginning of affected lines. A selection ending at the next line's start excludes that line. Enter or a click accepts autocomplete. Indentation is undoable and clears stale compiled output. This is a focused keyboard fix; Enter autoindent and block connectors remain separate plans.

Incomplete-statement hints now show their detailed message in the popup. Variable corrections target identifier tokens rather than matching text inside strings, comments or command words. Function-expression suggestions keep declared spelling and omit known incompatible return types. `node tools/verify_editor_overnight.cjs` checks capture, keyboard behavior, corrections, both Romanian spellings, clipboard output and refresh behavior in Edge.

Natural calls now use `run the function called f [with ...]` / `executa functia
numita f [cu ...]`. The shared grammar supplies recognition/guides, declared names
retain their spelling in completion, and argument suggestions use the declared
input type, including after commas. Validated unknown-name corrections and precise
input highlights use the existing diagnostics UI. Use bracketed lists for clear
comma boundaries. Standalone compact user-function calls compile too. See
[Clarity sprint 2](CLARITY_SPRINT_2.md); `node tools/verify_editor_calls.cjs` runs
18 focused Edge checks. That earlier sprint did not change indentation or Live Explain.

The 2026-10-16 [clarity sprint](CLARITY_SPRINT.md) adds natural function-header recognition, typed input symbols in scope, function-call suggestions, and specific missing-name/type/separator diagnostics. Both new header styles and natural dictionary entry assignment compile through the same editor endpoint. Simple/Intermediate Live Explain modes and block connector lines remain future plans in [the tracker](NIRVANA_FEATURE_TRACKER.md). Run `node tools/verify_editor_clarity.cjs` for the original 43 checks plus 13 focused clarity checks on a test-owned server; completion checks now use Enter in accordance with the approved Tab fix.

## M3/M4 continuation features

The example selector offers **Language basics**, **Interactive Score Button** and **Functions & interactive systems**, in English and Romanian. The systems example combines lists/dictionaries, typed functions, conditions, scheduling, hold events and score updates. Its Romanian source uses no diacritics. Select an example, then click Load example to replace the text. Changing the selector clears generated output; example requests are checked against source/language/selection changes before being applied.

Autocomplete includes the supported Instance class phrases, properties filtered by the visible object's class, prompt keys/properties, direct-child lookup and named stat operations. Stat names are suggested in player event/action contexts. New guides use the same bilingual command definitions as compilation and the catalog. Object class/name recovery remains conservative on incomplete source. Only Parts receive optional position/anchor advice; Folders and Values do not. Unsupported properties highlight the property token, and class-name misspellings offer optional range corrections. The server still validates the complete program before returning Luau.

Autocomplete also recovers list/dictionary variables, indexed assignment targets, function calls and local parameters, native call names and stored property values. Quoted references retain their quotes, including after optional `the`. Guides explain each new command in both languages with examples, limits and mistakes. The same parser/semantic validator checks browser compilation; invalid indexing clears output and highlights its source instruction. Context recovery on incomplete expressions remains conservative; completion is not a second compiler.

See [M3_LANGUAGE.md](M3_LANGUAGE.md), [M4_LANGUAGE.md](M4_LANGUAGE.md) and the [manual Studio protocol](M3_ROBLOX_STUDIO.md). No script-type selector, virtual Explorer or desktop app is introduced. The inspected baseline's output was a copyable preview, despite the historical report describing editing. This sprint makes it editable plain text after successful compilation. Copy uses the whole current draft. Manual edits are explicitly labelled **unchecked**, are not translated back to Nirvana, and clear on source/language/example changes or recompilation. The server never executes them. Full-copy and stale-output protections remain active. Identical in-flight assistance requests share a promise, preventing the typing timer from superseding an awaited analysis of unchanged source. Request/source/caret/language checks still reject stale responses. `tools/verify_editor_m3.cjs` runs 43 original plus 16 M3 checks; `verify_editor_stabilization.cjs` runs 25; `verify_editor_sprint.cjs` runs 25 new checks. Run sequentially because clipboard state is shared.

Run `.\nirvana.cmd editor` from the repository, then open `http://127.0.0.1:8765`. `--port` selects another local port. Stop with Ctrl+C. This is a small, working browser editor demonstration, not a Studio plugin or a full IDE. It does not load/save files or execute Luau. Copy code into a UTF-8 `.nir` file to use the normal CLI.

## Copy the complete generated program (0.4.0)

Click **Check & compile**, then **Copy Entire Luau** below the editor and beside the generated preview. This copies the complete successful result, including required runtime helpers and `-- Nirvana line X` comments. Scrolling or selecting a few preview lines does not limit what is copied. Confirmation appears next to the button; clipboard refusal reports a failure. Romanian labels and confirmation are also supported.

Editing source, accepting/undoing a correction, changing language, loading an example, or starting another compilation clears previous code and disables copying. A failed compilation, network error, or malformed response keeps output empty. Late responses for older source/language/requests are ignored. The output status is separate from live assistance so source validity cannot hide an outdated compilation. Unlike the browser, CLI builds preserve existing output files after errors; copy a disk file only after a successful build.

When coordinates contain multiword arithmetic, use commas: `move part number 1 to 0, height plus 5, 0`. Ambiguous comma-free expressions now receive a localized comma explanation and optional undoable edits. See the [Developer Handbook](DEVELOPER_HANDBOOK.md) for the cause and troubleshooting.

Suggestions appear automatically after typing or moving the caret. The compact popup sits above and to the right of the caret, clamps inside the editor, moves left near the right edge, and shrinks when space above is limited. The top runway keeps first-line suggestions above the text. Scrolling and resizing update its position; an off-screen caret hides it.

Use Up/Down to select, Enter or a click to accept, Escape to dismiss, and Ctrl+Z to undo an edit. Tab indents and Shift+Tab dedents, including while autocomplete is visible. Typing continues normally. Corrections are optional range edits; `increase healt by 10` can replace only `healt` with a visible `health` variable. The incorrect word is underlined and its explanation shares the completion popup. English and Romanian selection localizes commands, explanations, corrections and status text. Loading an example explicitly replaces the demo text. Refresh still reloads the demonstration; save drafts in a `.nir` file before refreshing.

## Reusable Python API

```python
from nirvana.assistance import assist

source = 'remember health as 100\nif health is gre'
result = assist(source, cursor=len(source), language='en')
# result['completions'] contains "greater than", with its edit and explanation.
```

Results include completions, diagnostics, visible symbols, language, cursor and a contextual `guide`. `selection_end` enables explanations of highlighted expression words/phrases; `limits` keeps assistance consistent with an explicitly configured compiler. Command completions carry their guide metadata. Optional Part diagnostics carry stable `id`/`fingerprint` values for dismissal. Each completion contains `label`, `insert_text`, exclusive `start`/`end`, `kind`, and `explanation`. Python offsets count Unicode code points. Applying `source[:start] + insert_text + source[end:]` changes only the requested range. Analysis never edits or executes code. Diagnostics have code, severity, message, range and optional correction edits.

The API walks the selected pack's shared command definitions, expanded recognition forms and vocabulary, reuses the expression parser for operator/type predictions, and uses compiler validation for errors. It recognizes lexical variables, action parameters, loop counters, objects, actions, block context, argument types, valid properties/materials and comparison phrases crossing the caret. Duplicate ambiguous names are excluded; player-dependent actions are offered in player-capable contexts. No separate command inventory or external AI service is maintained.

Live analysis currently reports the first compiler error plus unfinished-block hints and up to 12 optional contextual items. See [LANGUAGE_INTELLIGENCE.md](LANGUAGE_INTELLIGENCE.md) for guide details, duplicate-meaning corrections and conservative Part advice. Accepted edits use native undo; dismissed advice stays dismissed for unchanged relevant code during the page session. It closes draft blocks for analysis only, treats viable unfinished statements/quotes/parentheses as hints, and proposes close spellings without changing source. Symbol recovery is tolerant and conservative after invalid declarations; it does not infer runtime object availability. Full `nirvana check` remains authoritative. Expression limits and a 1 MiB source limit bound work; the server converts browser UTF-16 ranges, including emoji, to/from Python offsets.

## Local server and browser checks

The standard-library server binds only to `127.0.0.1`, serves whitelisted assets, checks request sizes/types, rejects foreign Origins, refuses an already-used port (avoiding stale Windows editor instances), and exposes `/api/assist`, `/api/example`, `/api/compile`. The compile endpoint returns Luau text and does not execute it or write files. Python/compiler/editor runtime dependencies remain empty.

Optional developer-only browser verification uses Playwright and installed Microsoft Edge:

```powershell
npm.cmd install --prefix .tools/editor-qa playwright --no-save --package-lock=false
.\nirvana.cmd editor
# In another terminal:
node tools/verify_editor.cjs
node tools/verify_editor_stabilization.cjs
node tools/verify_editor_m3.cjs
```

The original 43 checks exercise guide expansion, selected-word explanations, duplicate-meaning edits, optional contextual insertions, dismissal/undo, automatic popups, geometry, highlighting, keyboard/mouse acceptance, scrolling, narrow viewports, and Romanian assistance. The 25 stabilization checks cover complete copying, real clipboard text (Windows newlines normalized), stale/failing/reordered requests, localization, fallback/denial, inert HTML-like strings, and coordinate correction/undo. The stabilization script starts and stops its own temporary server; it writes the local clipboard during testing. Screenshots are stored under `.tools/editor-qa/`. These verify the local browser UI; Roblox Studio integration is not verified.
