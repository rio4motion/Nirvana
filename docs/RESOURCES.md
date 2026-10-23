# Configurable resource safeguards

## M3 A–C extension

The existing setting name `live_parts` is retained for compatibility, but **every owned Instance** now consumes the same creation, live-object and rate budgets: Parts, Folders, Models, all Value classes, ProximityPrompts, and the implicit leaderstats Folder/Values. Some preserved legacy runtime messages still say “parts”; the budget counts objects of all these classes. Finding an existing object creates no Instance and consumes no creation/rate token. Found objects do occupy lexical reference slots and their observers are separately bounded.

The 128-slot compiler bound includes named creations, attached prompts and found references; numbered Part references remain independent of that slot count. Up to 16 stat definitions are allowed per program. The main setup shares one creation context across existing-player initialization; each joining-player callback gets its own bounded invocation. Partial initialization caused by a resource error reports failure; it never silently bypasses the limit. Fix the configuration/program and restart the script to retry that failed setup. Existing compatible stat objects are reused and are not reset by repeat initialization. Player departure destroys only this script's owned stat objects, releasing live capacity exactly once.

New prompt and leaderstats event subscriptions and found-object observers share a fixed **256 active M3 connection** cap. Each watched object consumes one Destroying observer plus its registered signals. Watching a found alias again reuses its observer. A second handler for the same object/signal is an error. Destroying a watched object disconnects subscriptions and releases this connection capacity. Existing creation-accounting Destroying listeners retain their original live-object bound; legacy touch subscriptions retain the 128-slot/top-level-program bounds. The M3 cap is currently fixed, not a new configurable profile field.

Prompts have a per-player lock through the handler and a configurable 0–3600 second cooldown afterwards (default one). Explicit zero releases immediately after completion/error, while a yielding body remains locked. Hold-start/stop have independent per-player body locks. Repeated callbacks share script-wide allocation/rate/live/connection budgets. Leaderstats operate on the supplied Player on the server. Invalid departed/respawned/destroyed/disabled/distant prompt contexts cannot modify stats. See [M3_LANGUAGE.md](M3_LANGUAGE.md) and [M4_LANGUAGE.md](M4_LANGUAGE.md).

## Collections, functions and asynchronous work

| Fixed structural/runtime bound | Limit |
| --- | ---: |
| Entries per list/dictionary | 256 |
| Collection allocations plus traversal snapshots per invocation | 128 |
| User collection allocations over the script lifetime | 4096 |
| Mutation graph traversal depth | 16 |
| Functions / parameters in one signature | 16 / 16 |
| Active function frames per shared invocation context | 32 |
| Scheduled callbacks per causal invocation | 128 |
| Outstanding scheduled callbacks across the script | 256 |

These fixed limits cannot be disabled by profile overrides. Lifetime allocation accounting is conservative: garbage collection does not refund the 4096 counter. Snapshots are short-lived and count toward the invocation allocation limit, but not that lifetime counter. Nested literal allocations each count. Index/read/edit/length/snapshot/cycle-walk operations share `loop_iterations`; user functions and approved native/method calls share `action_calls`. Collection arguments/returns alias the same tables and do not allocate copies. Scalars remain finite ±1,000,000 and text stays within 4096 UTF-8 bytes.

Scheduled work inherits the originating context/budgets. `wait` never resets them. Outstanding capacity is held until a callback finishes (including yields), then released after success or error. Function depth is cleaned on protected-call failure; concurrent calls from one context conservatively share depth. Pending callbacks are not automatically cancelled on object destruction: player operations revalidate, ordinary output still runs, reads of destroyed objects fail, and existing guarded writes retain their unavailable-object behavior. Limits bound tracked work, not wall-clock lifetime or every Roblox engine cost.

Functions and collection loop locals consume the existing 32 total variable/parameter declaration slots. Block nesting remains 16; expression parsing remains bounded at 256 tokens and 64 expression levels. Runtime cycle/depth checks apply to mutations; literal nesting also remains subject to parser/token limits. An unbounded while/recursive schedule chain eventually fails its shared operation/call/schedule budget. Per-player invocation contexts can be independent while all players still share script-wide live/rate/connection/allocation/pending limits.

## Existing profiles

The default profile is `beginner`. Limits stay enabled and change only through an explicit configuration. No automatic increases or unlimited mode exist.

| Setting | Beginner | Advanced | Hard maximum |
| --- | ---: | ---: | ---: |
| `creations` per invocation | 1024 | 8192 | 32768 |
| `live_parts` per script | 2048 | 16384 | 65536 |
| `creation_rate` per second | 128 | 1024 | 4096 |
| `creation_burst` tokens | 1024 | 8192 | 32768 |
| `loop_iterations` per invocation | 10000 | 100000 | 200000 |
| `action_calls` per invocation | 10000 | 50000 | 200000 |

All settings are integers at least 1. Unknown fields, booleans, zero, negative values and values above the hard maxima are errors. The limits are independent: a small live limit can coexist with larger creation limits when a program destroys/replaces objects.

```powershell
.\nirvana.cmd check examples\language_intelligence.nir --resource-profile advanced
.\nirvana.cmd build examples\language_intelligence.nir --limits examples\resource_limits.json
# Overrides may also be combined with --resource-profile advanced.
```

```python
from nirvana.compiler import compile_source
from nirvana.assistance import assist

limits = {"creations": 2048, "live_parts": 4096}
luau = compile_source(source, limits=limits)
analysis = assist(source, limits=limits)
```

Mappings override beginner defaults; CLI JSON overrides the selected profile (beginner if unspecified). `ResourceLimits` instances and profile names also work in Python. The local `/api/compile` and `/api/assist` endpoints accept optional `limits` using the same validation. The demonstration UI uses beginner defaults; CLI/API provide advanced configuration.

The main run and each guarded event invocation share their creation, loop and call budgets with nested loops and called actions. Waiting does not reset invocation budgets. Repeated/concurrent events share the script-wide live count and token bucket. A successful `Instance.new` consumes one creation and one rate token; a failed allocation consumes neither. Destruction releases live capacity exactly once, including external `Destroying` notifications. Destroying a Part does not refund a creation/rate token. Reusing or modifying existing objects consumes no creation tokens. Live means owned, including tracked unparented objects.

Static allocation checks use the configured creation maximum and reject guaranteed excessive allocations. Unused actions, uncertain branches and variable repetition use runtime checks instead of worst-case rejection. Counts concern total creations, so repeatedly destroying and recreating objects still consumes the per-invocation creation budget. Runtime errors name the source operation line, maximum, responsible setting and a practical fix; rate errors also show burst capacity.

Structural limits remain: 128 lexical object creation slots, 32 variable/parameter declarations, 16 actions, 16 block levels, and 1000 repetitions in a single repeat/counted range. Profiles do not change those semantic/compiler limits. Advanced programs can perform more total work using nested loops/actions while staying within configured budgets.

Default simple M1 programs retain byte-compatible output and their 128-flat-creation bound. Explicit resource settings select the guarded backend even for simple programs. Safeguards apply to one generated script and its lifetime; independently restarted/copied scripts are not coordinated. Garbage collection without a Destroying notification can conservatively retain tracked unparented capacity. These are tested with the official standalone Luau runtime and simulated Roblox APIs, not a real Studio stress test.
