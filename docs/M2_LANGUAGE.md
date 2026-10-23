# Nirvana M2: accepted language

This guide records the original v0.2.0 subset. For currently supported values, expressions, loops, Part properties and events, use the [current language guide](LANGUAGE.md). The limits and exclusions below describe that earlier delivery.

M2 extends the M1 grammar rather than replacing it. All existing programs and the M1 export/reverse subset remain supported. New programs use the same IR with structured statements and source lines. No network service or AI is involved in compilation.

## Numeric logic

| English | Romanian |
| --- | --- |
| `remember score as 0` | `reține score ca 0` |
| `increase score by 10` | `mărește score cu 10` |
| `decrease score by 5` | `micșorează score cu 5` |
| `if score is above 0` | `dacă score este peste 0` |
| `otherwise` | `altfel` |
| `end` | `sfârșit` |
| `repeat 5 times` | `repetă 5 ori` |
| `wait 2 seconds` | `așteaptă 2 secunde` |
| `destroy danger` | `distruge danger` |

Numbers may be literals or previously remembered names in declarations, arithmetic amounts, conditions, waits, action arguments, and damage/healing amounts. Repeat counts are integer literals. M1 size/position/RGB fields still take literal numbers. M2 supports numeric variables; strings, boolean variables, free-form expressions, multiplication and division are outside this milestone.

Names use one identifier (letters, underscores, then optional digits; Romanian Unicode letters work). Names are case insensitive. Logical keywords cannot be names. Declarations inside blocks are local to those blocks; they may shadow an outer name. Increasing/decreasing an outer name changes that outer value. Duplicate declarations in one block are rejected. An action parameter is local to the action invocation.

| Meaning | English accepted phrases | Romanian accepted phrases |
| --- | --- | --- |
| equal | `is equal to`, `equal to` | `este egal cu`, `egal cu` |
| not equal | `is not equal to`, `not equal to` | `nu este egal cu`, `diferit de` |
| greater | `is above`, `above` | `este peste`, `peste` |
| smaller | `is below`, `below` | `este sub`, `sub` |
| greater or equal | `is at least`, `at least` | `este cel puțin`, `cel puțin` |
| smaller or equal | `is at most`, `at most` | `este cel mult`, `cel mult` |

Combine comparisons with `and` / `or` / `not`, or `și` / `sau` / `nu`. Precedence is comparison, then `not`, then `and`, then `or`. For example:

```nirvana
remember score as 0
repeat 5 times
    increase score by 2
end
if score is equal to 10 and not score is below 0
    decrease score by 5
otherwise
    increase score by 1
end
```

This leaves score at 5. Indentation helps reading; `end` determines nesting. Every if, repeat, action and event needs its own end. There is one optional otherwise directly inside an if. Parenthesized conditions are outside M2; use nested if blocks for other grouping.

## Actions

```nirvana
remember score as 0
action award with amount
    increase score by amount
end
do award with 10
```

Romanian: `acțiune award cu amount` … `sfârșit`, then `execută award cu 10`. Omit `with amount` / `cu amount` and the call argument for a parameterless action. Actions have zero or one numeric parameter. Define actions at the top level before calling them. Forward calls, recursive calls, return values, and nested definitions are outside M2.

An action can use variables and objects visible when it is defined. Actions containing damage/healing, including indirectly through other actions, can only be called within a player event. The event's current player context follows action calls, waits and nested blocks; it is never a global “last touching player.”

## Touch events

```nirvana
when player touches danger
    damage player by 20
    wait 2 seconds
    heal player by 10
end
```

```nirvana
când jucătorul atinge danger
    rănește jucătorul cu 20
    așteaptă 2 secunde
    vindecă jucătorul cu 10
sfârșit
```

Register events at the top level. Event bodies support nested conditions, loops, remembered numbers, action calls, object commands and waits. Only player touch events are implemented. An `all parts` event selects the currently visible created parts and shares its per-player lock across that event's selected parts. Separate event blocks have separate locks.

The server walks up the touching BasePart's ancestors to identify an actual player character through Players, then finds its living Humanoid. NPCs, loose objects, missing Humanoids, and dead characters are ignored. Each player stays locked throughout the handler body and for one second after it finishes. Other players run independently. An error is reported to Output and still schedules lock release.

Damage uses `Humanoid:TakeDamage`, so Roblox ForceFields are respected. Healing caps at MaxHealth. After a wait, the original player/character/Humanoid relationship is checked again; departed, respawned, destroyed or dead characters are not healed or revived. A new character does not inherit an old pending heal.

This is a touch reaction with a cooldown, not a timer that damages a stationary player forever or a once-until-exit trigger. New physical contacts after the lock expires can trigger again. `task.wait` follows Roblox scheduling, so two seconds is a requested minimum delay rather than a hard real-time deadline.

## Objects and limits

M1 instructions work inside conditions, repeats, events and actions. Parts created inside a block have local reference aliases; use them within that block. Each loop iteration/action/event invocation creates fresh parts for those declarations. `all parts` selects creations visible in the current lexical block and its enclosing blocks; it does not search previous invocations or Workspace. Renaming inside a block changes the displayed Name but its new reference alias stays within that block. Existing outer aliases continue to refer to the same identity.

Script-destroyed object references are cleared; later property writes to those cleared identities are skipped safely. Property writes to externally unavailable objects are protected and report failures to Output. Destroying a platform stops new contacts; an already running handler can finish healing its still-valid player. Default parenting happens at the end of each creation's block, unless that block explicitly places it or creates it without a parent. Place gameplay parts before registering events for clear setup order, as the demo does.

- Up to 128 lexical part creation slots per source program. Loops/actions can create multiple runtime instances from a slot; 128 is not a live-instance cap.
- Up to 32 numeric declarations, including parameters, and 16 named actions; up to 16 nested blocks.
- Repeat literals: 0–1000. A main run or individual event invocation has a shared budget of 10000 total loop iterations, including called actions. Exceeding it reports an error.
- Numeric values and results: finite and within ±1,000,000. Arithmetic, damage and healing amounts: 0–1,000,000. Waits: 0–3600 seconds. Literal violations are compile errors; invalid computed values produce source-line runtime errors.

Source locations survive into the IR and generated comments/runtime errors. Unknown variables, unfinished blocks, unsupported events, invalid comparisons, bad action arguments and incorrect nesting fail compilation before output is written. Compile-time messages follow the selected pack; generated runtime warnings currently use English.

## Catalog and help

[`nirvana/data/instructions.json`](../nirvana/data/instructions.json) contains 31 entries: all 29 command forms plus comparison/logical topics. Each has canonical English, explanation, Romanian equivalent, compilable examples in both languages, Luau concept, and common mistakes. It is suitable for future Academy/autocomplete/help clients; no graphical tutorial is included.

```powershell
.\nirvana.cmd explain "when player touches danger"
.\nirvana.cmd explain "dacă score este peste 0" --language ro
.\nirvana.cmd explain comparisons
.\nirvana.cmd explain logic
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check
```

The catalog is generated from bundled grammar plus educational metadata in `tools/build_catalog.py`. Tests verify every rule is cataloged and both languages' examples compile to equivalent IR. After changing grammar/metadata, regenerate it with `tools/build_catalog.py`. Explain describes grammar; use check to validate references and complete programs. M2 control-flow Luau reverse translation is outside this milestone; unsupported code still fails explicitly instead of being discarded.
