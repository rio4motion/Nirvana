# Nirvana v0.1 implementation report

This is the historical M1 delivery report. The user subsequently confirmed its five-part scene ran correctly in Studio. Current work: [M2 implementation report](M2_IMPLEMENTATION_REPORT.md).

Delivered a working offline Python compiler and Windows CLI for the manual Roblox Studio export workflow. P0 and P1 implementation is complete: English/Romanian grammar packs, immutable shared IR, semantic reference/value validation, readable Luau generation, conversational source diagnostics, restricted structural reverse translation, examples, tests, setup, and guides.

- Core: `nirvana/language_pack.py`, `parser.py`, `semantics.py`, `ir.py`, `compiler.py`.
- Translation: `nirvana/backends/luau.py`, `luau_reader.py`, `human_writer.py`.
- Entry points: `nirvana/cli.py`, `nirvana/__main__.py`, `nirvana.cmd`, `setup.ps1`.
- Packs: `nirvana/packs/en.json`, `ro.json`; specification: `docs/LANGUAGE_PACKS.md`.
- Demo: `examples/demo.nir` and pre-generated `demo.luau`; equivalent Romanian `demo-ro.*`; Romanian named-object example `casa.*`; minimal `hello.*`; reverse example `reverse-input.*`.
- Verification: `tests/test_compiler.py`, `tools/verify_luau.py`, `docs/VALIDATION.md`.
- Studio acceptance procedure: `docs/ROBLOX_STUDIO.md`.

Object identity is independent of Roblox Name. References resolve only among objects already created by the script. Explicit operations stay in order; default parenting of otherwise unplaced parts is a defined finalization step. Reverse output uses stable creation ordinals where necessary and explicit unparented creation to preserve input semantics.

Packs contain data only. Loading checks exact fields and types, safe placeholders, supported vocabulary values, grammar/reference intersections, and output-template conformance. No arbitrary pack code or regular expressions run.

Local evidence: 37 tests passed on Python 3.12.14; official Luau 0.742 compiled seven fixtures, including the 128-part boundary; both demo scenes passed simulated execution. Windows editable installation and CLI setup work. A built wheel was installed offline into an isolated environment and exercised outside the source import path with Romanian build/reverse/check; its generated output matched the delivered file. The wheel is in `dist/nirvana_lang-0.1.0-py3-none-any.whl`.

**Actual Roblox Studio execution is unverified**; the generated demo and precise acceptance guide are ready for that test. The 128-part cap keeps the current one-local-per-object generator within Luau's register budget; a future collection-based generator can raise it.

Scope limits: only Part instances and Workspace parenting; six supported properties; finite quantities/value ranges; limited Luau statement grammar; no unrestricted natural-language understanding. Source comments and formatting are not round-tripped. Luau subset diagnostics remain English. No Studio plugin, live sync, other target backends, marketplace, or moderation infrastructure was added.
