# Overnight stability bug log

2026-10-17. Reproductions use the current source and controlled tests. Standalone
Luau and the simulated host are not Roblox Studio evidence. No critical issue was
found in this bounded audit. Six existing defects were repaired: two High and four
Medium. Feature implementation corrections during the sprint are not counted as
additional pre-existing bugs.

| ID | Severity | Description and reproduction | Root cause | Fix status | Regression | Remaining limits |
| --- | --- | --- | --- | --- | --- | --- |
| OVN-001 | High | A function declared `returns value` returns nil; use it in `[1, nothing(), 3]`, including first/trailing/only positions. Lists silently lost entries instead of rejecting nil. | Plain Luau constructors cannot retain trailing nil; `ipairs` stopped at the first hole before the nil guard. | Fixed: generic list entries use `table.pack`; the constructor checks the recorded slot count and every entry. False remains a normal entry. | `OvernightRuntimeTests.test_generic_nil_list_entries_fail_instead_of_truncating` (four positions), `test_generic_false_list_entries_keep_all_slots`. Reproduced failures: `.tools/overnight-bugs-before.log`. | Generic values may be nil outside collections under existing semantics. Existing collection budgets still apply. |
| OVN-002 | High | A function increments a counter and supplies `count i from nextStart() to 3`. The counter became 2, though the start expression was written once. | Luau emitter inserted the start expression into both `_nv_integer` and `_nv_stop`. | Fixed: capture a nontrivial start expression in one local before evaluating the stop. Existing bounds and numeric/variable generation remain. | `test_count_start_function_is_evaluated_once_before_stop`, `test_count_nested_start_expression_and_stop_run_once_in_order`. Before log: `.tools/overnight-count-before.log`. | Existing 1000-range, integer, operation and call limits are unchanged. |
| OVN-003 | Medium | With `if health is gre` and suggestions visible, Tab accepted `greater than`; Shift+Tab could also accept a suggestion. | Popup keyboard handler intercepted Tab before indentation and ignored Shift. | Fixed: Tab handles indentation first; Shift+Tab removes indentation on current/selected lines. Enter/click still accepts completions; edits are undoable. | `verify_editor_overnight.cjs`: visible suggestions, undo, selected nested blocks, line boundaries, caret, partial spaces, literal tabs, configured width, both languages. Before log: `.tools/overnight-browser-before-tab.log`. | Enter autoindent and block editing architecture are not added. |
| OVN-004 | Medium | `show "healt" .. healt # healt` highlighted and corrected the quoted word. Command/declaration words, scientific notation and casing could also produce incorrect ranges. | A source-wide regex chose the first textual occurrence, ignoring grammar and expression tokens. | Fixed: unknown-variable spans use actual expression tokens and the existing lexer, skip literal/comment/command/function-name occurrences, and honor explicit compiler spans. | `OvernightDiagnosticsTests`: quoted text and comment preservation, command/declaration names, casing, exponents and compact function calls; Edge checks highlight/correction. Before log: `.tools/overnight-diagnostics-before.log`. | First-error reporting remains. Other diagnostic categories retain their existing fallback when no explicit range exists. |
| OVN-005 | Medium | Incomplete statements had detailed API hints but the popup omitted them; users saw only `Keep typing`. | Render filter included errors/warnings/suggestions but excluded hints. | Fixed: current-line hints show their message in the existing popup; they remain hints and do not acquire error underlines. | Edge: incomplete answer-name message, correction clears old error; existing hint/status suites retained. | No full-program Live Explain mode or multiple-error UI. |
| OVN-006 | Medium | A numeric input suggested `doublenumber(` instead of declared `doubleNumber(` and also suggested nil-returning functions. | Expression choices used normalized function-table keys and ignored expected return type. | Fixed: preserve declared spelling and filter known incompatible return types. | `test_typed_function_suggestions_keep_spelling_and_compatible_results`; focused Edge check. | Generic `value` results can still require runtime narrowing; suggestions remain conservative and compiler validation is authoritative. |

Original tests were retained. One existing assertion now expects declared
`doubleNumber(` casing instead of the buggy `doublenumber(` expectation; the first
full regression caught that stale expectation. Browser completion assertions now use Enter because
the owner's explicit instruction assigns Tab to indentation. Invalid programs were
not made valid to silence failures. Constructor/helper changes required refreshing
four generated `.luau` examples; original `.nir` sources and frozen fixtures were
not changed.

Outstanding engine acceptance, generic nil semantics, demonstration refresh/draft
behavior and future grammar reviews are recorded in the
[sprint report](OVERNIGHT_STABILITY_SPRINT.md).
