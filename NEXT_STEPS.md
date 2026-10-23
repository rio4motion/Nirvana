# Exact next development task

Updated 2026-10-24, after the collection-reads design proposal was written.
Start with [AGENTS.md](AGENTS.md), [PROJECT_STATE.md](PROJECT_STATE.md), the
[bug log](docs/OVERNIGHT_BUG_LOG.md) and the [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md).
Verify with `.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py`.
Historical wheels were not rebuilt; run the current source.

## Next task (the only one): implement natural collection reads, after approval

**Blocked until the owner approves decisions D1–D9 in
[COLLECTION_READS_PROPOSAL.md §11](docs/COLLECTION_READS_PROPOSAL.md#11-decisions-needed-from-the-owner).
Do not start implementing before that approval is given in chat.** The owner
may approve, change or reject each decision; implement only what is approved.

Once approved, implement exactly the approved read sentences in English and
Romanian. The proposal's recommended forms are:

| Read | English | Romanian (awaiting native review) |
| --- | --- | --- |
| List item | `item 2 of rewards`, `item position of rewards`, `item (i + 1) of rewards` | `elementul 2 din rewards`, `elementul position din rewards`, `elementul (i + 1) din rewards` |
| First / last | `the first item of rewards`, `the last item of rewards` | `primul element din rewards`, `ultimul element din rewards` |
| Dictionary entry | `the Bonus entry in settings`, `Bonus entry in settings`, `the "Player Bonus" entry in settings` | `intrarea Bonus din settings`, `intrarea "Player Bonus" din settings` |

Scope once approved:

- Each read lowers to the existing `ir.Index`, and `last` to
  `Index(c, Length(c))`, with no new IR, backend or helper code.
- Add the words to both packs as data, next to `length of`, plus the draft
  diagnostics of proposal §6, editor completions and guide entries, and
  catalog entries.
- Keep indexed notation and every identifier named `item`, `entry`, `first`,
  `last`, `of` or `the` working exactly as today.
- Don't change the one-word slots (`count … from … to …`, `restore … from …`);
  give their diagnostic instead.
- Add the tests in proposal §9 and the two example programs in §10, with
  generated `.luau` siblings.

Done when:

- Every §9 test passes in both languages, and `tools\run_checks.py --browser`
  passes: the 427 existing tests plus the new ones, 29 or more Luau fixtures,
  30/12 probes unchanged, the catalog in sync, EN/RO parity, 13 or more guide
  programs, and 173 or more Edge checks.
- The protected files in AGENTS.md are unchanged.
- The feature tracker, PROJECT_STATE.md and this file are updated. Use the
  AGENTS.md final-report format, and stop.

## Owner acceptance gate (manual; not a coding-assistant task)

Roblox Studio acceptance is still outstanding. It is the owner's job, and it does
not block the task above. Use [M3_ROBLOX_STUDIO.md](docs/M3_ROBLOX_STUDIO.md).
In a server Script, run [natural_answers.nir](examples/natural_answers.nir)'s
generated Luau and its Romanian equivalent, and confirm the output is exactly
`10`. Then record the protocol's repeated interactions, hold
cancellation/completion, cooldown 0/3, two-client isolation, player
leave/respawn, object destruction and overlapping property restoration. Record
the actual Studio version, the script/source, the observed output and any
failures. Keep this evidence separate from compiler, standalone Luau,
simulated-host and browser evidence.

## Implemented rules to preserve

- Natural declarations and statement calls remain supported, together with compact
  functions/calls and actions. Function bodies do not execute on declaration.
- `run the function called doubleNumber with 5 and save the answer as doubledValue`
  declares a new local through existing Remember/Invoke, evaluating once in order.
  Multiple inputs use commas; `and` / `și` remains Boolean inside expressions.
- Romanian: `executa functia numita doubleNumber cu 5 si salveaza raspunsul ca
  doubledValue`, with diacritics too; this is one source line.
- Declared nil functions explain that there is no answer to save. Existing
  `remember result as f()` can explicitly store nil. A generic `value` result can
  still be nil; no stronger result guarantee was introduced. Saving is not storage.
- Tab indents and Shift+Tab dedents. Enter or a click accepts suggestions. Existing
  completion checks deliberately changed from Tab to Enter; their assertions stay.
- Fixed coverage stays 15/21 (71.43%), 30 accepted / 12 rejected probes. Use the
  final counts and commands in the overnight report for the complete checkpoint.

## Not approved

No new syntax construct is approved by this handoff. The collection reads above
await approval (proposal §11). The list-declaration idea
(`create a list called rewards containing 2, 3, and 5`) remains a Category C
proposal with no design yet. Before it is implemented, the owner must specify
the comma/Boolean `and` boundary, zero and nested inputs, quoted data and
rejection diagnostics.

Full Live Explain modes, connector lines, automatic block indentation, desktop
executable, Studio plugin, remotes, gamepasses, new services/APIs, persistence,
modules, multiplayer additions and compatibility categories remain deferred.
Community contributions remain a far-future phase after the desktop application.
Studio and native beginner/Romanian usability review still require actual participants.
