# Measured Luau compatibility - continuation sprint

Measured 2026-10-13 against actual compiler acceptance, regression assertions, official Luau syntax and simulated host execution. The target was at least 30% under a transparent checklist. **Starting: 9/21 = 42.86%. Ending: 15/21 = 71.43% (+28.57 percentage points).** The inspected baseline already exceeded the target; this sprint improves it without credit for proposals.

## Method and acceptance

The fixed checklist is [tools/coverage_checklist.json](../tools/coverage_checklist.json). It has the 21 major categories requested for this sprint, each weighted equally, with two acceptance programs chosen before implementation was finished. Each accepted probe earns half a point in its category: 0, 0.5 or 1. The percentage is points / 21 * 100. Category 1 means both fixed probes pass, not every Luau feature in that category. This is **checklist coverage of Nirvana operations targeting Luau**, not a percentage of all possible Luau syntax, APIs, programs, or Luau source accepted directly.

Both measurements use exactly the same checklist. The baseline checkout was copied before edits into `.tools/sprint-baseline`; its actual full suite passed 293 tests. The JSON results are [starting](coverage-start.json) and [ending](coverage-end.json). Compiler acceptance is necessary, but a capability is called supported here only with relevant behavior/rejection regression evidence. `verify_coverage.py` additionally syntax-checks and executes all 30 accepted ending probes without warnings in the simulated Roblox host; 12 unsupported probes are rejected. Focused tests assert behavior, not merely absence of errors. No Studio evidence is inferred from this.

Checklist SHA-256: `1cb551b3dac076bc2ec627a0b00026d6a1e1ff5ebd7579459b226b24b4a0b639`.

| Category | Starting / 1 | Ending / 1 | Fixed acceptance criteria |
| --- | ---: | ---: | --- |
| variables | 0.5 | 0.5 | Typed locals/reassignment; multiple simultaneous assignment |
| scope | 1 | 1 | Lexical shadowing; nested action/function capture |
| arithmetic | 1 | 1 | Arithmetic/power/unary; floor division/modulo |
| comparisons | 1 | 1 | Equality/inequality; ordered comparisons |
| boolean logic | 1 | 1 | and/or; not and parentheses with precedence |
| conditions | 1 | 1 | Nested if/else; else-if branches |
| loops | 0.5 | 0.5 | While/numeric for/break/continue; repeat-until |
| functions | 0.5 | 1 | Reusable procedures; expression calls with result |
| parameters returns | 0.5 | 1 | Arguments; multiple parameters and collection return |
| closures | 0.5 | 0.5 | Lexical captures; first-class returned closures |
| tables | 0 | 1 | Nested lists/index mutation/insertion/removal; dictionaries/key mutation |
| collection iteration | 0 | 1 | List values; dictionary key/value iteration |
| strings | 0.5 | 1 | Literals/concatenation; string library manipulation |
| nil booleans | 0.5 | 1 | Boolean values; nil value/equality |
| error handling | 0 | 0 | User protected blocks; user explicit raise |
| type annotations | 0 | 0 | Emitted Luau annotations; structural aliases/unions |
| modules | 0 | 0 | Require/import; exported module values |
| method calls | 0 | 1 | Typed object method arguments; method return values |
| metatables | 0 | 0 | Set/get metatable; custom metamethods |
| coroutines async | 0.5 | 1 | Yielding waits; asynchronous nested scheduling |
| library interop | 0 | 0.5 | Parsed math/string calls; user table library interoperability |

Typed Nirvana parameters are semantic type checks, not emitted Luau type annotations, so the annotations category remains zero. Internal protected callbacks do not count as user try/catch or raise. Lexical capture earns partial closure credit, but first-class returned closures are unsupported. Waiting/delays pass the asynchronous probes; public coroutine primitives remain absent. Lists/dictionaries cover the table probes; arbitrary mixed-key sparse Luau tables, metatables and raw table-library calls are unsupported. The method category measures the approved typed method subset, not arbitrary Roblox method access. Strings remain byte-oriented. Multiple assignment/returns, repeat-until, modules/imports and structural aliases/unions remain missing.

Primary reference scope: [Luau syntax](https://luau.org/syntax/) and [Luau library](https://luau.org/library/). These references define comparison capabilities; they are not evidence that Nirvana implements their entire contents.

## Separate Roblox API audit

Roblox API coverage does not contribute to the percentage above. There are thousands of engine members; no defensible whole-API percentage is claimed.

| Capability | Status | Actual support / boundary |
| --- | --- | --- |
| Instances | Complete for the declared subset | Part, Folder, Model, IntValue, NumberValue, BoolValue, StringValue, ProximityPrompt; create/name/reference/parent/find/destroy with registry types and budgets |
| Properties/data types | Complete for the declared subset | Checked registered writes/reads; Color3, Vector3, twelve Material values, A-Z prompt keys; no arbitrary properties/classes |
| Services | Partial / needs verification | Players, Workspace, ReplicatedStorage, ServerStorage references; friendly parenting/lookup; Name read; other service APIs absent |
| Events/callbacks | Complete for the declared subset | Touch/untouch, Triggered, PromptButtonHoldBegan/Ended, player lifecycle for stats; protected context, deduplication and limits; arbitrary signal subscriptions absent |
| Leaderstats | Complete in compiler/simulation | Session-only per-player IntValue/NumberValue, current/new players, joins/leaves/respawns, guarded updates; actual rendering/multiplayer protocol still needs recorded Studio results |
| Scheduling | Complete in compiler/simulation | Bounded task.wait/task.delay; not a general coroutine API |
| Methods | Partial / needs verification | Destroy, IsA, GetFullName only, typed and allowlisted |
| Client/server communication | Not implemented | No public RemoteEvent/RemoteFunction or LocalScript architecture |
| Persistence | Not implemented | No DataStore; leaderstats reset between sessions |
| Modules/multi-file/script types | Not implemented | Single server-script target; no desktop Explorer or module/local script selection |
| Other Roblox systems | Not implemented | No general animation/UI/network/physics/service library access |

The user reports a successful original score-button Studio test. This agent did not independently run Studio, and that report does not verify new features or every two-client/lifecycle case. Follow [M3_ROBLOX_STUDIO.md](M3_ROBLOX_STUDIO.md).

## Reproduce

```powershell
.\.venv\Scripts\python.exe -X utf8 tools\measure_coverage.py --checkout .tools\sprint-baseline
.\.venv\Scripts\python.exe -X utf8 tools\measure_coverage.py
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

Keep the checklist fixed for comparisons. If a future audit changes it, version the rubric and report both old/new scores; never replace unsupported probes to improve a percentage. The baseline folder and machine-local toolchain are not included in historical wheels. Baseline JSON and the exact rubric remain in this repository for a subscription-safe handoff.
