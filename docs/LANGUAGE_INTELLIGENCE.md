# Nirvana Language Guide and command recognition

The bundled packs now define 31 semantic operations, with 171 English and 126 Romanian recognized sentence forms. Existing canonical grammar and reverse rendering remain available. `nirvana/definitions.py` builds recognition forms from each pack's `intelligence.commands`; the parser, completion API, Language Guide, diagnostics and generated Academy catalog consume those definitions. There is no global word replacement or external AI service.

Each operation records a stable semantic ID, primary phrase, localized description/category, expected arguments and their labels, grammatical forms/defaults, operation-scoped prefix/word alternatives, contexts, examples, Luau concept and advice. Legacy `action_*` diagnostic templates remain for pack compatibility; registered command descriptions take precedence. Expression vocabulary and localized `intelligence.terms` explain arithmetic, comparisons, logic and boolean values.

## Equivalent instructions

All these statements create the same named Part and produce the same IR:

```nirvana
create a part named "Block"
build a part called "Block"
make a part named "Block"
spawn a part called "Block"
```

Use one statement when you want one Part. The verbs are alternatives, not additional capabilities. Romanian equivalents include `creează o piesă numită "Bloc"`, `construiește o piesă denumită "Bloc"`, and `fă o piesă numită "Bloc"`. Diacritics may be omitted from grammar/vocabulary (`construieste o piesa denumita "Bloc"`). Names, identifiers and strings retain their accents and identity.

| Operation | English alternatives | Romanian alternatives |
| --- | --- | --- |
| Create | create, build, make, spawn | creează, construiește, fă |
| Destroy | destroy, remove, delete | distruge, șterge, elimină |
| Color | color, colour, tint | colorează, vopsește |
| RGB | paint, recolor | pictează, colorează |
| Size | size, resize | dimensionează, redimensionează |
| Position | move, position | mută, poziționează |
| Anchor | anchor, fix | ancorează, fixează |
| Unanchor | unanchor, unfix | dezancorează, eliberează |
| Remember | remember, store; let … be; define … as | reține, memorează, declară; ține minte … ca |
| Assign | set, change, update; assign … to | setează, schimbă, actualizează; atribuie … lui |
| Increase | increase, raise; add … to | mărește, crește; adaugă … la |
| Decrease | decrease, reduce; subtract … from | micșorează, redu; scade … din |
| Output | show, print, log, display | afișează, arată, scrie |
| Repeat | repeat, loop | repetă, execută de |
| While | while, as long as | cât timp, atâta timp cât |
| Count | count, for | numără, parcurge |
| Else-if / else | otherwise if, else if / otherwise, else | altfel dacă, sau dacă / altfel, în caz contrar |
| Define action | action, define action, function | acțiune, definește acțiunea, funcție |
| Call action | do, run, call | execută, apelează, rulează |
| Property write | change, set, adjust | schimbă, setează, modifică |

Alternatives retain their operation's grammatical arguments. For instance, `add 5 to score` works; `add score by 5` does not. `increase` changes a number relatively, while `set` replaces its value. `anchor` and `unanchor` have opposite defaults and are never displayed as equivalents. Event/player verbs remain restricted to their supported player-contact grammar. Full examples and forms are available through `load_pack().commands`, `nirvana explain spawn`, and the popup.

Capitalization, repeated whitespace, optional creation articles, creation `named/called`, sentence-ending periods/semicolons and comments are supported. A semicolon is a terminator, not a way to put several instructions on one line. Previously valid punctuation in unquoted object names is preserved; quote names when appending a sentence terminator. Reference resolution prefers an exact existing punctuated alias before treating final punctuation as a terminator. Quoted text is never synonym-normalized. Arbitrary English/Romanian, speculative operations and ambiguous parses are rejected.

## Position expressions

These are absolute positions, not relative movement:

```nirvana
remember height as 3
create a part named Block
set the position of Block to -1.5, height + 2, (height * 3)
position Block at 0, height, 5
move Block to 0 height 5
```

Romanian: `setează poziția Block la -1.5, height + 2, (height * 3)` and `poziționează Block la 0, height, 5`. Commas separate three full expressions; the original three whitespace-separated literal/variable axes keep their meaning. Size and RGB also accept comma-separated expressions, with their existing bounds. Negative/decimal/scientific numbers, repeated updates, loops and action parameters work. Generated positions use `Vector3.new`; dynamic axes are checked for numeric type and finite bounds. A single outer tuple such as `(0, 5, 0)` is not supported; use `0, 5, 0` or parentheses around each expression.

## Guide and corrections

The existing local browser demonstration (`nirvana editor`) shows concise descriptions, categories, context-appropriate alternatives, semantic meanings, localized arguments and examples. Expand “Language Guide” for details. Selecting an expression word/phrase shows its own definition. Quotes stay text. Keyboard/mouse interactions, above-caret placement and undo remain available.

`create build a part named "Block"` reports that create and build mean the same operation, with two optional range edits. `creează construiește o piesă numită "Bloc"` behaves equivalently. Both reduced statements must have identical operation and arguments before the compiler calls them redundant. Valid multiword phrases and repetition on separate lines are preserved. Incomplete typing gets hints; compilation rejects incomplete programs. Unknown verbs/words receive localized guidance and source ranges.

Valid top-level Part creations may receive optional missing-position suggestions and unanchored warnings. The position example is explicitly offered for testing; acceptance inserts the displayed coordinates. X/Z are horizontal and Y is height. No coordinates or other source are changed automatically. Explicit anchoring/unanchoring and position writes, even in branches/actions, suppress advice conservatively. Destroyed and block-local creations are excluded; very thin explicitly sized touch Parts receive optional advice without an invented size fix. Advice is not a physics simulation or proof of runtime configuration.

Only the current relevant advice item appears in the popup. Accept fixes explicitly; they preserve indentation and use numbered references to avoid renamed/duplicate-name ambiguity. Every proposed contextual insertion is compiled first. Escape or “Dismiss suggestion” remembers that advice until relevant object code changes, for the current page session. Unrelated edits leave it dismissed. The API returns stable IDs/fingerprints; integrations may store them themselves. At most 12 contextual items are returned.

See [resource configuration](RESOURCES.md), [editor/API details](EDITOR.md) and [verification](VALIDATION.md). This is a working local editor demonstration, not Roblox Studio editor integration.
