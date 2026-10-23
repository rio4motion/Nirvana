# Natural collection reads — design proposal

**Status: proposal awaiting owner approval. Nothing here is implemented.**
Date 2026-10-23, branch `design/collection-reads`. It answers the task in
[NEXT_STEPS.md](../NEXT_STEPS.md). Rules: [AGENTS.md](../AGENTS.md). Categories
A/B/C are those of [CLARITY_SPRINT.md](CLARITY_SPRINT.md): A = reads as a
sentence, B = partly natural, C = needs programming knowledge.

Romanian sentences are drafts written by a non-native author. They are
**awaiting native review** and are not final wording.

## 1. The problem

Reading one value from a collection uses programming notation only:

```nirvana
show rewards[1]
show settings["Bonus"]
```

Both are Category C and fail the golden rule. Writing already has natural forms:
`set the Bonus entry in settings to 1` and `remove item 1 from rewards`.
Reading has none.

It is worse than missing syntax. A beginner who writes the natural sentence
gets a misleading error. These are current compiler results:

| Source line | Current result |
| --- | --- |
| `show item 1 of rewards` | `I don't know the variable 'item'.` |
| `show the first item in rewards` | `I don't know the variable 'the'.` |
| `show the Bonus entry in settings` | `I don't know the variable 'the'.` |
| `afiseaza elementul 1 din rewards` | `Nu cunosc variabila 'elementul'.` |

## 2. The sentences to approve

| Read | English (recommended) | Romanian draft | Category | Same as today |
| --- | --- | --- | --- | --- |
| List item by number | `item 2 of rewards` | `elementul 2 din rewards` | B+ | `rewards[2]` |
| List item by variable | `item position of rewards` | `elementul position din rewards` | B+ | `rewards[position]` |
| List item, calculated | `item (position + 1) of rewards` | `elementul (position + 1) din rewards` | B | `rewards[position + 1]` |
| First item | `the first item of rewards` | `primul element din rewards` | A | `rewards[1]` |
| Last item | `the last item of rewards` | `ultimul element din rewards` | A | `rewards[length of rewards]` |
| Dictionary entry | `the Bonus entry in settings` | `intrarea Bonus din settings` | A/B | `settings["Bonus"]` |
| Entry, no article | `Bonus entry in settings` | (Romanian has no separate article) | A/B | `settings["Bonus"]` |
| Key with spaces | `the "Player Bonus" entry in settings` | `intrarea "Player Bonus" din settings` | B | `settings["Player Bonus"]` |
| Nested | `item 1 of item 2 of grid` | `elementul 1 din elementul 2 din grid` | B | `grid[2][1]` |
| Mixed | `the Coins entry in item 1 of players` | `intrarea Coins din elementul 1 din players` | B | `players[1]["Coins"]` |

Each read is a value, so it works almost anywhere a value works today. The
exceptions are a few slots that take only one word (§4.6, item 7):

```nirvana
show item 2 of rewards
remember bonus as the Bonus entry in settings
if the first item of rewards is greater than 10
set total to item 1 of rewards + item 2 of rewards
run the function called giveCoins with the last item of rewards
```

Why `of` for lists and `in` for dictionaries: the dictionary form copies the
existing write sentence word for word (`set the Bonus entry in settings to 1`),
so reading and writing an entry use the same words. Lists have no `in` write
form to copy, and `of` avoids every sentence-splitting conflict in English
(§4.6). Romanian uses `din` for both, which copies both existing write forms
(`elimină elementul 1 din`, `setează intrarea Bonus din`).

## 3. Candidates considered

### List item

| Candidate | Grade | Decision |
| --- | --- | --- |
| `item 2 of rewards` | B+ | **Recommended.** Same noun as `remove item 2 from rewards`. `of` is safe in every existing sentence. |
| `the second item of rewards` (any ordinal) | A | Only `first` and `last` recommended (§4.1). |
| `item 2 in rewards` | B | Rejected. `in` already separates parts of `insert 5 at 2 in rewards`, which makes lines ambiguous. |
| `rewards item 2`, `rewards's item 2` | C | Rejected: possessive word order is hard to read in sentences. |
| RO `elementul 2 din rewards` | B+ | **Recommended.** Copies `elimină elementul 2 din rewards`. |
| RO `elementul 2 al listei rewards` | B | Rejected: longer, and the genitive `al listei` must agree with the collection type. |
| RO `al doilea element din rewards` | A | Deferred: Romanian ordinals after "first" have two words and change with gender. |

### Dictionary entry

| Candidate | Grade | Decision |
| --- | --- | --- |
| `the Bonus entry in settings` | A/B | **Recommended.** Same words as the existing write form. |
| `the Bonus entry of settings` | B | Rejected: avoids the `in` conflict, but gives one concept two prepositions (write with `in`, read with `of`). |
| `the value of Bonus in settings` | B | Rejected: `value` is already a type word (`gives back a value`). |
| RO `intrarea Bonus din settings` | A/B | **Recommended.** Copies `setează intrarea Bonus din settings la 1`. |

## 4. Open questions and recommended answers

### 4.1 Ordinals

**Recommend only `first` and `last`** (Romanian `primul`, `ultimul`).

- They are the common game cases (first place, last checkpoint) and are single
  words in both languages.
- `second` through `tenth` add vocabulary for little gain. Romanian ordinals
  after "first" are two words that change with gender (`al doilea element`,
  `a doua intrare`). Numbers already cover them: `item 2 of rewards`.
- `the last item of X` reads X twice (once for its length, once for the item).
  If X is a function call, that function would run twice; the overnight
  sprint fixed this class of bug (OVN-002). **Recommend: after `last`, the list
  must be a variable name or a read made only of variables.** A function call
  gets a diagnostic asking to save the list in a variable first.
- The last item of an empty list gives the existing runtime error
  `Use a finite number between 1 and 0.`, which is accurate but unfriendly.
  See §8 for a possible later improvement.

### 4.2 Positions from variables or expressions

**Recommend: a whole number, one variable name, or a calculation in parentheses.**

- `item 3 of rewards` and `item position of rewards`: the position is one word,
  so the boundary is obvious.
- `item (position + 1) of rewards`: the parentheses show where the position ends.
- `item position + 1 of rewards` is **rejected** with a diagnostic suggesting
  parentheses. The parser could find the boundary at `of`, but a reader can't
  easily tell whether `+ 1` belongs to the position or to the result.
- A whole-number position keeps today's build-time check (1 to 256). A position
  from a variable is checked when the script runs, as `rewards[position]` is
  today.

### 4.3 Nested collections

**Recommend: allowed, read from left to right as English does.**

`item 1 of item 2 of grid` means item 1 of (item 2 of grid), the same as
`grid[2][1]`. Mixed forms work too: `the Coins entry in item 1 of players`. The
existing expression depth limit (64) applies. Examples and guides should show
at most two levels; for deeper data, `grid[2][1]` is shorter.

### 4.4 Quoted and spaced keys

**Recommend: exactly the rules of the existing write form.**

- A bare key is literal text with its spelling and case kept:
  `the Bonus entry in settings` reads the key `"Bonus"`.
- Quote keys with spaces, or keys that are grammar words:
  `the "Player Bonus" entry in settings`, `the "in" entry in settings`.
- A bare key is **never a variable**: `the playerName entry in settings` reads
  the literal key `"playerName"`. For a key held in a variable, keep using
  `settings[playerName]`. This matches the write form. Because this is a likely
  beginner mistake, the editor should show a hint when a bare key has the same
  name as a declared variable (§6).
- Romanian keys keep their diacritics: `intrarea "Bonus de început" din settings`.

### 4.5 Where a read may appear

**Recommend: anywhere a value is accepted today**, including show, remember,
set … to, conditions, arithmetic, `joined with`, function inputs, return and
`length of`. The exceptions are slots that take only one word, which can't hold
a read (§4.6, item 7).

- A read is one operand. `item 1 of rewards + 5` means
  (item 1 of rewards) + 5.
- The collection after `of` / `in` / `din` is a single operand: a name, another
  read, a function call, an indexed value or a parenthesised expression. This is
  the same binding `length of` uses today.
- **Not a write target.** `set item 1 of rewards to 5` is not part of this
  proposal; it keeps failing and the diagnostic points to `set rewards[1] to 5`.
  Natural list-item writes would be a separate proposal (§8).

### 4.6 Overlaps with existing grammar

These conflicts were checked against the current packs, `values.py`
and `parser.py`.

1. **The words are valid variable names today.** `remember item as 4`,
   `remember entry as 4`, `remember first as 1` and `remember of as 2` all
   compile. `for each item in rewards` is common in examples.
   **Rule:** a read is recognised only by its complete shape. `item` must be
   followed by a position and then `of`; `the` must be followed by
   `first item of`, `last item of`, or a key and `entry in`.
   Otherwise every word keeps its current meaning: `show item` and
   `show item + 1` still use the variable. No program that compiles today can
   change meaning, because every read shape is a compile error today (§1).
2. **A loop variable called `item`** can sit next to a read:
   `show item 1 of rewards` is a read, `show item` is the loop variable. Both are
   valid, but they're confusing to read together. Examples should not name a
   loop variable `item` when they also use reads.
3. **A function called `item`:** `item(2)` stays a call. `item (2) of rewards`
   is a read, recognised because `of` follows.
4. **`of` in property reads** (`Transparency of Door`) begins with a property
   word, and a read begins with `item` or `the`, so the two never overlap.
   `length of item 1 of rewards` combines them correctly.
5. **Statement splitting.** The statement parser tries every possible split of
   a line, and if more than one split fits, it rejects the line as ambiguous.
   - English `of` never separates an expression from the rest of a sentence.
     It appears in `set interaction key of …`, `restore color of …` and similar,
     but always before an object name. **List reads are safe in every statement.**
   - English `in` separates parts of `insert {value} at {index} in {collection}`.
     A dictionary read in the *position* of `insert` splits two ways:
     `insert 5 at the Slot entry in config in rewards`.
     **This is rejected as ambiguous.** A read in the *value*
     (`insert the Slot entry in config at 1 in rewards`) splits only one way.
   - Romanian `din` separates parts of `elimină elementul {index} din {collection}`.
     Any Romanian read in that position is ambiguous:
     `elimină elementul elementul 1 din positions din rewards`.
   - **Recommend accepting both limitations** with a specific diagnostic (§6):
     save the value in a variable first, or use indexed notation. Both cases are
     rare, and they fail safely without producing wrong code.
   - `for each {name} in {collection}` is safe, because the loop name is one word.
   - These results come from running the current parser's split step on
     hypothetical lines; that step doesn't parse expressions, so it already
     shows how a read would split. Two splits: the `insert … at <read> in …`
     line and the Romanian `elimină elementul <read> din …` line. One split:
     the `insert` value case, `remove item <read> from …`,
     `for each x in <read>`, `set … to <read>` (both languages),
     `inserează <read> la 1 în …`, `restabilește culoarea Door din <read>`,
     and `wait <read> seconds`, `repeat <read> times` and
     `change … property … to <read>`.
6. **Writing an entry from a read:**
   `set the Bonus entry in settings to the Coins entry in bank` splits only one
   way, at `to`, and so does its Romanian equivalent.
7. **Slots that take exactly one word.** Some existing sentences accept only a
   single word in a slot, so a multi-word read can't go there at all:
   - the start and end of a counted loop: `count i from … to …`. Today
     `count i from rewards[1] to 5` works because `rewards[1]` is one word, and
     even `count i from (1 + 1) to 5` is rejected;
   - the saved value in `restore color of Door from …` and
     `restore material of Door from …`, which must be one variable name;
   - coordinates without commas: `move Door to item 1 of xs 2 3` doesn't fit,
     but `move Door to item 1 of xs, 2, 3` does. This already matches the rule
     that expressions in coordinates need commas.

   **Recommend not changing these sentences** in this proposal. Changing them
   would alter existing grammar. Instead, give the specific diagnostic in §6:
   save the value in a variable first, or use `rewards[1]`.
8. **Romanian `și` and English `and`** stay Boolean operators; reads don't use
   them.
9. **Articles.** Today `the` is only accepted before object references and
   function types. Reads add `the` only as the first word of a read. Romanian
   has no separate article: `elementul`, `intrarea`, `primul` and `ultimul`
   carry it as a suffix.

## 5. Meaning: how each read compiles

Every read compiles to the **existing** `ir.Index(collection, key)` node, the
same node `rewards[2]` produces today. No new IR nodes, backend code or runtime
helpers are needed. The generated Luau calls the existing `_nv_index` helper.

| Sentence | IR | Identical to |
| --- | --- | --- |
| `item 2 of rewards` | `Index(rewards, Number(2))` | `rewards[2]` |
| `item position of rewards` | `Index(rewards, position)` | `rewards[position]` |
| `item (i + 1) of rewards` | `Index(rewards, Binary(+, i, 1))` | `rewards[i + 1]` |
| `the first item of rewards` | `Index(rewards, Number(1))` | `rewards[1]` |
| `the last item of rewards` | `Index(rewards, Length(rewards))` | `rewards[length of rewards]` |
| `the Bonus entry in settings` | `Index(settings, Literal("Bonus"))` | `settings["Bonus"]` |
| `item 1 of item 2 of grid` | `Index(Index(grid, Number(2)), Number(1))` | `grid[2][1]` |

The type checks are the indexed ones: a list position must be a number (a
literal from 1 to 256), and a dictionary key must be text. A collection of the
generic type `value` is checked when the script runs.

Runtime errors stay as they are:

| Case | Existing runtime message (EN / RO) |
| --- | --- |
| Position past the end, or 0 | `Use a finite number between 1 and N.` / `Folosește un număr finit între 1 și N.` |
| Missing dictionary key | `Missing dictionary key.` / `Cheia lipsește din dicționar.` |
| Not a collection | `Index a list or dictionary.` / `Indexează o listă sau un dicționar.` |

## 6. Diagnostics (draft wording)

These are new messages for build-time errors. Existing messages (unknown
variable, a literal position outside 1–256, wrong key type) stay unchanged.

| Case | English draft | Romanian draft (awaiting review) |
| --- | --- | --- |
| `item 1 of settings` on a dictionary | `'settings' is a dictionary. Read an entry like this: the Bonus entry in settings.` | `'settings' este un dicționar. Citește o intrare așa: intrarea Bonus din settings.` |
| `the Bonus entry in rewards` on a list | `'rewards' is a list. Read an item like this: item 1 of rewards.` | `'rewards' este o listă. Citește un element așa: elementul 1 din rewards.` |
| `item of rewards` | `Say which item to read, for example: item 1 of rewards.` | `Spune ce element citești, de exemplu: elementul 1 din rewards.` |
| `item 1 of` or `the first item of` | `Say which list to read from, for example: item 1 of rewards.` | `Spune din ce listă citești, de exemplu: elementul 1 din rewards.` |
| `item i + 1 of rewards` | `Put a calculated position in parentheses: item (i + 1) of rewards.` | `Pune o poziție calculată între paranteze: elementul (i + 1) din rewards.` |
| `the entry in settings` | `Say which entry to read, for example: the Bonus entry in settings. Quote keys that contain spaces.` | `Spune ce intrare citești, de exemplu: intrarea Bonus din settings. Pune între ghilimele cheile cu spații.` |
| `the last item of makeList()` | `Save the list in a variable first, so it is read only once: remember items as makeList()` | `Salvează mai întâi lista într-o variabilă, ca să fie citită o singură dată: reține items ca makeList()` |
| Read inside `insert … at … in …` / `elimină elementul … din …` | `This line can be read in more than one way, because the value also uses 'in'. Save the value in a variable first, or write settings["Slot"].` | `Această linie poate fi înțeleasă în mai multe feluri, deoarece valoarea folosește și 'din'. Salvează mai întâi valoarea într-o variabilă sau scrie settings["Slot"].` |
| Read in a one-word slot: `count i from item 1 of rewards to 5`, `restore color of Door from item 1 of colors` | `This part of the sentence takes one word. Save the item in a variable first, or write rewards[1].` | `Această parte a propoziției primește un singur cuvânt. Salvează mai întâi elementul într-o variabilă sau scrie rewards[1].` |
| `set item 1 of rewards to 5` | `To change an item, write: set rewards[1] to 5.` | `Ca să schimbi un element, scrie: setează rewards[1] la 5.` |
| Editor hint only: bare key equals a variable | `'playerName' is used as the literal key "playerName". To use the variable's value, write settings[playerName].` | `'playerName' este folosit ca cheia text "playerName". Pentru valoarea variabilei, scrie settings[playerName].` |

## 7. Compatibility

- **Indexed notation stays fully supported and unchanged**, for reads and
  writes: `rewards[1]`, `settings["Bonus"]`, `grid[2][1]`, `rewards[i + 1]`.
- Variables, loop variables and functions named `item`, `entry`, `first`,
  `last`, `of` or `the` keep working (§4.6).
- No program that compiles today changes meaning, because every new shape is a
  compile error today.
- Packs gain entries; nothing is removed. The new words live in each pack's
  expression vocabulary next to `length of`, so English and Romanian stay data.
  The pack validator may need a small schema addition for them.
- The instruction catalog grows beyond 83 entries. The fixed coverage checklist
  (15/21) and its probes do not change.
- Protected files listed in AGENTS.md are unaffected: no IR, backend or helper
  change.

Existing tests that must keep passing unchanged:

| Module | Tests most related to collections |
| --- | --- |
| `tests/test_sprint.py` | `test_nested_collections_and_indexed_assignment_ir_parity`, `test_collections_type_and_scope_errors`, `test_collection_function_return_paths_and_local_scope`, `test_dictionary_iteration_aliases_and_missing_key_errors`, `test_dynamic_type_indices_entry_and_allocation_budgets`, `test_script_collection_lifetime_and_pending_scheduler_limits`, `test_dynamic_collection_function_type_and_loop_exit_parenting` |
| `tests/test_clarity.py` | `test_entry_assignment_ir_and_literal_key_spelling`, `test_entry_assignment_nested_values_and_scopes`, `test_entry_assignment_romanian_parity_and_overlap_rejection`, `test_dictionary_writes_preserve_aliases_case_and_runtime_guards`, `test_both_styles_execute_collection_inputs_and_nested_expressions` |
| `tests/test_function_calls.py`, `tests/test_function_answers.py` | collection-argument, nested-call and Boolean-boundary tests (`for each item` loops, `length of`) |
| `tests/test_overnight_stability.py` | `test_generic_nil_list_entries_fail_instead_of_truncating`, `test_generic_false_list_entries_keep_all_slots` |
| Everything else | the full suite: `tools\run_checks.py` (427 tests today) and `--browser` (173 Edge checks) |

## 8. Out of scope (possible later proposals)

- Natural list-item writes such as `set item 1 of rewards to 5`.
- Ordinals beyond `first` and `last`.
- Natural computed dictionary keys (`the entry named playerName in settings`).
- A friendlier runtime message for an empty list or a position past the end.
  This is a diagnostic change and would need its own task.
- Membership and search (`if rewards contains 5`), slices and ranges.

## 9. Test plan (after approval)

Every case is tested in English and in Romanian, with and without diacritics,
using the existing test style.

1. **Same IR as indexed notation:** for every row of §5, `compile_ir` of the
   natural form equals the indexed form, in both languages.
2. **Runtime through official Luau and the existing simulated host:** correct
   values for numbers, variables, parentheses, first, last, nested and mixed
   reads; the existing errors for a position past the end, an empty list with
   `last`, and a missing key.
3. **Where reads appear:** show, remember, set … to, if/while conditions,
   arithmetic, `joined with`, function inputs, saved answers, return and
   `length of`.
4. **Identifiers are preserved:** variables, loop variables and functions named
   `item`, `entry`, `first`, `last`, `of` and `the` still compile and run as
   before; `item(2)` stays a call.
5. **Keys:** case kept, quoted keys with spaces, quoted grammar words,
   Romanian diacritics inside keys, and a bare key that matches a variable name
   is read as literal text.
6. **Rejections:** each §6 diagnostic, with its code and source span: `item of
   x`, `item 1 of`, unparenthesised calculations, a list read on a dictionary
   and the reverse, `last` on a function call, the two ambiguous
   `insert` / `elimină` lines, reads in one-word slots (`count`, `restore`,
   coordinates without commas), and `set item 1 of rewards to 5`.
7. **Splitting:** every one-split case listed in §4.6 parses exactly one way in
   both languages, and the two two-split cases give the ambiguity diagnostic.
8. **Bounded property test:** generated positions and keys, comparing natural
   and indexed IR with a fixed seed, as the overnight sprint did.
9. **Editor (Edge):** completions after `item` and `the`, guide entries, the
   bare-key hint, and errors clearing after a fix, in both languages.
10. **Regression:** `tools\run_checks.py --browser` passes. The catalog check,
    the EN/RO example parity check and the guide-program check include the new
    examples.

## 10. Example programs (to add after approval)

`examples/collection_reads.nir`:

```text
remember rewards as [10, 25, 50]
create a dictionary named settings
set the Bonus entry in settings to 5
set the "Daily Limit" entry in settings to 3

show the first item of rewards
show item 2 of rewards
show the last item of rewards

remember position as 2
show item (position + 1) of rewards

remember bonus as the Bonus entry in settings
if the Bonus entry in settings is greater than 3
    show "Bonus is high"
end
show the "Daily Limit" entry in settings

remember grid as [[1, 2], [3, 4]]
show item 1 of item 2 of grid
```

`examples/collection_reads-ro.nir`:

```text
reține rewards ca [10, 25, 50]
creează un dicționar numit settings
setează intrarea Bonus din settings la 5
setează intrarea "Daily Limit" din settings la 3

afișează primul element din rewards
afișează elementul 2 din rewards
afișează ultimul element din rewards

reține position ca 2
afișează elementul (position + 1) din rewards

reține bonus ca intrarea Bonus din settings
dacă intrarea Bonus din settings este mai mare decât 3
    afișează "Bonusul este mare"
sfârșit
afișează intrarea "Daily Limit" din settings

reține grid ca [[1, 2], [3, 4]]
afișează elementul 1 din elementul 2 din grid
```

The expected output is the same in both languages, apart from the Romanian
text line: `10`, `25`, `50`, `50`, a high-bonus message, `3`, then `3`.

## 11. Decisions needed from the owner

Implementation starts only after explicit approval of these decisions:

| # | Decision | Recommendation |
| --- | --- | --- |
| D1 | English list read | `item N of list` |
| D2 | English dictionary read | `the Key entry in dictionary`, with `the` optional as in the write form |
| D3 | Romanian forms | `elementul N din listă`, `intrarea Cheie din dicționar`, pending native review |
| D4 | Ordinals | `first`/`last` only (`primul`/`ultimul`); after `last`, a variable or a read chain only |
| D5 | Positions | a number, one variable, or a calculation in parentheses |
| D6 | Nesting | allowed; examples show at most two levels |
| D7 | Keys | literal only, as in the write form; the editor hints when a bare key equals a variable |
| D8 | Known limits | accept, each with a specific diagnostic: a read in the position of `insert … at … in …` (EN) or `elimină elementul … din …` (RO) is ambiguous; one-word slots (`count … from … to …`, `restore … from …`, coordinates without commas) can't hold a read |
| D9 | Writes | natural list-item writes stay out of scope |
