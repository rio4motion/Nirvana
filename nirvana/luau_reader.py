"""Structural reader for a deliberately small Luau grammar; never executes code."""
import re
from dataclasses import dataclass
from .backends.luau import RESERVED
from .diagnostics import Diagnostic, NirvanaError
from .ir import Create, Program, SetProperty
from .semantics import property_problem
from .limits import MAX_PARTS

LEX_NUMBER = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)
LEX_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*", re.ASCII)
LONG_COMMENT = re.compile(r"--\[(=*)\[")


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int


def read_luau(source: str) -> Program:
    lines = source.splitlines()

    def fail(line, reason, understood=""):
        text = lines[line - 1] if 1 <= line <= len(lines) else ""
        raise NirvanaError(Diagnostic("unsupported_luau", line, text, reason, understood,
                                      "Only Part creation and Name, Color, Parent, Size, Position and Anchored assignments are supported. No code was discarded."))

    tokens = []
    i = 0
    line = 1
    while i < len(source):
        char = source[i]
        if char.isspace():
            line += char == "\n"
            i += 1
            continue
        if source.startswith("--", i):
            block = LONG_COMMENT.match(source, i)
            if block:
                close = "]" + block[1] + "]"
                end = source.find(close, block.end())
                if end < 0:
                    fail(line, "This block comment is not closed.")
                end += len(close)
                line += source[i:end].count("\n")
                i = end
            else:
                end = source.find("\n", i)
                i = end if end >= 0 else len(source)
            continue
        start_line = line
        if char in "\"'":
            quote = char
            i += 1
            value = []
            while i < len(source) and source[i] != quote:
                char = source[i]
                if char in "\r\n":
                    fail(line, "A quoted string cannot contain a literal line break here.")
                if char == "\\":
                    i += 1
                    if i >= len(source):
                        fail(line, "This string is not closed.")
                    escaped = source[i]
                    simple = {"n":"\n", "r":"\r", "t":"\t", "a":"\a", "b":"\b", "f":"\f", "v":"\v", "\\":"\\", '"':'"', "'":"'"}
                    if escaped in simple:
                        char = simple[escaped]
                    elif escaped == "u":
                        match = re.match(r"u\{([0-9a-fA-F]{1,6})\}", source[i:])
                        if not match or int(match[1], 16) > 0x10FFFF or 0xD800 <= int(match[1], 16) <= 0xDFFF:
                            fail(line, "This Unicode string escape is unsupported or invalid.")
                        char = chr(int(match[1], 16))
                        i += len(match[0]) - 1
                    else:
                        fail(line, f"The string escape '\\{escaped}' is outside the supported subset.")
                value.append(char)
                i += 1
            if i >= len(source):
                fail(start_line, "This string is not closed.")
            tokens.append(Token("string", "".join(value), start_line))
            i += 1
            continue
        match = LEX_NUMBER.match(source, i) or LEX_ID.match(source, i)
        if match:
            kind = "number" if LEX_NUMBER.fullmatch(match[0]) else "id"
            tokens.append(Token(kind, match[0], line))
            i = match.end()
        elif char in "().,=;-":
            tokens.append(Token(char, char, line))
            i += 1
        else:
            fail(line, f"I can't translate the Luau character '{char}' in this subset.")
    tokens.append(Token("eof", "", line))
    cursor = 0
    identities = {}
    operations = []

    def peek(value):
        token = tokens[cursor]
        return token.kind != "string" and token.value == value

    def take(value=None, kind=None):
        nonlocal cursor
        token = tokens[cursor]
        if (value is not None and (token.value != value or token.kind == "string")) or (kind is not None and token.kind != kind):
            fail(token.line, f"I expected {value or kind}, but found {token.value or 'the end of the file'!r}.")
        cursor += 1
        return token

    def numeric():
        negative = False
        if peek("-"):
            take("-")
            negative = True
        token = take(kind="number")
        value = float(token.value)
        return -value if negative else value

    def vector(api, method):
        take(api)
        take(".")
        take(method)
        take("(")
        values = [numeric()]
        for _ in range(2):
            take(",")
            values.append(numeric())
        take(")")
        return tuple(values)

    def container():
        if peek("workspace"):
            take("workspace")
        elif peek("game"):
            take("game")
            take(".")
            take("Workspace")
        else:
            fail(tokens[cursor].line, "Only workspace parenting is supported.")
        return "workspace"

    while tokens[cursor].kind != "eof":
        if peek(";"):
            take(";")
            continue
        current_line = tokens[cursor].line
        if peek("local"):
            take("local")
            variable = take(kind="id").value
            if variable in identities or variable in RESERVED:
                fail(current_line, f"The local name '{variable}' is repeated, reserved, or shadows a supported Roblox API.")
            take("=")
            take("Instance")
            take(".")
            take("new")
            take("(")
            kind = take(kind="string").value
            if kind != "Part":
                fail(current_line, f"Creating '{kind}' is not supported yet. Use Part.")
            parent = None
            if peek(","):
                take(",")
                parent = container()
            take(")")
            if len(identities) >= MAX_PARTS:
                fail(current_line, f"This program exceeds the {MAX_PARTS}-part limit.")
            id_ = f"obj{len(identities) + 1}"
            identities[variable] = id_
            operations.append(Create(id_, line=current_line))
            if parent:
                operations.append(SetProperty((id_,), "Parent", parent, current_line))
            continue
        variable = take(kind="id").value
        if variable not in identities:
            fail(current_line, f"'{variable}' is not a previously created local Part. This statement is unsupported.")
        take(".")
        prop = take(kind="id").value
        take("=")
        if prop == "Name":
            value = take(kind="string").value
        elif prop == "Color":
            value = vector("Color3", "fromRGB")
        elif prop in {"Size", "Position"}:
            value = vector("Vector3", "new")
        elif prop == "Anchored":
            if not (peek("true") or peek("false")):
                fail(current_line, "Anchored must be true or false.")
            value = take().value == "true"
        elif prop == "Parent":
            value = container()
        else:
            fail(current_line, f"The property '{prop}' is not supported yet.")
        problem = property_problem(prop, value)
        if problem:
            fail(current_line, f"The {prop} value is outside Nirvana's supported range ({problem}).")
        operations.append(SetProperty((identities[variable],), prop, value, current_line))
    return Program(tuple(operations))
