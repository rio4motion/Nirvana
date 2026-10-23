# M3 Roblox systems, collections and functions

M3's Instances, prompts, session leaderstats, collections and typed return-value functions are implemented in Nirvana 0.4.0. Existing actions, variables, arithmetic, loops, touch events and numbered Part references remain supported. Romanian without diacritics is the recommended style; diacritic spellings also work. The browser remains a local demonstration without a desktop Explorer or script-type selection. See [M4_LANGUAGE.md](M4_LANGUAGE.md) for scheduling, configurable interactions, property snapshots, natural forms and the small API registry; [SPRINT_REPORT.md](SPRINT_REPORT.md) records evidence and limits.

An **Instance** is a Roblox object. A **class** describes what that object can do: a Part has a position, a Folder groups other objects, and an IntValue stores a whole number. A **property** is a setting on an object. Nirvana checks both the class and the value before generating a property write.

## 1. Create, refer to, parent, find and destroy objects

| English | Romanian |
| --- | --- |
| `create instance folder named GameData` | `creeaza obiect folder numit GameData` |
| `create instance int value named Score` | `creeaza obiect valoare intreaga numit Score` |
| `change Score property value to 0` | `schimba Score proprietatea valoare la 0` |
| `put Score inside GameData` | `include Score in GameData` |
| `put GameData inside serverstorage` | `include GameData in serverstorage` |
| `find folder named GameData in serverstorage as data` | `gaseste folder numit GameData in serverstorage ca data` |
| `destroy data` | `distruge data` |

These lines form a complete program when read down either column. `data` is the local compiler name for the found object; finding it does not change its Roblox Name or Parent. Destruction of a container also destroys its children in Roblox.

Supported classes and their beginner names:

| Roblox class | English class words | Romanian class words | Additional supported properties |
| --- | --- | --- | --- |
| Part | `part` | `piesă` | Existing size, position, color, anchor, material and physics commands |
| Folder | `folder` | `folder`, `dosar` | Name only |
| Model | `model` | `model` | Name only; no pivot or PrimaryPart commands |
| IntValue | `int value`, `integer value` | `valoare întreagă` | `value` / `valoare`: whole number |
| NumberValue | `number value` | `valoare numerică` | `value` / `valoare`: number, fractions allowed |
| BoolValue | `bool value`, `boolean value` | `valoare logică` | `value` / `valoare`: boolean |
| StringValue | `string value`, `text value` | `valoare text` | `value` / `valoare`: text |
| ProximityPrompt | `proximity prompt` | `interacțiune` | Prompt properties in section 2 |

The exact Roblox class names also work in either language, for example `creează obiect IntValue numit Score`. Class matching ignores case. Romanian command/class/property words support diacritics and no-diacritic spellings, such as `creeaza obiect valoare intreaga numit Score`. Names and quoted text retain their spelling. Quote names containing spaces.

Every class supports the existing rename command (`name data as "Other Data"` / `numește data ca "Other Data"`). The generic `name` / `nume` property also accepts a literal quoted name. Computed names are rejected so later references cannot silently change identity. Numbered/all/single Part references select **Parts only**, including when Folders or Values were created first. Internal IDs remain separate from displayed names.

Parenting means placing an object inside another object in Roblox Explorer. General objects can go inside a Part, Folder, Model, Workspace, ReplicatedStorage or ServerStorage. Value objects are not supported as containers. A ProximityPrompt must go inside a Part in this checkpoint. Self-parenting is rejected while compiling; ancestor cycles are rejected at runtime. Parenting into a missing/destroyed container stops that invocation with a source-line error.

Use `workspace`, `replicatedstorage` or `serverstorage` without quotes for the supported services. A quoted container name instead refers to a named object. Finding checks **direct children only**, with an exact Roblox name and exact class. Missing objects, duplicate names, or a different class produce a runtime error; there is no recursive search, indefinite wait or automatic creation. Name lookup is case-sensitive at runtime, even though ordinary compiler references retain their existing case-insensitive behavior.

New objects default to Workspace at the end of their lexical block, preserving existing Part behavior. An explicit parenting instruction runs immediately and suppresses that default. ProximityPrompts begin unparented until explicitly attached. If you want to find a just-created object in Workspace before block completion, first use `put GameData inside workspace`. Normally simply refer to the created name instead of finding it again.

Alternative forms include `make instance folder named GameData`, `place Score inside GameData`, and `find folder in serverstorage named GameData as data`. Romanian equivalents include `construiește obiect folder numit GameData`, `plasează Score în interiorul GameData`, and `găsește folder în serverstorage numit GameData ca data`. Existing property synonyms (`set`, `adjust`; `setează`) remain operation-scoped. No global word replacement is performed.

## 2. ProximityPrompt interactions

A **ProximityPrompt** displays an interaction near a Part. Roblox supplies the Player who activated its server-side `Triggered` event.

| English | Romanian |
| --- | --- |
| `attach an interaction prompt to ScoreButton` | `ataseaza o interactiune la ScoreButton` |
| `set interaction key of ScoreButton to E` | `seteaza tasta interactiunii pentru ScoreButton la E` |
| `configure prompt on ScoreButton property actiontext to "Press"` | `configureaza interactiunea pentru ScoreButton proprietatea textactiune la "Press"` |
| `configure prompt on ScoreButton property objecttext to "Button"` | `configureaza interactiunea pentru ScoreButton proprietatea textobiect la "Button"` |
| `configure prompt on ScoreButton property holdduration to 0.5` | `configureaza interactiunea pentru ScoreButton proprietatea durata la 0.5` |
| `configure prompt on ScoreButton property maxactivationdistance to 12` | `configureaza interactiunea pentru ScoreButton proprietatea distanta la 12` |
| `when player interacts with ScoreButton` | `cand jucatorul interactioneaza cu ScoreButton` |
| `    show "Pressed!"` | `    afiseaza "Pressed!"` |
| `end` | `sfarsit` |

Create and position the Part before these lines. Attachment creates one real ProximityPrompt named `Interaction` and parents it to the selected Part. Two attachments to the same Part, or two interaction blocks for the same prompt identity, are compile errors. Aliases discovered through separate runtime lookups also cannot register a second handler on the same prompt: the runtime reports the duplicate.

Alternative forms: `attach a prompt to ScoreButton`, `set interaction key on ScoreButton to E`, `configure interaction on ScoreButton property actiontext to "Press"`, `when player activates ScoreButton`. Romanian: `atașează un prompt la ScoreButton`, `setează tasta pentru ScoreButton la E`, `configurează promptul pentru ScoreButton proprietatea textacțiune la "Press"`, `când jucătorul activează ScoreButton`.

Use **attach / atașează**, not the illustrative specification wording `add / adaugă`. Those older arithmetic verbs already accept a general expression, so prompt attachment uses its own unambiguous verb.

| Prompt property: English / Romanian | Accepted value |
| --- | --- |
| `keyboardkeycode` / `tastă` | Unquoted letter A–Z, for example E |
| `actiontext` / `textacțiune` | Text up to 4096 UTF-8 bytes |
| `objecttext` / `textobiect` | Text up to 4096 UTF-8 bytes |
| `holdduration` / `durată` | Number 0–60 seconds |
| `maxactivationdistance` / `distanță` | Number 0–100 studs |
| `enabled` / `activat` | Boolean |
| `requireslineofsight` / `vizibilitate` | Boolean |

These numeric ranges and the key subset are Nirvana policy limits. Text/numbers/booleans may come from matching variables/expressions; the key is a literal enum choice. Named prompts created with `create instance proximity prompt named Press` can be parented with `put Press inside ScoreButton`, configured using `change Press property actiontext to "Press"`, and handled with `when player interacts with Press`. Part shorthand requires an attachment made by `attach`; it does not guess which pre-existing prompt a Part contains.

Handlers require a connected Player, the same living character/Humanoid, a HumanoidRootPart, an enabled prompt parented to a Part in Workspace, and server-observed distance within MaxActivationDistance. Completion has a per-player lock through the body and a configurable cooldown afterwards (default one second). Explicit zero releases immediately after the body finishes. Other players interact independently. Errors also release the lock. Destroying a prompt disconnects its handlers. Delayed score changes and prompt-triggered damage/healing recheck context/source validity. Hold-start/stop handlers and decimal HoldDuration are documented in [M4_LANGUAGE.md](M4_LANGUAGE.md).

HoldDuration and RequiresLineOfSight configure the normal Roblox interaction. Nirvana does not independently prove that a client held a key for that duration or perform an extra server raycast. The checks are bounded safeguards, not universal cheat prevention. See [Roblox's security guidance](https://create.roblox.com/docs/scripting/security/client-server-boundary) and [ProximityPrompt reference](https://create.roblox.com/docs/reference/engine/classes/ProximityPrompt).

## 3. Session-only leaderstats

Roblox displays values in a Folder named exactly `leaderstats` under each Player. Nirvana creates that folder and its numeric Value objects, initializes existing players, and subscribes once to joining/leaving players. Scores belong to Players, so character respawns keep the same session score. Leaving removes this script's owned stats; joining again starts fresh. Compatible pre-existing stats are reused without resetting their value. Conflicting classes or duplicate children are errors.

| English | Romanian |
| --- | --- |
| `create a leaderboard stat named Score starting at 0` | `creeaza o statistica numita Score pornind de la 0` |
| `create a numeric leaderboard stat named Time starting at 0.5` | `creeaza o statistica numerica numita Time pornind de la 0.5` |
| `set player stat Score to 20` | `seteaza scorul jucatorului Score la 20` |
| `increase player stat Score by 10` | `mareste scorul jucatorului Score cu 10` |
| `decrease player stat Score by 2` | `micsoreaza scorul jucatorului Score cu 2` |
| `reset player stat Score` | `reseteaza scorul jucatorului Score` |
| `read player's Score into current` | `citeste statistica Score a jucatorului in current` |
| `show current * 2` | `afiseaza current * 2` |

Declare stats at the top level, before actions/events that use them. At most 16 unique stats are supported. Starting values must be literal numbers. The ordinary form creates an IntValue and requires whole numbers; the numeric form creates a NumberValue and accepts fractions. Values/results stay within ±1,000,000. Increase/decrease amounts are nonnegative. Reset uses the declared start, not always zero.

Player operations belong inside a touch/interaction event or a player-dependent action. A player-dependent action is an action whose instructions need a Player; it can be called only where that Player is available. There is no arbitrary explicit-player selector in this checkpoint. Stat names must match the declaration exactly, including case. `read` declares a local numeric snapshot; later stat changes do not update that variable automatically. Use the snapshot in existing arithmetic and conditions.

Alternative declaration forms: `create an integer leaderboard stat named Score starting at 0`, `create a number leaderboard stat named Time starting at 0.5`; Romanian `creează o statistică întreagă numită Score pornind de la 0`. Ordinary action/call syntax is unchanged.

**No DataStore persistence is implemented.** These scores reset between sessions unless another system supplies persistence. Showing a score in the player list does not save it. Roblox convention: [In-experience leaderboards](https://create.roblox.com/docs/players/leaderboards).

## 4. Complete score button

The complete programs and complete generated Luau are delivered as:

- [English source](../examples/interactive_score_button.nir) and [Luau](../examples/interactive_score_button.luau).
- [Romanian source](../examples/interactive_score_button-ro.nir) and [Luau](../examples/interactive_score_button-ro.luau).

Each valid interaction adds ten only to that Player's Score. Wait until the one-second cooldown has ended before expecting another award. An interaction within that cooldown is deliberately ignored. Both programs use identical displayed text so their IR is equivalent; you may translate the quoted display strings for your own game.

The browser's example selector includes a shorter, complete score-button program in both languages. Compilation alone does not run it. Follow [M3_ROBLOX_STUDIO.md](M3_ROBLOX_STUDIO.md) for actual engine verification.

## 5. Common errors and boundaries

| Symptom | Meaning and fix |
| --- | --- |
| Folder cannot be anchored/colored | Those are Part properties. Use a Part, or change only Folder Name/Parent. |
| IntValue rejects 0.5 | Use a NumberValue/numeric stat, or supply a whole number. No conversion is performed. |
| Prompt target unavailable | Attach a prompt first, or refer to a named ProximityPrompt directly. |
| Unsupported key | Use an unquoted letter A–Z. Other enum keys are intentionally outside this subset. |
| Cannot use player's score at the top level | Put the operation inside a player event. There is no current Player during script setup. |
| A lookup cannot find a new object | Search is direct-child/exact-name and defaults parent only at block end. Explicitly parent first, or use its existing name. |
| No points after resetting during a wait | The old character context is invalid. Interact again with the new character. |
| A creation error mentions parts | Existing runtime setting/messages retain their compatible names, but all newly created Instances consume that budget. |
| Editor still shows the old command set | Restart the local Python server, refresh the browser, and check the workspace version. Historical wheels in dist are not updated by source edits. |

Unsupported: DataStores, Model/Attachment prompts, arbitrary engine properties/classes/services, client/module script selection, desktop Explorer, and multi-file projects. Reverse translation still supports only the documented M1 subset and rejects this generated runtime code.

## 6. Lists, arrays and dictionaries

A list is an ordered array: its first item is number **1**, matching Luau. A dictionary associates a text key, such as `"Coins"`, with a value. Both become real Luau tables with hidden runtime metadata to enforce Nirvana's rules.

| English | Romanian |
| --- | --- |
| `create a list named Enemies` | `creeaza o lista numita Enemies` |
| `append "Zombie" to Enemies` | `adauga elementul "Zombie" in Enemies` |
| `add "Skeleton" to Enemies` | `adauga "Skeleton" la Enemies` |
| `remember scores as [10, 20, 30]` | `retine scores ca [10, 20, 30]` |
| `remember scores as a list of 10, 20, 30` | `retine scores ca o lista de 10, 20, 30` |
| `show scores[2]` | `afiseaza scores[2]` |
| `set scores[2] to 25` | `seteaza scores[2] la 25` |
| `increase scores[2] by 5` | `mareste scores[2] cu 5` |
| `decrease scores[2] by 2` | `micsoreaza scores[2] cu 2` |
| `insert 15 at 2 in scores` | `insereaza 15 la 2 in scores` |
| `remove item 1 from scores` | `elimina elementul 1 din scores` |
| `show length of scores` | `afiseaza lungimea lui scores` |
| `create a dictionary named PlayerData` | `creeaza un dictionar numit PlayerData` |
| `set PlayerData["Coins"] to 100` | `seteaza PlayerData["Coins"] la 100` |
| `set the Coins entry in PlayerData to 100` | `seteaza intrarea Coins din PlayerData la 100` |
| `increase PlayerData["Coins"] by 25` | `mareste PlayerData["Coins"] cu 25` |
| `remove item "Coins" from PlayerData` | `elimina elementul "Coins" din PlayerData` |

Each column demonstrates supported commands; do not redeclare `scores` twice in the same scope. `[]` is an empty list and `{}` an empty dictionary. Use brackets for nested/argument values: `remember data as {"Coins": 100, "Items": ["Zombie", [1, 2]]}` then `set data["Items"][2][1] to 7`. The longer `a list of` form consumes comma-separated expressions, so brackets are clearer inside function arguments.

Lists may contain different supported types and nested collections. Dictionary keys must be text; duplicate keys fail. Index results have a generic value type until used: arithmetic/functions then check the actual type at runtime. No silent number/text conversion occurs. List indices must be whole numbers within existing entries; assignment cannot create gaps or extend a list. Append/insert extend it explicitly. Insertion accepts 1 through length+1, shifting later items; removal closes the gap. Dictionary assignment adds or replaces a key; increasing/decreasing/removing a missing key fails. Reading a missing key is an error, not an implicit nil. Indexed assignment has no space between the variable and first `[`, for example `scores[2]`.

`remember alias as scores` shares the same collection, including mutations. This is called reference semantics: both variables refer to one table, not independent copies. Assigning a new list to `alias` changes that variable's reference, not `scores`. Entries may change type; each later use checks compatibility. Collections cannot store nil or cycles. `remember missing as nil` and nil equality are supported separately; a variable's declared type stays fixed. `length` counts list items or dictionary entries, and counts UTF-8 bytes for text.

```nirvana
remember Enemies as ["Zombie", "Skeleton"]
for each enemy in Enemies
    print enemy
end
remember PlayerData as {"Coins": 100}
for every key key and value item in PlayerData
    show key .. ":"
    show item
end
```

```nirvana
retine Enemies ca ["Zombie", "Skeleton"]
pentru fiecare enemy in Enemies
    afiseaza enemy
sfarsit
retine PlayerData ca {"Coins": 100}
parcurge cheia key si valoarea item din PlayerData
    afiseaza key .. ":"
    afiseaza item
sfarsit
```

The key in a generic iteration has a generic type and is checked when concatenated with text. List iteration preserves order; dictionary order is unspecified. Iteration uses a shallow snapshot of the keys/values at loop entry. Appending/removing during the loop does not expand/change that traversal; nested collections remain shared references. The loop variables are local. `break` / `continue` work in these loops (`opreste bucla` / `continua bucla` in Romanian). Resource bounds apply to allocations, traversal and edits; see [RESOURCES.md](RESOURCES.md).

## 7. Functions with parameters and results

A function packages a calculation. Parameters are named inputs; `return` gives its result to the caller. The header declares each input's type and the result type, so mistakes can be explained before running when types are known.

```nirvana
function calculateDamage with number baseDamage, number multiplier returns number
    remember result as baseDamage times multiplier
    return result
end
remember finalDamage as calculateDamage(25, 1.5)
show finalDamage
```

```nirvana
functie calculateDamage cu numar baseDamage, numar multiplier returneaza numar
    retine result ca baseDamage ori multiplier
    returneaza result
sfarsit
retine finalDamage ca calculateDamage(25, 1.5)
afiseaza finalDamage
```

`define function` / `defineste functia` remain declaration alternatives. Function/parameter names are identifiers without spaces. Compact parameters are comma-separated and **typed**. Existing expression calls use parentheses; statement calls also have the natural forms below. Illustrative `calculate damage with 25 and 1.5` is not this grammar. Zero compact inputs: `function answer with none returns number` / `functie answer cu nimic returneaza numar`, called `answer()`. Result assignment uses `remember` / `retine` to declare a variable, `set` / `seteaza` to update an existing one.

Natural alternatives now express the same typed definition:

```nirvana
the function doubleNumber with a number called value returns a number
    return value * 2
end
```

The instruction-style header is `create a function called doubleNumber that takes a number called value and gives back a number`. Romanian: `functia doubleNumber cu un numar numit value returneaza un numar` or `creeaza o functie numita doubleNumber care primeste un numar numit value si returneaza un numar`. Separate natural inputs with commas or `and` / `si`; a final `, and` / `, si` is also supported. Articles apply only to type positions. For zero inputs, omit the input clause: `the function answer returns a number` or `create a function called answer that gives back a number`.

In a natural header, omitting the result clause explicitly means the existing `nil` result type and an implicit `return nil` on fallthrough. Thus `create a function called openDoor` and `create a function called greetPlayer that takes text called playerName` allow a body that only shows text. Use a natural statement call or `name(...)`; no implicit player context is supplied. `do name` still calls actions only. Existing `show name(...)` displays the result, including nil. Explicit result clauses, including explicit `nil`, still require returns on every path. See [the declaration rules](CLARITY_SPRINT.md), [call rules](CLARITY_SPRINT_2.md) and [bilingual example](../examples/natural_functions.nir).

Dictionary entry assignment also has a sentence alternative: `set the Bonus entry in settings to 1` / `seteaza intrarea Bonus din settings la 1`. The key is literal text, preserving case; quote spaces (`"Player Bonus"`) or a keyword that causes an overlap (`"to"`). Indexed reads and computed keys retain their existing notation.

Types: `number`, `text` (also `string`), `boolean`, `list`, `dictionary`, `value`, `nil`, `color`, `vector`, `material`. Romanian: `numar`, `text`, `logic`, `lista`, `dictionar`, `valoare`, `nil`, `culoare`, `vector`, `material`; canonical type identifiers also work. `value` accepts any supported value with runtime checks at typed uses. Collection parameters/returns share references, not copies:

```nirvana
function appendReward with list rewards, number amount returns list
    append amount to rewards
    return rewards
end
remember rewards as appendReward([10], 20)
show appendReward(rewards, 30)[3]
```

Romanian header/body: `functie appendReward cu lista rewards, numar amount returneaza lista`, `adauga elementul amount in rewards`, `returneaza rewards`, `sfarsit`. Call expressions are identical. Nested calls and immediate indexing of returned lists work. Arguments evaluate once, in written order. Every function path must return one compatible value; an if without a returning else is insufficient. Unreachable statements after return are errors. A return inside a loop still needs a guaranteed return after the loop because the compiler does not assume it executes.

Declare functions at the top level before calls. Direct self-recursion is allowed with a 32-frame limit and the shared call/operation budgets; forward/mutual recursion, nested declarations, first-class function values, default/variadic parameters and multiple returns are unsupported. Parameters and locals are lexical: names inside the function do not leak out, and outer variables can be captured/updated. Up to 16 functions and 16 parameters per function fit within the existing 32 total variable/parameter declaration slots. Returning finalizes implicit object parenting in the function's active blocks.

Functions do not inherit a current Player. Compute `reward()` in the function, then apply it with `increase player stat Score by reward()` inside the event. Player-dependent existing actions remain supported and retain their validation. `after` callbacks cannot return from their enclosing function. Concurrent yielding calls/callbacks share the originating invocation budgets, including a conservative shared recursion-depth counter.

Common errors: index 0 (start at 1); missing dictionary key (set it first); assigning beyond list length (append instead); text used in arithmetic (use actual numbers); missing function result (return on every path); unknown function (define before use); excessive recursion (add a stopping condition); local used after its block (declare in an enclosing scope). All report source lines; runtime diagnostics include English/Romanian text. The browser suggests collection variables, typed locals, calls and new commands, and its guide contains complete examples.

## 8. Run existing functions as sentences

```nirvana
create a function called greetPlayer that takes text called playerName
    show playerName
end

run the function called greetPlayer with "Alex"
```

| Compact statement | English sentence | Romanian sentence |
| --- | --- | --- |
| `openDoor()` | `run the function called openDoor` | `executa functia numita openDoor` |
| `greetPlayer("Alex")` | `run the function called greetPlayer with "Alex"` | `executa functia numita greetPlayer cu "Alex"` |
| `giveReward("Alex", 10)` | `run the function called giveReward with "Alex", 10` | `executa functia numita giveReward cu "Alex", 10` |

These rows require the corresponding functions to have been declared earlier.
Romanian diacritics also work: `execută funcția numită greetPlayer cu "Alex"`.
Declarations do not run their bodies. Each call executes once and discards its
result without printing it. To capture a result, use ordinary `remember result as
doubleNumber(5)` or the approved answer-saving sentence below. Actions remain separate.

Use commas between inputs. Boolean `and` / `și` retains its existing meaning.
Quoted commas and nested bracketed values stay inside their expressions. The old
`a list of` expression still consumes commas greedily: use `[1,2]` when passing a
list alongside another input. The same types, scope, recursion and resource limits
apply in statements and expressions. Standalone compact calls are newly accepted
in clarity sprint 2; older call expressions retain their behavior. See
[complete English calls](../examples/natural_calls.nir),
[Romanian calls](../examples/natural_calls-ro.nir) and
[validation/limitations](CLARITY_SPRINT_2.md).

## Saving a function's answer

```nirvana
create a function called doubleNumber that takes a number called value and gives back a number
    return value * 2
end

run the function called doubleNumber with 5 and save the answer as doubledValue
show doubledValue
```

This prints `10`. The answer-saving line has the same Remember/Invoke meaning as
`remember doubledValue as doubleNumber(5)`. It calls once, evaluates inputs once in
written order, and creates a new local variable with the existing result type.
An existing variable in the same scope is a duplicate declaration; use the existing
`set result to doubleNumber(5)` syntax for reassignment. Inner scopes may shadow an
outer declaration under the existing rules. No output is added by saving itself.

Zero inputs: `run the function called answer and save the answer as result`.
Multiple inputs: `run the function called addNumbers with 2, 3 and save the answer
as total`, after declaring those functions. Use commas, not `and`, between inputs.
The exact suffix `and save the answer as` is recognized outside strings and nested
values. Ordinary Boolean `and` remains an expression operator. Lists, dictionaries,
nested calls, quoted text and the existing greedy `a list of` meaning are preserved.

Romanian: `executa functia numita doubleNumber cu 5 si salveaza raspunsul ca
doubledValue`, or `execută funcția numită doubleNumber cu 5 și salvează răspunsul ca
doubledValue`. Keywords accept accents or no accents; identifiers and text retain
their spelling. These inline examples are each one source line.

A function declared to return `nil` has no answer to save, so this new sentence
reports that limitation. A plain call still runs it; `remember result as f()` still
explicitly stores nil under the old rules. A generic `value` result can contain nil
at runtime: answer saving preserves that existing generic type and does not promise
non-nil data. Use an explicit non-nil result type when a meaningful answer is required.
`save` means a local variable, with no permanent storage or DataStore operation.
See [overnight evidence](OVERNIGHT_STABILITY_SPRINT.md) and the bilingual
[answer examples](../examples/natural_answers.nir).
