# Language pack format, schema version 1

Clarity sprint 2 adds the optional `function_call` operation, with required `name`
and optional expression `arguments`. Bundled packs declare separate no-input and
with-input sentence templates. English uses `run the function called`; Romanian
uses `execută funcția numită`, with its existing accent folding. No new pack-level
configuration was introduced. Localized `function_call_*` intelligence messages
supply direct call diagnostics. Older packs without this operation keep their
previous expression-call behavior. See [the exact forms](CLARITY_SPRINT_2.md).

## M3 optional extension and continuation

M3 operations use the existing `logic`-enabled schema and unchanged top-level pack format. `m3_pack.py` defines their language-neutral fields; literal phrases belong in the pack:

| Operation | Required fields |
| --- | --- |
| `instance` | `class` (classname phrase), `name` |
| `parent_object` | `reference`, `container` (reference/service name) |
| `find` | `class`, `name`, `container`, `alias` |
| `prompt`, `interact` | `reference` |
| `prompt_key` | `reference`, `key` (name slot, validated as an unquoted letter) |
| `prompt_property` | `reference`, `property`, `value` (expression) |
| `stat`, `number_stat`, `stat_set` | `name`, `value` (expression) |
| `stat_increase`, `stat_decrease` | `name`, `amount` (expression) |
| `stat_reset` | `name` |
| `stat_read` | `name`, `alias` |

Optional `vocabulary.classes` maps localized class phrases to the eight closed class names in `instances.py`. Exact Roblox class names are also recognized. `vocabulary.properties` can map only to registered properties; semantic validation still checks the actual target class, type and range. The M1 `containers` vocabulary/rendering stays Workspace-only for compatibility; the new parent/find operations handle the three supported service names and typed object references.

M3 feature diagnostics/descriptions are optional for older packs without these operations. Core M3 operations require their core messages; collection/function/continuation operations additionally require `expansion_pack.MESSAGES`. Each enabled operation requires its `action_<operation>` description. Older A–C packs do not need diagnostics for features they do not enable. Placeholder validation and unknown-key rejection remain active. `interact`, hold events, functions and stat declarations require top-level context; stat operations require player context and returns require function context. Command metadata must match the declared contexts.

`expansion_pack.py` adds collection declarations/edits/iterations, typed functions/returns, delays, prompt settings/hold events, stored property setters and approved method statements. Fields are explicit expression/name/reference/indexed/type slots. `vocabulary.types` accepts number/string/boolean/list/dictionary/value/nil/color/vector/material, with localized words mapped to canonical types. `logic.syntax` provides localized `length`, `list`, `nil`, `none`, and property `of` phrases. `intelligence.articles` is an optional validated list of up to four article words. The existing version-1 envelope is unchanged.

Sentence patterns can put named arguments in each language's grammatical order; scoped prefixes/words/forms remain data. Expression operators/phrases are localized separately. Current typed parameters use type then identifier, separated by commas, and property expressions use property/of/object; future packs needing different expression orders will need an explicit validated syntax extension, not global word replacement. There is no permanent English-only public IR contract. A future Latvian/community pack should be versioned, checked for ambiguity, tested for IR/behavior parity and reviewed by native speakers. No marketplace/creator or unreviewed pack execution is included here.

Use distinct verbs when broad expression/reference slots would overlap. Attachment uses `attach` / `atașează`, generic creation uses `create instance` / `creează obiect`, and score updates include `player stat` / `scorul jucătorului`. Scoped synonyms never rewrite names or strings. Bundled forms, no-diacritic Romanian and IR equivalence are tested in `tests/test_m3.py`. The generated catalog has 54 entries, including expression guides; run `tools/build_catalog.py --check` after edits.

## Existing format reference

Packs are UTF-8 JSON files. They define grammar, vocabulary, reference forms, output sentences, and diagnostics. They cannot supply Python, plugins, callbacks, regular expressions, or executable code. `nirvana.language_pack.from_dict` is the authoritative schema and conflict validator; `load_pack` additionally rejects duplicate JSON keys and files over 128 KiB.

Start by copying [`en.json`](../nirvana/packs/en.json) or [`ro.json`](../nirvana/packs/ro.json), then translate the literal words, vocabulary, reference forms, rendering sentences, and diagnostic messages. Keep operation names and field keys unchanged. Test a contribution without installing it:

```powershell
.\nirvana.cmd check examples\my-language.nir --pack community\my-pack.json
.\nirvana.cmd build examples\my-language.nir --pack community\my-pack.json
.\nirvana.cmd translate examples\demo.luau --to nirvana --pack community\my-pack.json --out community\roundtrip.nir
```

Bundled packs live in `nirvana/packs/<id>.json` and are selected with `--language <id>`. Custom paths are selected only through `--pack`, so a language ID cannot act as a filesystem path.

## Required top-level fields

All base fields below are required; unknown fields are errors. M2 adds an optional `logic` extension described below. Packs without it remain supported for M1 commands.

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1` |
| `id` | Lowercase ASCII identifier matching `[a-z][a-z0-9-]{0,31}` |
| `name` | Human-readable language name, 1–80 characters |
| `rules` | 1–100 grammar rule objects |
| `vocabulary` | Required `colors` and `containers`; optional `properties`, `materials` and M3 `classes` maps |
| `references` | Exactly `all`, `single`, and `ordinal` lists |
| `aliases` | Up to 20 declarative suffix aliases; use `[]` if none |
| `render` | All canonical output templates listed below |
| `diagnostics` | All diagnostic templates listed below |

## Grammar rules

Each rule contains exactly `op`, `pattern`, and `defaults`:

```json
{"op":"create", "pattern":"build a part called {name}", "defaults":{"count":1}}
```

A pattern is up to 200 characters with single spaces. Placeholders occupy whole words, occur once, and use only the fields allowed for their operation. Literals match case insensitively with Unicode NFC normalization. Literal quotes, braces outside placeholders, and `#` are rejected. Defaults supply fields absent from the sentence; only integer counts and booleans are allowed as defaults (creation 1–128, M2 repetition 0–1000). A field cannot occur both in the pattern and defaults.

| Operation | Required fields | Optional fields |
| --- | --- | --- |
| `create` | `count` | `name`, `unparented` (boolean default) |
| `color` | `reference`, `color` | — |
| `rgb` | `reference`, `r`, `g`, `b` | — |
| `parent` | `reference`, `container` | — |
| `size`, `position` | `reference`, `x`, `y`, `z` | — |
| `anchor` | `reference`, `value` (boolean default) | — |
| `name` | `reference`, `name` | — |

`count` consumes one signed integer token. Numeric channels/axes consume one decimal or scientific number token. `name` consumes one ordinary word or one JSON-style double-quoted string. `reference` consumes one or more words, or one quoted name. `color` and `container` consume vocabulary entries, including multiword entries. Boolean fields come from defaults, e.g. `{"value":false}` for an unanchor rule.

Word order comes from the pattern. A pack could define `tint {color} onto {reference}` instead of `color {reference} {color}`, with the corresponding output template. No parser changes are necessary.

The loader builds token automata and rejects rules whose accepted sentence shapes overlap, even when their text differs. For example, `color {reference} {color}` conflicts with `color {reference} green` when green is in the color vocabulary. Some seemingly distinct patterns overlap because references can contain multiple words. Use a distinct verb or an unambiguous separator.

## Vocabulary and references

```json
{
  "vocabulary": {
    "colors": {"green":[0,255,0], "blue":[0,0,255]},
    "containers": {"workspace":"workspace"}
  },
  "references": {
    "all":["all parts"],
    "single":["the part"],
    "ordinal":["part number {index}"]
  },
  "aliases": []
}
```

Vocabulary maps each contain 1–100 entries. Color values are exactly three integer channels from 0 to 255; booleans are not integers here. Container values must be `"workspace"` in v0.1. Duplicate normalized vocabulary keys are rejected. Each reference list contains 1–20 phrases; ordinal forms must contain a standalone `{index}` exactly once. Intersecting reference forms are rejected. References are evaluated against the current script's created objects, never the Roblox data model.

Romanian's `{"suffix":"ă","replacement":"a"}` adds an alias to unquoted name references. Transformations apply once to the original normalized name; they do not mutate the object name or chain. Ambiguous results are errors. Quoting a reference disables suffix aliases and reserved selector recognition. It does not disable case-insensitive name comparison.

Source names retain their exact spelling in `.Name`. Grammar never infers a displayed name from an internal identifier. Numbered references maintain identity when names are absent or duplicated.

## Output templates

The `render` map requires these exact keys and placeholders:

| Keys | Placeholders |
| --- | --- |
| `create`, `create_unparented` | none |
| `create_named`, `create_named_unparented` | `{name}` |
| `reference` | `{index}` |
| `name` | `{reference}`, `{name}` |
| `color` | `{reference}`, `{color}` |
| `rgb` | `{reference}`, `{r}`, `{g}`, `{b}` |
| `parent` | `{reference}`, `{container}` |
| `size`, `position` | `{reference}`, `{x}`, `{y}`, `{z}` |
| `anchor`, `unanchor` | `{reference}` |

Templates are at most 300 characters. Every required placeholder appears exactly once. Python attribute access, indexing, conversions, and formatting specifications are prohibited. The writer quotes names itself; do not add quotes around `{name}`. `reference` must equal one ordinal reference pattern. Every instruction template is checked against the pack's grammar using representative values, including quoted multiword names. Changed field values, creation modes, and anchoring semantics are rejected.

## Diagnostics

The `diagnostics` map requires these keys:

- `syntax`, `suggestion`, `understood`: exactly `{text}`.
- `unknown_reference`, `ambiguous_reference`: exactly `{reference}`.
- `reference_help`: exactly `{examples}`.
- `empty_selection`, `quantity`, `number`, `size`, `rgb`, `name`, `ambiguous_syntax`: no placeholders.
- `action_create`, `action_color`, `action_rgb`, `action_parent`, `action_size`, `action_position`, `action_anchor`, `action_name`: no placeholders; short descriptions of the understood action.

Use plain, encouraging language. The CLI adds filename, line number, source text, understood action, and correction when available. Syntax suggestions are advisory; the compiler never executes a guessed correction. Luau subset reader errors are currently in English.

## Contribution checks

Add positive/negative sentences, reference ambiguity cases, and both Luau round trips to `tests/test_compiler.py`. Ensure your pack's output recompiles to the same IR trace. Run the Python tests and official Luau syntax checks described in [VALIDATION.md](VALIDATION.md). This repository contains no marketplace, pack download service, or moderation server.

## M2 extension

`schema_version` remains 1. Supplying `logic` enables structured operation schemas and requires the current diagnostic templates in `m2_pack.py`. Older custom M2 packs must add the new messages before loading; M1-only packs remain supported. Logic requires `comparisons` and `operators`, with an optional `booleans` map:

```json
{
  "comparisons": {"equal to":"eq", "not equal to":"ne", "above":"gt", "below":"lt", "at least":"ge", "at most":"le"},
  "operators": {"and":"and", "or":"or", "not":"not"},
  "booleans": {"true":true, "false":false}
}
```

All six comparison meanings and all three operator meanings are required. Each map has up to 24 literal phrases; synonyms and multiword phrases are supported. Duplicate normalized phrases and comparison/operator collisions are rejected. Phrase matching uses longest matching phrase; expression precedence is fixed by language semantics, not English words. Packs still cannot provide executable parsers or regexes.

| Operation | Required fields | Optional fields |
| --- | --- | --- |
| `if`, `elseif`, `while` | `condition` (expression tokens) | — |
| `otherwise`, `end` | none | — |
| `remember`, `assign` | `name`, `value` (expression) | — |
| `show` | `value` (expression) | — |
| `increase`, `decrease` | `name`, `amount` (expression) | — |
| `repeat` | `count` (expression; legacy integer default allowed) | — |
| `count` | `name`, `start`, `stop` (single operands) | — |
| `break`, `continue` | none | — |
| `wait` | `seconds` (expression) | — |
| `touch`, `untouch` | `reference` | — |
| `damage`, `heal` | `amount` (expression) | — |
| `property` | `reference`, `property` (name), `value` (expression) | — |
| `destroy` | `reference` | — |
| `action` | `name` | `parameter` (name) |
| `call` | `name` | `amount` (expression) |

An operand is one numeric literal or remembered identifier. Expressions use shared typed parsing with arithmetic, parentheses, text/booleans, comparisons and logical operators. The optional boolean map must provide exactly two distinct normalized identifiers for true/false; without it the default words are true/false. Numeric M1 axis fields also accept single numeric identifiers when logic is enabled; commas delimit three full expressions. Packs without logic accept comma-separated literals and reject expression axes cleanly. Grammar patterns use these fields just like M1. Block-opening rules require an `end` rule; alternatives require `if`. The parser constructs nested blocks with source locations. Reverse translation still uses the original M1 `render` map.

Optional property/material maps translate localized words into the explicit whitelists in `language_pack.py`; arbitrary engine property/class names are rejected. A property word occupies one name slot; material values must be single unquoted vocabulary words. See [LANGUAGE.md](LANGUAGE.md) for allowed targets and bounds. Completion uses the same rules/maps and therefore picks up translated forms automatically.

Structured diagnostics are defined by `nirvana/m2_pack.py:MESSAGES` and shown completely in the bundled packs. Additional fields include `type_mismatch` (`expected`, `actual`), property diagnostics (`name`), `resource_limit` (`limit`), and `missing_argument` (`prefix`, `expected`); the `expected_*` and `action_*` descriptions have no placeholders. These follow the same safe-template restrictions as M1 diagnostics. Use that schema as the complete authoritative list.

Add M2 examples and diagnostic cases to `tests/test_m2.py`. For bundled language changes, regenerate `nirvana/data/instructions.json` with `tools/build_catalog.py`; its tests check grammar coverage and example equivalence. The event registry in `m2_pack.py` describes supported event kinds/player-context capability; the Luau event registry handles target-specific generation. Adding actual event behavior is a compiler change, not arbitrary pack code.


## Shared command intelligence

Bundled packs include optional `intelligence` with `commands`, `messages`, `accent_insensitive`, and `terms`. Packs without this section retain canonical recognition and legacy diagnostic descriptions. For an enabled operation, a command definition contains exactly:

- `semantic_id`, `primary`, `description`, `category`, `concept` (strings).
- `contexts`: any of `top`, `loop`, `if_branch`, `block`, `player`; these guide completions while compiler semantics remain authoritative.
- `argument_labels`: localized labels for every argument in the operation schema.
- `prefixes`: groups `{ "from": "build", "alternatives": ["create", "build", "make", "spawn"] }`. Replacement is anchored to forms for this operation, never performed on source text or globally.
- `words`: whole-token alternative lists scoped to the operation; an empty alternative removes an optional word.
- `forms`: extra `{ "pattern": "…", "defaults": {} }` forms using supported schema fields and already validated defaults.
- `examples` and `mistakes`: nonempty localized lists.

See the bundled JSON for complete examples and required guidance-message placeholders. Semantic IDs are unique within a pack and stable between bundled languages. Prefix groups and forms are bounded to prevent expansion blowups. Identical operation/argument matches collapse; genuinely conflicting meanings are rejected at compilation. Guides filter alternatives to the matched form and defaults, so opposite anchoring states are not called synonyms. Context-incompatible or nonexistent prefixes are not advertised as alternatives.

Optional `logic.arithmetic` maps up to 24 phrases to `+ - * / // % ^ ..`. The shared expression parser enforces precedence/types; metadata cannot execute code. `intelligence.terms` maps supported expression meanings to localized `description`, `category`, `example`. Accent folding applies to grammatical/vocabulary matching, not user identifiers or quoted text. Expression meaning collisions after folding are rejected.

The canonical `rules` and `render` fields remain stable. `LanguagePack.recognition_rules` contains derived accepted forms, while `.commands` exposes `CommandDefinition` records. `tools/build_catalog.py` reads these same definitions; its former separate description inventory was removed. Register future metadata beside the pack grammar and implement actual semantic behavior before documenting new operations. The [Language Intelligence guide](LANGUAGE_INTELLIGENCE.md) describes supported surface forms and limitations.

0.4.0 accepts an optional `diagnostics.coordinate_expressions` template with no placeholders (maximum 300 characters, like other diagnostic templates). It explains that full coordinate/RGB expressions need explicit comma boundaries. Bundled English/Romanian packs include it. Older packs without it still load and use their generic ambiguity message plus a suggested explicit form. All required diagnostics remain required, and unknown diagnostic names are still rejected. See [DEVELOPER_HANDBOOK.md](DEVELOPER_HANDBOOK.md).

The clarity extension adds optional `intelligence.function_syntax`, with exactly
`articles` and `called` (nonempty lists of at most four single words) and `and`
(one connector word). Bundled English uses `a/an/the`, `called`, `and`; Romanian
uses `un/o`, `numit/numită`, `și`. This vocabulary is consulted only for function
type/input positions. Original packs without it still load with compact functions.

Function rules retain the original `name`, `parameters`, `type` fields. New natural
forms use a boolean `natural: true` default, may omit the input clause, and must
either contain `{type}` or explicitly default `procedure: true` for the no-result
shorthand. Compact forms still require all three original fields. The two internal
boolean defaults need no argument labels; all original public labels remain
required. No-result lowering remains a Function/Return in the existing NIR and does
not create an Action. Bounded localized function guidance lives in optional
`intelligence.messages` keys beginning `function_`; old packs retain a generic
signature-message fallback. See [the exact syntax and evidence](CLARITY_SPRINT.md).
