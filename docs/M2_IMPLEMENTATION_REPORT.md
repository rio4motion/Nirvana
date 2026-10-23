# Nirvana M2 implementation report

Extended the existing compiler to generate interactive server-side Roblox programs. M1's parser rules, object identity behavior, CLI export/reverse behavior, tests and generated scenes remain supported. The flat M1 generator remains byte compatible. A baseline test exposed nondeterministic error selection from set iteration; validation now reports fields in sorted order.

Delivered numeric declarations and arithmetic, all six comparisons, not/and/or, nested if/otherwise/end, repeat, task timing, object destruction, and named actions with zero or one numeric parameter. English and Romanian define their literal words in JSON packs. Actions propagate the current event context and are checked for player requirements, including indirect calls.

Touch events identify actual player characters through ancestor traversal and Players:GetPlayerFromCharacter. Humanoids must be alive and belong to that current character. A weak-key per-player lock covers the body and a one-second cooldown. A protected callback reports errors and schedules release. Damage respects TakeDamage/ForceField behavior; healing clamps to MaxHealth and rechecks player/character/Humanoid identity after waits.

The shared IR carries numeric expressions, scoped bindings and nested statements with source lines. Semantic validation does not emit Roblox code. Object resolution is shared with M1 in `references.py`; M2 validation lives in `m2_semantics.py`. Backend runtime guards and an event-emitter registry are under `backends/`. M2 main objects/actions use tables to avoid accumulating hundreds of Luau locals; block-created objects remain invocation-local.

Examples: `examples/interactive_game.nir`, `interactive_game-ro.nir` and generated Luau. The red anchored platform at (0, 0.5, -14) damages by 20 and heals by 10 after two seconds. A separate numeric action/loop/condition exercise leaves score at 5 without changing gameplay. Testing procedure: `docs/M2_ROBLOX_STUDIO.md`.

Future tutorial foundation: `nirvana/data/instructions.json` contains 31 entries covering all command forms and logical topics, explanations, Romanian equivalents, bilingual compilable examples, Luau concepts and common mistakes. `tools/build_catalog.py --check` and tests detect drift. `nirvana explain` exposes this information without a graphical editor.

Verification: all 70 tests passed on CPython 3.12.14, including the unchanged 37 M1 tests and 13 standalone-Luau M2 runtime cases using simulated Roblox APIs/coroutines. Official Luau 0.742 compiled eleven syntax fixtures, including maximum declaration/nesting cases; the original two host scenes and catalog synchronization checks also passed. M1 demo files retain their original hashes.

Version 0.2.0 was installed in the editable workspace and as a clean offline wheel outside the source import path. That wheel compiled both M2 demo languages to byte-identical delivered outputs, loaded the instruction catalog for explain, and retained M1 reverse translation. Artifact: `dist/nirvana_lang-0.2.0-py3-none-any.whl`; hashes are recorded in `PROGRESS.md`.

M1 Studio execution was confirmed by the user. **M2 Studio execution has not been performed**; host fixtures are explicitly separate evidence.

Limits: numeric variables only; one optional numeric action parameter; definitions/events at the top level; no recursion, forward calls, return values or parenthesized conditions. References and declarations are lexical. Repeat/wait/numeric limits produce compile-time or source-line runtime diagnostics. Reverse translation remains the M1 subset. No M3, Nirvana Studio, live sync, unrelated-script edits, or additional events were added.
