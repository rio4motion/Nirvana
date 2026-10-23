"""Strict, data-only language packs. No pack-supplied code or regular expressions."""
import json
import re
import string
import unicodedata
from collections import deque
from dataclasses import dataclass, field, replace
from pathlib import Path
from .limits import MAX_PARTS
from .m2_pack import SCHEMAS as M2_SCHEMAS, MESSAGES as M2_MESSAGES, OPENERS

SCHEMAS = {
    "create": ({"count"}, {"count": "integer", "name": "name", "unparented": "boolean"}),
    "color": ({"reference", "color"}, {"reference": "reference", "color": "colors"}),
    "rgb": ({"reference", "r", "g", "b"}, {"reference": "reference", "r": "number", "g": "number", "b": "number"}),
    "parent": ({"reference", "container"}, {"reference": "reference", "container": "containers"}),
    "size": ({"reference", "x", "y", "z"}, {"reference": "reference", "x": "number", "y": "number", "z": "number"}),
    "position": ({"reference", "x", "y", "z"}, {"reference": "reference", "x": "number", "y": "number", "z": "number"}),
    "anchor": ({"reference", "value"}, {"reference": "reference", "value": "boolean"}),
    "name": ({"reference", "name"}, {"reference": "reference", "name": "name"}),
}
ALL_SCHEMAS = {**SCHEMAS, **M2_SCHEMAS}
RENDERS = {
    "create": set(), "create_named": {"name"}, "create_unparented": set(),
    "create_named_unparented": {"name"}, "reference": {"index"},
    "name": {"reference", "name"}, "color": {"reference", "color"},
    "rgb": {"reference", "r", "g", "b"}, "parent": {"reference", "container"},
    "size": {"reference", "x", "y", "z"}, "position": {"reference", "x", "y", "z"},
    "anchor": {"reference"}, "unanchor": {"reference"},
}
MESSAGES = {
    "syntax": {"text"}, "suggestion": {"text"}, "understood": {"text"},
    "unknown_reference": {"reference"}, "ambiguous_reference": {"reference"},
    "empty_selection": set(), "quantity": set(), "number": set(),
    "size": set(), "rgb": set(), "name": set(), "ambiguous_syntax": set(),
    "reference_help": {"examples"},
    **{f"action_{op}": set() for op in SCHEMAS},
}
from .m3_pack import MESSAGES as M3_MESSAGES, SCHEMAS as M3_SCHEMAS
OPTIONAL_MESSAGES = {"coordinate_expressions": set(), **M3_MESSAGES}
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z", re.ASCII)
INTEGER = re.compile(r"[+-]?\d+\Z", re.ASCII)
SLOT = re.compile(r"\{([a-z]+)\}\Z")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


class PackError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise PackError(message)


def template_fields(value, allowed):
    require(isinstance(value, str) and 0 < len(value) <= 300, "Templates must be nonempty strings up to 300 characters.")
    try:
        fields = []
        for _, field, spec, conversion in string.Formatter().parse(value):
            if field is not None:
                require(field in allowed and not spec and not conversion, f"Unsafe or unknown template field: {field}")
                fields.append(field)
        require(set(fields) == allowed and len(fields) == len(allowed), f"Template must contain exactly {sorted(allowed)}: {value}")
    except ValueError as exc:
        raise PackError(str(exc)) from exc


@dataclass(frozen=True)
class Rule:
    op: str
    pattern: str
    tokens: tuple[str, ...]
    defaults: dict


@dataclass(frozen=True)
class LanguagePack:
    id: str
    name: str
    rules: tuple[Rule, ...]
    vocabulary: dict
    references: dict
    aliases: tuple[dict, ...]
    render: dict
    diagnostics: dict
    logic: dict | None = None
    intelligence: dict = field(default_factory=dict)
    commands: dict = field(default_factory=dict)
    recognition_rules: tuple = ()

    def key(self,text):
        value=normalize(text)
        if self.intelligence.get('accent_insensitive'):
            return ''.join(c for c in unicodedata.normalize('NFD',value) if not unicodedata.combining(c))
        return value

    def message(self, key, **values):
        if key.startswith('action_') and key[7:] in self.commands:
            return self.commands[key[7:]].description
        return self.diagnostics[key].format(**values)


def _automaton(rule, vocabulary, types=None):
    """Small token NFA, used to reject intersecting grammar rules at load time."""
    edges = {}
    counter = 0
    current = 0

    def state():
        nonlocal counter
        counter += 1
        return counter

    def edge(a, matcher, b):
        edges.setdefault(a, []).append((matcher, b))

    for token in rule.tokens:
        target = state()
        slot = SLOT.fullmatch(token)
        if not slot:
            edge(current, ("literal", normalize(token)), target)
        else:
            kind = (types or ALL_SCHEMAS[rule.op][1])[slot[1]]
            if kind in vocabulary:
                for word in vocabulary[kind]:
                    words = word.split()
                    branch = current
                    for i, word_token in enumerate(words):
                        dest = target if i == len(words) - 1 else state()
                        edge(branch, ("literal", normalize(word_token)), dest)
                        branch = dest
            else:
                edge(current, (kind, ""), target)
                if kind in {"reference", "expression", "indexed"}:
                    edge(target, (kind, ""), target)
        current = target
    return edges, current


def _compatible(a, b):
    if {a[0],b[0]}=={'indexed','name'}: return False
    if a[0] == b[0] == "literal":
        return a[1] == b[1]
    if a[0] == "literal" or b[0] == "literal":
        literal, other = (a, b) if a[0] == "literal" else (b, a)
        if other[0]=='indexed':return '[' in literal[1]
        if other[0] == "number":
            return bool(NUMBER.fullmatch(literal[1]))
        if other[0] == "integer":
            return bool(INTEGER.fullmatch(literal[1]))
    return True


def _overlap(a, b):
    ea, end_a = a
    eb, end_b = b
    todo = deque([(0, 0)])
    seen = set()
    while todo:
        sa, sb = todo.popleft()
        if (sa, sb) in seen:
            continue
        seen.add((sa, sb))
        if sa == end_a and sb == end_b:
            return True
        for ma, da in ea.get(sa, []):
            for mb, db in eb.get(sb, []):
                if _compatible(ma, mb):
                    todo.append((da, db))
    return False


def _answer_specialization(a, b):
    """One explicit precedence: a complete capture extends a statement call.

    Only the identical call template plus a literal suffix and one answer name
    qualifies. Other intersecting rules remain pack errors.
    """
    if {a.op,b.op}!={'function_call','function_answer'}:return False
    call,answer=(a,b) if a.op=='function_call' else (b,a)
    suffix=answer.tokens[len(call.tokens):]
    return (answer.tokens[:len(call.tokens)]==call.tokens and len(suffix)>=4 and
            suffix[-1]=='{answer}' and all(not SLOT.fullmatch(t) for t in suffix[:-1]))


def from_dict(data) -> LanguagePack:
    keys = {"schema_version", "id", "name", "rules", "vocabulary", "references", "aliases", "render", "diagnostics"}
    require(isinstance(data, dict) and keys<=set(data)<=keys|{'logic','intelligence'}, "Pack has missing or unknown fields.")
    require(type(data["schema_version"]) is int and data["schema_version"] == 1, "Unsupported pack schema version.")
    require(isinstance(data["id"], str) and re.fullmatch(r"[a-z][a-z0-9-]{0,31}", data["id"]), "Invalid language ID.")
    require(isinstance(data["name"], str) and 0 < len(data["name"]) <= 80, "Invalid language name.")
    vocabulary = data["vocabulary"]
    require(isinstance(vocabulary, dict) and {"colors", "containers"} <= set(vocabulary) <= {"colors", "containers", "properties", "materials", "classes", "types"}, "Vocabulary needs colors and containers; properties/materials are optional.")
    for kind, entries in vocabulary.items():
        require(isinstance(entries, dict) and 0 < len(entries) <= 100, f"Invalid {kind} vocabulary.")
        normalized = set()
        for word, value in entries.items():
            require(isinstance(word, str) and word == " ".join(word.split()) and 0 < len(word) <= 80 and not any(c in word for c in '{}"#'), "Invalid vocabulary word.")
            key = normalize(word)
            require(key not in normalized, f"Conflicting vocabulary: {word}")
            normalized.add(key)
            if kind == "colors":
                require(isinstance(value, list) and len(value) == 3 and all(type(n) is int and 0 <= n <= 255 for n in value), "Colors need three integer RGB channels, 0 to 255.")
            elif kind == "containers":
                require(value == "workspace", "Only workspace is a supported container in v0.1.")
            elif kind == "types":
                require(value in {"number","string","boolean","list","dictionary","value","nil","color","vector","material"}, "Unsupported value type.")
            elif kind == "classes":
                from .instances import CLASSES
                require(value in CLASSES, "Unsupported Instance class.")
            elif kind == "properties":
                from .instances import CLASSES
                require(value in {p for props in CLASSES.values() for p in props}, "Unsupported property vocabulary value.")
            else:
                require(value in {"Plastic","SmoothPlastic","Neon","Wood","Metal","Glass","Concrete","Brick","Grass","Ice","Slate","Sand"}, "Unsupported material vocabulary value.")
    references = data["references"]
    require(isinstance(references, dict) and set(references) == {"all", "single", "ordinal"}, "Invalid reference forms.")
    seen_refs = set()
    reference_machines = []
    for kind, forms in references.items():
        require(isinstance(forms, list) and 0 < len(forms) <= 20, "Reference forms must be nonempty lists.")
        for form in forms:
            template_fields(form, {"index"} if kind == "ordinal" else set())
            require(form == " ".join(form.split()), "Reference forms need single spaces.")
            require(not any(c in form for c in '"#') and (kind == "ordinal" or not any(c in form for c in '{}')), "Invalid reference literal.")
            require(normalize(form) not in seen_refs, "Conflicting reference forms.")
            seen_refs.add(normalize(form))
            if kind == "ordinal":
                require("{index}" in form.split(), "Ordinal index must be a separate word.")
            machine = _automaton(Rule("create", form, tuple(form.split()), {}), {}, {"index":"integer"})
            require(not any(_overlap(machine, previous) for previous in reference_machines), "Conflicting reference forms.")
            reference_machines.append(machine)
    aliases = data["aliases"]
    require(isinstance(aliases, list) and len(aliases) <= 20, "Invalid alias list.")
    for alias in aliases:
        require(isinstance(alias, dict) and set(alias) == {"suffix", "replacement"}, "Aliases need suffix and replacement.")
        require(all(isinstance(v, str) and len(v) <= 12 for v in alias.values()) and bool(alias["suffix"]), "Invalid suffix alias.")
    require(isinstance(data["render"], dict) and set(data["render"]) == set(RENDERS), "Missing or unknown rendering templates.")
    logic = data.get("logic")
    if "logic" in data:
        require(isinstance(logic, dict), "Logic must be an object.")
    messages = {**MESSAGES, **M2_MESSAGES} if logic is not None else MESSAGES
    schemas = ALL_SCHEMAS if logic is not None else SCHEMAS
    if logic is not None:
        require(isinstance(logic, dict) and {"comparisons", "operators"} <= set(logic) <= {"comparisons", "operators", "booleans", "arithmetic", "syntax"}, "Logic needs comparisons and operators; booleans/arithmetic are optional.")
        if 'syntax' in logic:
            require(isinstance(logic['syntax'],dict) and set(logic['syntax']) <= {'length','list','nil','none','of'} and all(isinstance(v,str) and 0<len(v)<=80 and v==' '.join(v.split()) for v in logic['syntax'].values()), 'Invalid expression syntax vocabulary.')
        if 'arithmetic' in logic:
            require(isinstance(logic['arithmetic'],dict) and len(logic['arithmetic'])<=24 and all(isinstance(k,str) and 0<len(k)<=80 and k==' '.join(k.split()) and v in {'+','-','*','/','//','%','^','..'} for k,v in logic['arithmetic'].items()),"Invalid arithmetic vocabulary.")
        if "booleans" in logic:
            require(isinstance(logic["booleans"], dict) and len(logic["booleans"]) == 2 and all(isinstance(k,str) and k.isidentifier() and type(v) is bool for k,v in logic["booleans"].items()) and set(logic["booleans"].values()) == {True,False}, "Boolean vocabulary needs true and false meanings.")
            boolean_words=set(map(normalize,logic['booleans']))
            require(len(boolean_words)==2, "Conflicting boolean words.")
        for kind, allowed in (("comparisons", {"eq", "ne", "gt", "lt", "ge", "le"}), ("operators", {"and", "or", "not"})):
            entries = logic[kind]
            require(isinstance(entries, dict) and 0 < len(entries) <= 24 and all(isinstance(v, str) and v in allowed for v in entries.values()), "Invalid logic vocabulary.")
            require(set(entries.values()) == allowed, "Missing logic meanings.")
            seen = set()
            for phrase, meaning in entries.items():
                require(isinstance(phrase, str) and 0 < len(phrase) <= 80 and phrase == " ".join(phrase.split()) and not any(c in phrase for c in '{}"#'), "Invalid logic phrase.")
                require(normalize(phrase) not in seen, "Conflicting logic phrases.")
                seen.add(normalize(phrase))
        require(not set(map(normalize, logic["comparisons"])) & set(map(normalize, logic["operators"])), "Conflicting logic vocabulary.")
        if "booleans" in logic:
            keywords={normalize(word) for phrase in [*logic['comparisons'],*logic['operators']] for word in phrase.split()}
            require(not boolean_words & keywords, "Boolean words conflict with logical keywords.")
    messages = {k:v for k,v in messages.items() if not k.startswith('action_') or k[7:] not in M3_SCHEMAS}
    optional = {**OPTIONAL_MESSAGES, **{'action_'+op:set() for op in M3_SCHEMAS}}
    require(isinstance(data["diagnostics"], dict) and set(messages) <= set(data["diagnostics"])
            and set(data["diagnostics"]) <= set(messages) | set(optional), "Missing or unknown diagnostics.")
    for key, fields in RENDERS.items():
        template_fields(data["render"][key], fields)
    require(normalize(data["render"]["reference"]) in map(normalize, references["ordinal"]), "Rendered numbered references must match an ordinal reference form.")
    for key, fields in {**messages, **{k: v for k, v in optional.items() if k in data["diagnostics"]}}.items():
        template_fields(data["diagnostics"][key], fields)
    require(isinstance(data["rules"], list) and 0 < len(data["rules"]) <= 100, "Pack needs 1 to 100 rules.")
    rules = []
    automata = []
    for item in data["rules"]:
        require(isinstance(item, dict) and set(item) == {"op", "pattern", "defaults"}, "Invalid rule fields.")
        op = item["op"]
        require(isinstance(op, str) and op in schemas, "Unknown operation.")
        required, fields = schemas[op]
        defaults = item["defaults"]
        require(isinstance(defaults, dict) and set(defaults) <= set(fields), "Invalid rule defaults.")
        for field, value in defaults.items():
            kind = fields[field]
            repeat_default = op == "repeat" and field == "count" and type(value) is int
            require((kind == "integer" and type(value) is int) or (kind == "boolean" and type(value) is bool) or repeat_default, "Only integer and boolean defaults are supported.")
            if kind == "integer" or repeat_default:
                lower, upper = (0, 1000) if op == "repeat" else (1, MAX_PARTS)
                require(lower <= value <= upper, f"Default quantities must be between {lower} and {upper}.")
        pattern = item["pattern"]
        require(isinstance(pattern, str) and 0 < len(pattern) <= 200 and pattern == " ".join(pattern.split()), "Invalid grammar pattern.")
        slots = []
        for token in pattern.split():
            match = SLOT.fullmatch(token)
            if match:
                require(match[1] in fields and fields[match[1]] != "boolean", "Unknown or non-text grammar slot.")
                slots.append(match[1])
            else:
                require(not any(c in token for c in '{}"#'), "Placeholders must be whole words.")
        require(len(slots) == len(set(slots)) and not set(slots) & set(defaults), "Duplicate grammar field.")
        require(required <= set(slots) | set(defaults), f"Missing fields for {op}.")
        if op=='function':
            from .definitions import validate_function_form
            validate_function_form(slots,defaults,require)
            require(not defaults.get('natural') or 'function_syntax' in data.get('intelligence',{}), 'Natural functions require function syntax vocabulary.')
        if op=='function_answer':
            require({'name','answer'}<=set(slots) and pattern.split()[-1]=='{answer}' and not defaults,
                    'Answer-saving forms need explicit function and final variable names, without defaults.')
        rule = Rule(op, pattern, tuple(pattern.split()), defaults)
        machine = _automaton(rule, vocabulary)
        for previous, other in zip(rules, automata):
            require(_answer_specialization(previous,rule) or not _overlap(machine, other), f"Conflicting rules: {previous.pattern!r} and {pattern!r}")
        rules.append(rule)
        automata.append(machine)
    operations = {rule.op for rule in rules}
    if operations & set(M3_SCHEMAS):
        from .expansion_pack import MESSAGES as EXPANSION_MESSAGES, SCHEMAS as EXPANSION_SCHEMAS
        required_messages=set(M3_MESSAGES)-set(EXPANSION_MESSAGES)
        if operations & set(EXPANSION_SCHEMAS): required_messages.update(EXPANSION_MESSAGES)
        require(required_messages <= set(data['diagnostics']), 'Enabled commands require feature diagnostics.')
        require({'action_'+op for op in operations & set(M3_SCHEMAS)} <= set(data['diagnostics']), 'M3 commands require action descriptions.')
    require(not operations & OPENERS or "end" in operations, "Block rules require an end rule.")
    require("otherwise" not in operations or "if" in operations, "Otherwise requires an if rule.")
    intelligence=data.get('intelligence',{})
    require(isinstance(intelligence,dict) and set(intelligence)<={'commands','messages','accent_insensitive','terms','articles','function_syntax'},"Invalid language intelligence metadata.")
    if 'function_syntax' in intelligence:
        syntax=intelligence['function_syntax']
        require(isinstance(syntax,dict) and set(syntax)=={'articles','called','and'}, 'Invalid function syntax vocabulary.')
        for field in ('articles','called'):
            require(isinstance(syntax[field],list) and 1<=len(syntax[field])<=4 and all(isinstance(s,str) and s.isalpha() and len(s)<=32 for s in syntax[field]), 'Invalid function syntax words.')
        require(isinstance(syntax['and'],str) and syntax['and'].isalpha() and len(syntax['and'])<=32, 'Invalid function parameter connector.')
    require(isinstance(intelligence.get('articles',[]),list) and len(intelligence.get('articles',[]))<=4 and all(isinstance(a,str) and a.isalpha() and len(a)<=32 for a in intelligence.get('articles',[])), 'Invalid optional articles.')
    require(type(intelligence.get('accent_insensitive',False)) is bool,"Invalid accent option.")
    require(isinstance(intelligence.get('messages',{}),dict) and all(isinstance(k,str) and isinstance(v,str) and len(v)<=500 for k,v in intelligence.get('messages',{}).items()),"Invalid guidance messages.")
    metadata=intelligence.get('commands',{})
    require(isinstance(metadata,dict) and set(metadata)<=set(ALL_SCHEMAS),"Unknown command metadata operation.")
    pack = LanguagePack(data["id"], data["name"], tuple(rules), vocabulary, references, tuple(aliases), data["render"], data["diagnostics"], logic,intelligence)
    for entries in vocabulary.values():
        normalized={}
        for word,value in entries.items():
            key=pack.key(word)
            require(key not in normalized or normalized[key]==value,"Conflicting vocabulary after accent normalization.")
            normalized[key]=value
    from .guide import terms, ALL_MEANINGS
    term_data=intelligence.get('terms',{})
    require(isinstance(term_data,dict) and set(term_data)<=(set(terms(pack).values()) if logic is not None else ALL_MEANINGS),"Unknown expression guide meaning.")
    for entry in term_data.values():
        require(isinstance(entry,dict) and set(entry)=={'description','category','example'} and all(isinstance(s,str) and 0<len(s)<=300 for s in entry.values()),"Invalid expression guide entry.")
    message_fields={'duplicate_meaning':{'first','second'},'partial_expected':{'prefix','expected'},'unknown_word':{'prefix','word','expected'},'equivalent':set(),'position':set(),'anchor':set(),'touch_size':set(),'unknown_command':{'word'},'misspelled_command':{'word','expected'}}
    if metadata:
        require(set(message_fields)<=set(intelligence.get('messages',{})),"Missing language guidance messages.")
        for message,fields in message_fields.items(): template_fields(intelligence['messages'][message],fields)
    # Accent folding must not introduce conflicting expression meanings.
    expression_words={}
    for phrase,meaning in terms(pack).items():
        key=pack.key(phrase)
        require(key not in expression_words or expression_words[key]==meaning,"Conflicting expression vocabulary after normalization.")
        expression_words[key]=meaning
    # Rendering templates must also be valid grammar, so reverse output is compilable.
    from .parser import match_rule, words
    samples = dict(name='"Sample name"', reference=references["single"][0], color=next(iter(vocabulary["colors"])), container=next(iter(vocabulary["containers"])), x="4", y="5", z="6", r="12", g="34", b="56")
    for key, template in pack.render.items():
        if key == "reference":
            continue
        expected = "create" if key.startswith("create") else "anchor" if key == "unanchor" else key
        try:
            tokens = words(template.format(**samples))
            matched = [(rule.op, fields) for rule in rules for fields in match_rule(rule, tokens, pack)]
        except ValueError as exc:
            raise PackError(f"Invalid rendering template: {key}") from exc
        require(len(matched) == 1 and matched[0][0] == expected, f"Rendering template does not match the {expected} grammar: {key}")
        fields = matched[0][1]
        expected_values = dict(reference=tuple(words(samples["reference"])), name="Sample name",
                               color=tuple(next(iter(vocabulary["colors"].values()))),
                               container=next(iter(vocabulary["containers"].values())),
                               x=4.0, y=5.0, z=6.0, r=12.0, g=34.0, b=56.0)
        for field in sorted(RENDERS[key]):
            require(fields.get(field) == expected_values[field], f"Rendering template changes the {field} value: {key}")
        if expected == "create":
            require(fields["count"] == 1 and fields.get("unparented", False) == key.endswith("unparented") and ("name" in fields) == ("named" in key), f"Rendering template changes creation semantics: {key}")
        if expected == "anchor":
            require(fields["value"] == (key == "anchor"), f"Rendering template changes anchoring semantics: {key}")
    from .definitions import build_definitions
    definitions,recognition=build_definitions(rules,{op:d for op,d in metadata.items() if op in schemas},schemas,Rule,pack.key,require)
    require(len(recognition)<=4096,"Language has too many expanded forms.")
    return replace(pack,commands=definitions,recognition_rules=recognition)


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_pack(language: str = "en", path: str | Path | None = None) -> LanguagePack:
    if path is None:
        require(bool(re.fullmatch(r"[a-z][a-z0-9-]{0,31}", language)), "Invalid language ID.")
        path = Path(__file__).parent / "packs" / f"{language}.json"
    path = Path(path)
    require(path.stat().st_size <= 131072, "Language packs must be at most 128 KiB.")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError) as exc:
        raise PackError(f"Invalid language pack JSON: {exc}") from exc
    return from_dict(data)
