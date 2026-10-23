"""Shared M1/M2 object identity resolution, independent of target APIs."""
from .language_pack import normalize


def is_part_form(reference, pack):
    text=' '.join(w.text for w in reference)
    return not any(w.quoted for w in reference) and (
        pack.key(text) in map(pack.key,pack.references['all']+pack.references['single']) or
        any(len(pattern.split())==len(text.split()) and all(a==b or a=='{index}' for a,b in zip(pack.key(pattern).split(),pack.key(text).split())) for pattern in pack.references['ordinal']))


def resolve(reference, ids, names, pack, instruction, fail, retired=frozenset()):
    if any(w.original for w in reference):
        from .parser import Word
        class UnknownOriginal(Exception): pass
        def original_fail(key,instruction,**values):
            if key=='unknown_reference': raise UnknownOriginal
            fail(key,instruction,**values)
        original=tuple(Word(w.original or w.text,w.quoted,w.start,w.end) for w in reference)
        try: return _resolve(original,ids,names,pack,instruction,original_fail,retired)
        except UnknownOriginal: pass
    return _resolve(reference,ids,names,pack,instruction,fail,retired)


def _resolve(reference, ids, names, pack, instruction, fail, retired):
    text = " ".join(w.text for w in reference)
    key = normalize(text)
    quoted = len(reference) == 1 and reference[0].quoted
    if not quoted:
        if pack.key(text) in map(pack.key, pack.references["all"]):
            if not ids:
                fail("empty_selection", instruction)
            return tuple(ids)
        if pack.key(text) in map(pack.key, pack.references["single"]):
            candidates = ids
        else:
            candidates = None
            for pattern in pack.references["ordinal"]:
                parts = pack.key(pattern).split()
                actual = pack.key(text).split()
                i = parts.index("{index}")
                if len(parts) == len(actual) and all(p == a for j, (p, a) in enumerate(zip(parts, actual)) if j != i):
                    if actual[i].isascii() and actual[i].isdigit():
                        number = int(actual[i])
                        candidates = [ids[number - 1]] if 1 <= number <= len(ids) else []
                    else:
                        candidates = []
                    break
    else:
        candidates = None
    if candidates is None:
        candidates = []
        for id_, name in names.items():
            aliases = {normalize(name)}
            if not quoted:
                for alias in pack.aliases:
                    suffix = normalize(alias["suffix"])
                    if normalize(name).endswith(suffix):
                        aliases.add(normalize(name)[:-len(suffix)] + normalize(alias["replacement"]))
            if key in aliases:
                candidates.append(id_)
        active = [id_ for id_ in candidates if id_ not in retired]
        if active:
            candidates = active
    if not candidates:
        articles=pack.intelligence.get('articles',[])
        if not quoted and len(reference)>1 and pack.key(reference[0].text) in map(pack.key,articles):
            return _resolve(reference[1:],ids,names,pack,instruction,fail,retired)
        fail("unknown_reference", instruction, reference=text)
    if len(candidates) > 1:
        fail("ambiguous_reference", instruction, reference=text)
    return tuple(candidates)
