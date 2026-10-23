# M4 gameplay logic, natural sentences and API access

These features are implemented in the existing Nirvana compiler. Use the [M3 guide](M3_LANGUAGE.md) for collections/functions and [systems example](../examples/systems_sprint.nir) for a complete program. Romanian examples use no diacritics; equivalent diacritic keywords also work. Names and quoted text are preserved.

## Conditions and precedence

```nirvana
remember health as 40
if health is less than 25
    print "Critical health"
else if health is less than 50
    print "Low health"
else
    print "Healthy"
end
```

```nirvana
retine health ca 40
daca health < 25
    afiseaza "Critical health"
altfel daca health < 50
    afiseaza "Low health"
altfel
    afiseaza "Healthy"
sfarsit
```

Conditions, comparisons and boolean operators already existed at the starting checkpoint; this sprint adds combined regression evidence. `otherwise` / `otherwise if` remain alternatives to `else` / `else if`. Nest blocks and close each with `end` / `sfarsit`. Operators include `==`, `~=`, `!=`, `<`, `>`, `<=`, `>=`; use matching types. Ordered comparisons accept numbers or text. `and`, `or`, `not` correspond to `si`, `sau`, `nu`.

From strongest to weakest: indexing/calls, exponentiation, numeric unary signs, multiplication/division/floor division/modulo, addition/subtraction, text concatenation, comparisons, `not`, `and`, `or`. Parentheses override precedence. Exponentiation and concatenation associate to the right. `and` and `or` accept booleans and short-circuit: the right expression is skipped when the left decides the answer. `if false and expensive()` never calls `expensive`. Nirvana does not adopt Luau's general truthiness or operand-returning `and`/`or` behavior. Division, floor division and modulo reject zero denominators.

## Waiting and scheduling

| English | Romanian |
| --- | --- |
| `wait 0.5 seconds` | `asteapta 0.5 secunde` |
| `after 3 seconds` … `end` | `dupa 3 secunde` … `sfarsit` |

```nirvana
after 0.5 seconds
    show "Later"
    after 0.25 seconds
        show "Later still"
    end
end
show "Now"
```

`wait` uses `task.wait`: it pauses the current execution and lets other Roblox tasks run. `after` uses `task.delay`: it schedules a callback (a block Roblox will call later), then continues immediately. Zero means a later scheduler turn, not a synchronous call. Durations are finite numbers from 0 to 3600, including decimals and numeric expressions. They are minimum scheduling delays, not exact clock guarantees.

Inside a function, scheduled code keeps access to parameters/locals after the function returns. Inside an event it keeps the originating player context. Reads of captured variables see their current values when the callback runs, unless you explicitly saved a separate local snapshot. Budgets are inherited, not refreshed. A callback cannot return from its enclosing function or break/continue its enclosing loop. Callback errors are reported and pending capacity is released; they do not undo earlier effects or throw into an already finished caller. Player effects recheck context after a delay, including departure/respawn/destruction. Scheduled ordinary output can still run after the player departs.

## Prompt cooldowns and holding

Attach a prompt before using Part shorthand. A named ProximityPrompt can be addressed directly.

| English | Romanian |
| --- | --- |
| `set interaction cooldown of Door to 3 seconds` | `seteaza pauza interactiunii pentru Door la 3 secunde` |
| `set interaction hold duration of Door to 1.5 seconds` | `seteaza durata interactiunii pentru Door la 1.5 secunde` |
| `when player starts holding interaction on Door` | `cand jucatorul incepe sa tina interactiunea pentru Door` |
| `when player stops holding interaction on Door` | `cand jucatorul inceteaza sa tina interactiunea pentru Door` |
| `when player interacts with Door` | `cand jucatorul interactioneaza cu Door` |

Close each event with `end` / `sfarsit`. The corresponding server signals are `PromptButtonHoldBegan`, `PromptButtonHoldEnded`, and `Triggered`. Completion remains the existing `interact` operation. All three obtain a validated player context and reject duplicate handlers for the same object/signal. Hold handlers can read/change that player's stats. They use independent per-player locks through their own body and have no timed completion cooldown.

Completion cooldown defaults to **one second after the handler finishes**, preserving existing scripts. Configure 0–3600 seconds. Zero explicitly releases the lock as soon as the handler finishes, including recovery after an error; a yielding handler remains locked while running. A separate `after` callback does not extend that lock. Other players have independent locks. This is not a global button lock, and changing the setting does not reschedule a cooldown already in progress. HoldDuration is a separate engine setting, 0–60 seconds.

Server guards check player membership, a living current character/root, enabled prompt, Part parenting under Workspace, and distance. Roblox hold notifications alone do not enforce these conditions, so Nirvana applies its own guards. They do not independently prove elapsed holding time or raycast line of sight. See the [official ProximityPrompt API](https://create.roblox.com/docs/reference/engine/classes/ProximityPrompt) and [client/server security guidance](https://create.roblox.com/docs/scripting/security/client-server-boundary).

## Reading and restoring properties

```nirvana
create a part named Door
remember originalColor as color of Door
remember originalMaterial as material of Door
remember originalPosition as position of Door
color Door green
change Door material to neon
wait 2 seconds
color Door originalColor
change Door material to originalMaterial
change Door property position to originalPosition
```

Romanian equivalents: `retine originalColor ca culoarea lui Door`, `retine originalMaterial ca materialul lui Door`, `coloreaza Door verde`, `schimba Door material la neon`, `asteapta 2 secunde`, `coloreaza Door originalColor`, `schimba Door material la originalMaterial`.

Use `property of name` / `proprietate lui nume` for registry-supported properties on one named object, including a quoted name. This expression does not accept numbered selections or optional articles; command references do. `read_property(object("Door"), "Position")` is the structured alternative. Read values carry their real type: Color3 is a color, Vector3 is a three-coordinate vector, and Material is an enum (a Roblox named choice). Numeric/text/boolean properties stay those types. Reading an unavailable/destroyed object fails with a source line. Writes retain class/range validation.

Materials: Plastic, SmoothPlastic, Neon, Wood, Metal, Glass, Concrete, Brick, Grass, Ice, Slate, Sand. Friendly lower-case pack words work in material commands. `material("Neon")` uses an exact Roblox enum name. **Studs is a surface type and is rejected as a material.** Colors can also come from `rgb(20, 160, 220)`; coordinates from `vector3(0, 5, 0)`.

Property snapshots are ordinary values, not transactions. Two players modifying a shared Part can overwrite one another; later restoration writes its saved value even if another handler changed the Part. Use one shared controlling action/lock in your game, or separate objects per interaction, when overlap must be prevented. Scores remain independent per Player even though appearance is shared.

## Natural sentences and quoted names

All three creations are equivalent: `create a part named Door` (recommended), `create part Door`, `make a part called Door`. Mix supported forms freely. `color Door red`, `color the Door red`, `make Door red`, `set Door color to red`, `change Door color to red` are equivalent. `anchor the Door` and `move the Door to 0, 5, 0` accept optional `the`. An exact object actually named `the Door` takes precedence; quote names to remove uncertainty.

```nirvana
create a part named "Score Button"
color "Score Button" red
anchor the "Score Button"
attach a prompt to "Score Button"
when player interacts with "Score Button"
    show color of "Score Button"
end
```

Quotes are syntax, not part of Instance.Name. The same quoted names work in parenting, lookup, events, reads and `object(...)`. Duplicate names produce an ambiguity diagnostic rather than selecting an arbitrary object. Original numbered Part references still work. Romanian forms include `creeaza o piesa numita Door`, `coloreaza Door rosu`, `fa Door rosu`, `seteaza Door culoarea la rosu`, `ancoreaza Door`, `muta Door la 0, 5, 0`. The optional Romanian article form is `obiectul Door` in command references. Diacritics such as `creează`, `roșu`, `așteaptă` are equally accepted; only recognized keywords/vocabulary are accent-insensitive. An identifier `înălțime` and `inaltime` are different names. Quoted text is never translated or stripped of accents.

## Small structured interoperability registry

API call identifiers below stay the same in both languages. Nirvana parses their arguments into typed IR; strings cannot inject Luau. Services/properties/method names must be literal approved choices. No dynamic service lookup, raw source escape, network access, Script.Source, require, arbitrary method execution, or unrestricted library access is exposed.

| Expression | Result / limits |
| --- | --- |
| `math_abs(n)`, `math_floor(n)` | Number |
| `math_min(a,b)`, `math_max(a,b)`, `math_clamp(n,low,high)` | Number; clamp lower bound cannot exceed upper |
| `string_upper(text)`, `string_lower(text)` | Text; byte-oriented Luau casing, not Unicode linguistic casing |
| `string_length(text)` | UTF-8 byte count |
| `string_sub(text,first,last)` | Byte substring; whole indices ±4096, native Luau negative-index behavior |
| `vector3(x,y,z)` | Vector3; numeric components ±1,000,000; Size writes additionally require each axis 0.001–2048 |
| `rgb(r,g,b)` | Color3; whole channels 0–255 |
| `material("Neon")` | One of the 12 exact enum names above |
| `object("Door")` | A reference to a visible previously created/found named object, using its stable ID |
| `service("Players")` | Approved service reference; also Workspace, ReplicatedStorage, ServerStorage |
| `read_property(object("Door"),"Color")` | Registry-checked read; service reads allow Name only |
| `method(object("Door"),"IsA","BasePart")` | Boolean |
| `method(object("Door"),"GetFullName")` | Text; parent objects explicitly first if a full Workspace path is needed |
| `method(object("Door"),"Destroy")` | Nil; existing destruction/accounting safeguards; services cannot be destroyed |
| `object_is_a("Door","BasePart")` | Convenience form of IsA |

Statement calls: `invoke method Destroy on Door with none` / `apeleaza metoda Destroy pe Door cu nimic`. IsA takes one text argument; GetFullName and Destroy take none. The expression form supports typed results and nesting. Unknown methods/properties/services are compiler errors. Functions cannot redeclare these reserved API identifiers. Runtime calls share the action-call budget. Returned references may be stored/passed in generic `value` parameters/collections, but dynamic collection lookups have no static Instance class, so cannot become arbitrary method/property targets. Further capabilities should be added to this registry with explicit types, policy and tests.

See [English interop tour](../examples/interop_tour.nir), [Romanian tour](../examples/interop_tour-ro.nir), [resource limits](RESOURCES.md), and the [coverage audit](LUAU_COMPATIBILITY.md). Unsupported features produce diagnostics; the parser never guesses via AI.
