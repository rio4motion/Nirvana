# AGENTS.md — working on Nirvana

Instructions for any coding assistant (Codex, Claude, Gemini, Copilot or others)
working in `E:\Nirvana`. This file tells you how to work and where to look. It
does not repeat the project documentation: follow the links.

## Purpose and golden rule

Nirvana is an offline, beginner-first, controlled-natural-language compiler. It
turns defined English or Romanian sentences into Roblox Luau for a server Script.
It uses no AI service at runtime, and Python 3.12+ is its only dependency.
Details: [README.md](README.md).

**Golden rule:** if an instruction cannot be understood when read like an
ordinary English sentence, its syntax needs improvement.

Use the golden rule to judge and propose syntax. It does **not** authorize you to
implement syntax nobody approved (see "Scope control").

## Read before you change anything

1. [PROJECT_STATE.md](PROJECT_STATE.md): verified checkpoint and evidence counts.
   Only the top section is current; older sections are history.
2. [NEXT_STEPS.md](NEXT_STEPS.md): the **one** approved or recommended task.
3. [docs/NIRVANA_FEATURE_TRACKER.md](docs/NIRVANA_FEATURE_TRACKER.md): what is
   actually implemented, compared with what is planned. Planned work is not approval.
4. The latest sprint report, currently
   [docs/OVERNIGHT_STABILITY_SPRINT.md](docs/OVERNIGHT_STABILITY_SPRINT.md), and
   [docs/OVERNIGHT_BUG_LOG.md](docs/OVERNIGHT_BUG_LOG.md).
5. [docs/DEVELOPER_HANDBOOK.md](docs/DEVELOPER_HANDBOOK.md): architecture, IR,
   Luau generation, helpers and how to add a command or synonym (§1–9, §13–14).

Older reports (`STABILIZATION_REPORT.md`, `M3_STABILIZATION_REPORT.md`,
`IMPLEMENTATION_REPORT.md`, `SPRINT_REPORT.md`, `CLARITY_SPRINT*.md`) record
earlier snapshots. Do not quote their test totals or limits as current.

## Architecture (keep it; do not replace it)

```
language pack (en.json / ro.json) -> pack-driven parser -> semantic validator
  -> shared IR -> Luau backend + selected runtime helpers -> server Script
```

English and Romanian reach the **same IR**. The browser editor and the compiler
share the same grammar, symbol recovery and diagnostics. The full description is
in [DEVELOPER_HANDBOOK.md §1](docs/DEVELOPER_HANDBOOK.md) and
[PROJECT_STATE.md](PROJECT_STATE.md) ("Implemented behavior and architecture").

| Area | Files |
| --- | --- |
| Public entry points | `nirvana/compiler.py` (`compile_ir`, `compile_source`, `translate_luau`), `nirvana/cli.py` (`check`, `build`, `translate`, `explain`, `editor`) |
| Language words (data only, no code or regex) | `nirvana/packs/en.json`, `nirvana/packs/ro.json`; validated by `language_pack.py`, `expansion_pack.py`, `m2_pack.py`, `m3_pack.py` |
| Parsing and meaning | `parser.py`, `definitions.py`, `values.py`, `expressions.py`, `semantics.py`, `m2_semantics.py`, `expansion_semantics.py`, `function_syntax.py`, `function_calls.py` |
| IR | `nirvana/ir.py` |
| Luau output | `nirvana/backends/` (`luau.py`, `m2_luau.py`, `expansion_luau.py`, `collection_runtime.py`, `m3_runtime.py`, legacy `roblox_runtime.py`) |
| Roblox API allowlist and safety | `interop.py`, `instances.py`, `limits.py`, `resources.py`, `resource_config.py` |
| Editor and assistance | `nirvana/editor/` (HTML/CSS/JS), `editor_server.py`, `assistance.py`, `contextual.py`, `guide.py`, `catalog.py`, `diagnostics.py` |
| Reverse translation (M1 only) | `luau_reader.py`, `human_writer.py` |
| Generated data | `nirvana/data/instructions.json` (catalog), `nirvana/data/sprint_examples.json` |
| Examples | `examples/*.nir` with generated `.luau` siblings; Romanian files end in `-ro` |
| Tests and fixtures | `tests/test_*.py`, `tests/fixtures/` (frozen) |
| Verification tools | `tools/` (Python checks, `verify_editor_*.cjs` browser checks, `coverage_checklist.json`) |
| Local only, not deliverables | `.tools/` (Luau binaries, Playwright, baselines, logs), `.venv/`, `build/`, `dist/` (historical wheels) |

## Running tests

Use the project interpreter from the repository root. **Run everything with one
command** (Windows PowerShell):

```powershell
.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py            # the six checks below, in order
.\.venv\Scripts\python.exe -X utf8 tools\run_checks.py --browser  # plus the six Edge suites, one at a time
```

It prints PASS/FAIL, the duration and the result line for each check. It exits
non-zero if any check fails and saves full logs in `.tools/checks/<timestamp>/`.
`--browser` takes over the clipboard for about a minute. The individual commands
are below, for when you need to run one check on its own:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests        # full suite
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_function_answers.py  # one module (tests import each other; `-m unittest tests.x` fails)
.\.venv\Scripts\python.exe -X utf8 tools\verify_luau.py                 # official Luau syntax + simulated host
.\.venv\Scripts\python.exe -X utf8 tools\verify_coverage.py             # fixed 30 accepted / 12 rejected probes
.\.venv\Scripts\python.exe -X utf8 tools\build_catalog.py --check       # catalog matches packs
.\.venv\Scripts\python.exe -X utf8 tools\build_sprint_examples.py --check  # bundled examples + EN/RO IR parity
.\.venv\Scripts\python.exe -X utf8 tools\verify_sprint_docs.py          # guide programs compile
```

The browser checks are `node tools\verify_editor_{clarity,m3,stabilization,sprint,calls,overnight}.cjs`.
They need Edge and `.tools/editor-qa` Playwright. Run them **one at a time**,
because they share the system clipboard. The clarity and m3 scripts both rerun
the original 43-check editor suite, so count it once: the runner reports
**173 distinct Edge checks**. Current expected counts are in
[PROJECT_STATE.md](PROJECT_STATE.md).
If `.venv` is missing, run `setup.ps1`.

Evidence layers stay separate: the Python suite, official standalone Luau,
simulated host, browser and **actual Roblox Studio**. Automated checks never prove
Studio behavior. Do not report Studio as verified unless someone ran it there and
recorded the result.

## Backward compatibility (required)

- Every existing sentence form, compact syntax, CLI command and output behavior
  keeps working. New forms are **additive**.
- Do not modify these protected files without explicit owner approval: original
  `.nir` examples, `tests/fixtures/*`, hand-written `examples/reverse-input.luau`
  (never regenerate it), the IR in `nirvana/ir.py` (new syntax lowers to existing
  IR nodes), legacy `backends/roblox_runtime.py`
  helper bodies, `tools/coverage_checklist.json`, and `pyproject.toml`
  (version and dependencies).
- Language packs keep every existing rule, vocabulary entry, diagnostic and
  metadata entry. Do not use global word replacement. Overlapping rules must fail
  pack validation unless a narrow, documented precedence rule applies.
- Never delete, skip or weaken a test to make it pass. If an expectation was
  wrong, change it only with a written justification in the sprint report.
- Regenerate a `.luau` example only when compiler output changes on purpose. Use
  UTF-8 with LF line endings and list it as modified.
- **Git:** a local repository exists since 2026-10-23 (branch `main`, no remote).
  Work on a task branch, and commit only when the owner asks. `.gitattributes`
  keeps every file byte-for-byte (`* -text`); do not remove it, because LF
  examples and SHA-256 manifests depend on exact bytes. Older sprints used
  `.tools/<sprint>-baseline/` snapshots instead of Git. Do not delete files,
  reset or force-push, or rebuild `dist/` unless the owner asks for it.

## English and Romanian support (required)

- Every user-facing construct ships in **both** packs and lowers to identical IR.
  `build_sprint_examples.py --check` enforces parity for bundled examples.
- Romanian keywords accept spellings with diacritics (`execută funcția`) and
  without (`executa functia`). Identifiers and quoted text keep their exact
  spelling and accents.
- New syntax needs English and Romanian tests, diagnostics and editor
  completions/guides, plus a `-ro.nir` example when an example is added.
- Native Romanian review has not happened yet. Do not claim fluency or approval
  from native speakers.

## Scope control: no unapproved feature expansion

- Do only the task in [NEXT_STEPS.md](NEXT_STEPS.md), or the task the owner gives
  you in chat. A row in the feature tracker marked Planned, Ideas or On hold is
  **not** approval.
- Do not add new syntax, syntax alternatives, synonyms, Roblox services/APIs,
  remotes, DataStores or persistence, modules, backends, Luau compatibility
  categories, the desktop app, the Studio plugin, Live Explain modes or a
  community system without explicit owner approval in chat.
- Raw Luau insertion and arbitrary API access are forbidden. Keep runtime
  budgets and guards in place.
- Fixing a reproduced bug inside existing behavior is allowed. Record it in the
  sprint's bug log with a reproduction and a regression test.
- Write syntax ideas you notice as **proposals** in the report (Category A/B/C,
  see [CLARITY_SPRINT.md](docs/CLARITY_SPRINT.md)). Do not implement them.
- Do not start the next task after you finish the current one.

## Updating the handoff documents

When you finish a task, update [PROJECT_STATE.md](PROJECT_STATE.md) (current
checkpoint at the top) and the
[feature tracker](docs/NIRVANA_FEATURE_TRACKER.md) so they match the repository.
Update [NEXT_STEPS.md](NEXT_STEPS.md) so it names exactly one next task. For a
sprint, add `docs/<SPRINT>.md` and `docs/<SPRINT>_CHANGED_FILES.json`. Keep
logs under `.tools/`.

## Required final report

End every task with this report, in this order and kept short:

1. **Summary**: what you did, in one or two sentences.
2. **Verified state**: the commands you ran and their exact results (test count,
   failures, Luau fixtures, probes, browser checks). Say which checks you did not
   run.
3. **Evidence limits**: what has not been verified, Studio in particular.
4. **Backward compatibility**: whether protected files are unchanged, and any
   test expectation you changed with its justification.
5. **Bugs found or fixed**: ID, severity and reproduction, or "none".
6. **Proposals (not implemented)**: syntax or feature ideas, if you have any.
7. **Files changed**: each path, marked created or modified.
8. **Exact next task**: copied from the updated NEXT_STEPS.md.
