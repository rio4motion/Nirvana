# Exact next development task

Updated 2026-10-23, after Task #4 (the unified check runner) was completed.
Start with [AGENTS.md](AGENTS.md), [PROJECT_STATE.md](PROJECT_STATE.md), the
[bug log](docs/OVERNIGHT_BUG_LOG.md) and the [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md).
Verify with `.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py`.
Historical wheels were not rebuilt; run the current source.

## Recommended next task (the only one): a design proposal, not code

**Write `docs/COLLECTION_READS_PROPOSAL.md`: a design proposal for natural
sentences that read one list item and one dictionary entry, in English and
Romanian. Do not implement it.**

Why this task: today reads use indexed notation such as `rewards[1]` and
`settings["Bonus"]`, which fails the golden rule. Changing a collection already
has natural forms that the read sentences should mirror:
`set the Bonus entry in settings to 1` and `remove item 1 from rewards`
(Romanian `seteaza intrarea Bonus din settings la 1`, `elimina elementul 1 din
rewards`). Both collection rows in
the feature tracker point to natural reads as the next bounded step. The
overnight report rated `show the first item in rewards` Category C and listed
questions the owner must answer before any implementation.

The proposal must cover:

- **Candidate sentences**, two or three per read, each graded against the golden
  rule and Category A/B/C (see [CLARITY_SPRINT.md](docs/CLARITY_SPRINT.md)). For
  example `show item 1 of rewards`, `show the first item in rewards` and
  `show the Bonus entry in settings`. Give Romanian drafts for each, marked as
  awaiting native review.
- **Open questions with a recommended answer for each:** which ordinals, if any
  (first, second, last?); positions taken from variables or expressions;
  nested collections; quoted and spaced keys; where a read may appear (show,
  remember, inside expressions); and overlaps with existing grammar (`item`,
  `entry`, `of` and `in` used as identifiers or in other templates).
- **Meaning:** how each sentence lowers to the *existing* index IR, with no new
  IR nodes. Out-of-range positions and missing keys keep their current runtime
  errors. The diagnostics for wrong types and malformed sentences should be
  listed with draft wording.
- **Compatibility:** indexed notation stays supported unchanged, and the
  proposal lists the existing tests that must keep passing.
- **A test plan** in English and Romanian, plus one example program per
  language to add once the proposal is approved.

Done when:

- The proposal file exists and the two collection rows in the feature tracker
  link to it as "proposal awaiting owner approval".
- No change to packs, parser, compiler, IR, backends, examples or tests:
  `tools\run_checks.py` still reports 427 tests and the other current counts.
- Use the AGENTS.md final-report format, and stop. Implementation needs the
  owner's explicit approval of one chosen sentence form.

## Owner acceptance gate (manual; not a coding-assistant task)

Roblox Studio acceptance is still outstanding. It is the owner's job, and it does
not block the design task above. Use [M3_ROBLOX_STUDIO.md](docs/M3_ROBLOX_STUDIO.md).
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

No new syntax construct is approved by this handoff. The list-declaration
(`create a list called rewards containing 2, 3, and 5`) and ordinal-index
(`show the first item in rewards`) ideas were reviewed as Category C and remain
proposals. Before either one is implemented, the owner must specify Boolean/list
boundaries, ordinals, dynamic indexes, nested collections, literal text and
rejection diagnostics.

Full Live Explain modes, connector lines, automatic block indentation, desktop
executable, Studio plugin, remotes, gamepasses, new services/APIs, persistence,
modules, multiplayer additions and compatibility categories remain deferred.
Community contributions remain a far-future phase after the desktop application.
Studio and native beginner/Romanian usability review still require actual participants.
