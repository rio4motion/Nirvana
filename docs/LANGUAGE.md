# Current Nirvana language — 0.4.0 M3/M4 continuation

General typed Instances, prompts, session leaderstats, lists/dictionaries and typed functions with returns are implemented. Start with [M3_LANGUAGE.md](M3_LANGUAGE.md) and [M4_LANGUAGE.md](M4_LANGUAGE.md) for exact bilingual syntax, scheduling, natural forms and structured API access. Romanian without diacritics is the recommended documented style; diacritic keywords also work. The detailed reference below preserves the existing M1/M2 language.

The compiler extends the existing M1/M2 parser, resolver, IR and Luau backend. English and Romanian forms share semantics. Save UTF-8 files and select `--language ro` for Romanian. The original [M2 guide](M2_LANGUAGE.md) records the earlier subset. See [Language Intelligence](LANGUAGE_INTELLIGENCE.md) for shared definitions, synonyms, the popup guide and optional Part advice.

## Values and changing variables

| English | Romanian |
| --- | --- |
| `remember score as 0` | `reține score ca 0` |
| `set score to 0` | `setează score la 0` |
| `remember greeting as "Hello" .. "!"` | `reține greeting ca "Hello" .. "!"` |
| `remember enabled as true` | `reține enabled ca adevărat` |
| `set enabled to false` | `setează enabled la fals` |
| `show greeting` | `afișează greeting` |
| `increase score by 2 * 3` | `mărește score cu 2 * 3` |

A variable keeps its initial type: number, text, or boolean. Use `set` to replace its value and reset counters; use `remember` to declare it. Declarations are local to their block, may shadow outer variables, and cannot be repeated in the same block. `show` prints to Roblox Output. Text literals use JSON double quotes and escapes. `..` joins two strings; numbers are not automatically converted to text.

Arithmetic supports `+ - * / // % ^`, unary `+ -`, and parentheses, with finite results within ±1,000,000. Division/modulo by zero and invalid computed values report a source-line runtime error. `//` rounds division down. Powers and concatenation associate right: `2^3^2` means `2^(3^2)`. `-2^2` means `-(2^2)`.

Precedence from strongest to weakest: power; unary numeric signs; multiplication/division/modulo; addition/subtraction; concatenation; comparisons; logical not; logical and; logical or. Parentheses override this order. Expressions are limited to 256 lexical tokens and 64 recursive parsing levels so malformed input cannot exhaust the parser.

## Conditions and loops

Comparisons accept `==`, `~=`, `!=`, `>`, `<`, `>=`, `<=` and the existing localized phrases. English also accepts `is greater than`, `greater than`, `is less than`, `less than`. Both sides must have matching types. Numbers and text allow ordering; booleans allow equality/inequality. `and/or/not` (`și/sau/nu`) require booleans and short-circuit. Chained comparisons are not supported; combine comparisons with logical operators.

| English | Romanian |
| --- | --- |
| `if enabled and (score >= 3)` | `dacă enabled și (score >= 3)` |
| `otherwise if score < 0` | `altfel dacă score < 0` |
| `otherwise` | `altfel` |
| `while score < 3` | `cât timp score < 3` |
| `count index from 1 to 5` | `numără index de la 1 până la 5` |
| `repeat score + 1 times` | `repetă score + 1 ori` |
| `break` | `oprește bucla` |
| `continue` | `continuă bucla` |
| `end` | `sfârșit` |

Every opener needs its own end. An if can contain several else-if branches and one final otherwise. `count` counts upward, includes both bounds, and declares a local numeric counter. Bounds are single numeric literals or variables; compute expressions first. A reversed range runs zero times. Repeat counts and counted ranges allow at most 1000 iterations. A repeat expression is evaluated once when entering that loop; while reevaluates its condition each iteration. Break/continue affect the nearest loop; instructions following them in the same block are rejected as unreachable. Parts receive default parenting before loop exits.

Actions retain zero or one numeric parameter. Arguments now accept numeric expressions and receive type/bounds checks. Definitions must precede calls, remain at the top level, and cannot recurse. There are no return values or multi-parameter actions yet. Actions capture visible variables/objects by lexical identity. Player-dependent actions may only run inside a player contact event or another player-dependent action.

## Roblox support

These are explicit compiler/runtime integrations, not claims based only on producing syntactically valid Luau.

- Numeric variables work in existing position, size and RGB fields: `move box to x 4 0`, `size box to width 2 3`, `paint box rgb channel 0 255`. Use commas for full axis expressions: `move box to -1.5, x + 2, (x * 3)`. Literal/variable whitespace syntax stays compatible. Existing literal validation still applies when other axes are variables.
- `change box property transparency to 0.5` / `schimbă box proprietatea transparență la 0.5` changes a whitelisted property with type/range checking.

| English property | Romanian property | Accepted value |
| --- | --- | --- |
| `transparency` | `transparență` | number 0–1 |
| `reflectance` | `reflexie` | number 0–1 |
| `cancollide` | `coliziune` | boolean |
| `cantouch` | `atingere` | boolean |
| `canquery` | `interogare` | boolean |
| `castshadow` | `umbră` | boolean |
| `massless` | `fărămasă` | boolean |
| `material` | `material` | material word from the pack |

Materials: plastic/plastic, smoothplastic/plasticneted, neon/neon, wood/lemn, metal/metal, glass/sticlă, concrete/beton, brick/cărămidă, grass/iarbă, ice/gheață, slate/ardezie, sand/nisip. Materials are named constants, not general string variables.

`when player stops touching box` / `când jucătorul nu mai atinge box` adds `BasePart.TouchEnded`. It uses the existing living-player lookup, per-player handler lock, and one-second cooldown after the handler. Touched and TouchEnded blocks have independent locks. **TouchEnded is a body-part contact ending, not a whole-player region exit.** Neither event implements region occupancy. Normal engine touch behavior, including CanTouch, still applies. Player guards are rechecked for delayed damage/healing. No new external Roblox object lookup is introduced.

An unconditional destroy and recreation in the same lexical block gives the new object the reused name. Old numbered references retain old identities and safe late writes remain no-ops. Destruction inside a condition, loop, event, or action does not prove retirement in its caller/outer scope; repeated names can still be ambiguous there. Use a distinct name or numbered reference. This preserves existing static naming/scoping rules without guessing which runtime path executed.

## Resource safeguards and diagnostics

- 128 lexical creation slots, 32 variable/parameter declarations, 16 actions, 16 nested blocks.
- 10,000 total loop iterations and 10,000 action calls per main run or event invocation, shared with called actions. Waiting does not reset those budgets.
- 1024 successful part creations per invocation, even when earlier parts were destroyed; failed allocations do not consume creation/rate tokens.
- A script-wide token bucket: burst of 1024 creations, replenishing at 128 per second. Repeated/concurrent event handlers share it.
- At most 2048 live parts owned by one generated script. Destroying owned parts releases this capacity, including engine Destroying notifications. Unparented parts still count while tracked. Tracking can conservatively retain capacity if an unparented instance is garbage-collected without a Destroying notification.
- Static analysis rejects proven excessive creation counts through fixed repeats, counted loops and actions. Uncertain conditions and variable loops use runtime checks. Unused actions and optional paths are not rejected merely for containing large work.
- Text results are limited to 4096 UTF-8 bytes. The original source limits remain: 4096 characters per line, 128 whitespace tokens per statement and 1000 characters per token/literal.

These are beginner defaults; explicit bounded profiles/overrides are documented in [RESOURCES.md](RESOURCES.md). Budgets protect one generated script; they do not impose a global Roblox place quota or coordinate independently restarted script copies. The plain M1 emitter remains unchanged and is already limited to 128 flat creations.

Errors identify the source line, expected value/type, and a way to fix the input. Runtime checks use the selected language. Known externally destroyed objects produce an unavailable-object warning. Engine property rejection includes the property and engine exception without falsely asserting a specific cause. Writes to script-cleared identities preserve their prior safe no-op behavior. The reverse reader checks token kinds, so quoted `"false"` cannot become boolean `false`.

## Examples and boundaries

[English tour](../examples/language_tour.nir) and [Romanian tour](../examples/language_tour-ro.nir) produce equivalent IR and pass standalone Luau execution against simulated Roblox APIs. Original M1/M2 examples still compile. Real Roblox Studio execution of these extensions is unverified.

Modules, multi-file projects, first-class functions, arbitrary Roblox APIs and raw-Luau escapes remain unsupported. M3 collections/functions and bounded recursion are documented in [M3_LANGUAGE.md](M3_LANGUAGE.md); the closed typed interop registry is in [M4_LANGUAGE.md](M4_LANGUAGE.md). Reverse translation remains the documented M1 subset. The completion API/editor are described in [EDITOR.md](EDITOR.md).
