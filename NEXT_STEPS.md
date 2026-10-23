# Exact next development task

Updated 2026-10-23 (handoff preparation; no source changes since the
2026-10-17 [overnight stability sprint](docs/OVERNIGHT_STABILITY_SPRINT.md)).
Start with [AGENTS.md](AGENTS.md), [PROJECT_STATE.md](PROJECT_STATE.md), the
[bug log](docs/OVERNIGHT_BUG_LOG.md) and the [feature tracker](docs/NIRVANA_FEATURE_TRACKER.md).
Historical wheels were not rebuilt; run the current source.

## Recommended next implementation task (the only one)

**Add `tools/run_checks.py`: one command that runs every automated check in the
documented order and prints one pass/fail summary.**

At present the checks are seven separate commands plus six browser scripts, and
each assistant has to rebuild that list from the sprint reports. A single runner
makes verification the same for every assistant and every owner review. It is
developer tooling only. It adds no language feature.

Scope:

- Default run, in order: `unittest discover -s tests`, `tools/verify_luau.py`,
  `tools/verify_coverage.py`, `tools/build_catalog.py --check`,
  `tools/build_sprint_examples.py --check` and `tools/verify_sprint_docs.py`.
  Use `sys.executable -X utf8`, with the repository root found from the script's
  own location.
- With `--browser`, it then runs `node tools/verify_editor_{clarity,m3,stabilization,sprint,calls,overnight}.cjs`
  strictly one at a time, because they share the clipboard. Browser checks stay
  opt-in.
- For each check, print PASS/FAIL, the duration and the result line it already
  prints (for example `Ran 418 tests`). Exit non-zero if any check fails. Write
  full logs only under `.tools/checks/`.
- Use the standard library only. Do not add dependencies. Do not change the
  compiler, packs, IR, backends, examples, existing tests or existing tools.

Done when:

- `.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py` reports 418 tests
  passing, 29 official Luau fixtures, 30 accepted / 12 rejected probes, the
  catalog in sync, EN/RO parity and 13 guide programs. With `--browser` it also
  reports 173 Edge checks.
- A small new test shows that a failing stub check makes the runner exit
  non-zero. Do not break real source files to prove this.
- AGENTS.md "Running tests", PROJECT_STATE.md and the feature tracker point to
  the runner. Use the AGENTS.md final-report format.

## Owner acceptance gate (manual; not a coding-assistant task)

Roblox Studio acceptance is still outstanding. It is the owner's job, and it does
not block the tooling task above. Use [M3_ROBLOX_STUDIO.md](docs/M3_ROBLOX_STUDIO.md).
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
