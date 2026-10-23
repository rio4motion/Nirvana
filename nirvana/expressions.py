"""Pack-driven numeric comparisons. Precedence: comparison, not, and, or."""
from .ir import Compare, Logic
from .language_pack import normalize


def condition(tokens, pack, operand, invalid):
    cursor = 0

    def consume(entries, meaning=None):
        nonlocal cursor
        for phrase, value in sorted(entries.items(), key=lambda item: -len(item[0].split())):
            if meaning is not None and value != meaning:
                continue
            parts = phrase.split()
            group = tokens[cursor:cursor + len(parts)]
            if len(group) == len(parts) and all(not w.quoted and normalize(w.text) == normalize(p) for w, p in zip(group, parts)):
                cursor += len(parts)
                return value
        return None

    def atom():
        nonlocal cursor
        if consume(pack.logic["operators"], "not"):
            return Logic("not", atom())
        if cursor >= len(tokens):
            invalid()
        left = operand((tokens[cursor],))
        cursor += 1
        comparison = consume(pack.logic["comparisons"])
        if comparison is None or cursor >= len(tokens):
            invalid()
        right = operand((tokens[cursor],))
        cursor += 1
        return Compare(comparison, left, right)

    def conjunction():
        result = atom()
        while consume(pack.logic["operators"], "and"):
            result = Logic("and", result, atom())
        return result

    def disjunction():
        result = conjunction()
        while consume(pack.logic["operators"], "or"):
            result = Logic("or", result, conjunction())
        return result

    result = disjunction()
    if cursor != len(tokens):
        invalid()
    return result
