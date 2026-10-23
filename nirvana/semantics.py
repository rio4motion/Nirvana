"""Resolve references in source order and validate supported Roblox values."""
import math
import unicodedata
from .diagnostics import Diagnostic, NirvanaError
from .ir import Create, Program, SetProperty
from .language_pack import normalize
from .limits import MAX_PARTS
from .references import resolve as resolve_reference
from .parser import Block
from .m2_pack import SCHEMAS as M2_SCHEMAS


def valid_name(value):
    return isinstance(value, str) and 1 <= len(value) <= 128 and not any(unicodedata.category(c).startswith("C") for c in value)


def property_problem(prop, value):
    if prop == "Name":
        return None if valid_name(value) else "name"
    if prop == "Anchored":
        return None if type(value) is bool else "number"
    if prop == "Parent":
        return None if value == "workspace" else "unknown_reference"
    if not isinstance(value, tuple) or len(value) != 3 or not all(type(v) in {int, float} and math.isfinite(v) and abs(v) <= 1_000_000 for v in value):
        return "number"
    if prop == "Size" and not all(0.001 <= v <= 2048 for v in value):
        return "size"
    if prop == "Color" and not all(0 <= v <= 255 and v == int(v) for v in value):
        return "rgb"
    return None


def validate(instructions, pack, limits=None):
    if limits is not None or any(isinstance(item, Block) or item.op in M2_SCHEMAS or any(isinstance(item.values.get(k), tuple) for k in "xyzrgb") for item in instructions):
        from .m2_semantics import Validator
        return Validator(pack,limits).validate(instructions)
    operations = []
    ids = []
    names = {}
    no_default_parent = set()
    explicitly_placed = set()

    def fail(key, instruction, **values):
        message = pack.message(key, **values)
        understood = pack.message("understood", text=pack.message("action_" + instruction.op))
        hint = ""
        if key in {"unknown_reference", "ambiguous_reference"}:
            hint = pack.message("reference_help", examples=pack.render["reference"].format(index=1))
        raise NirvanaError(Diagnostic(key, instruction.line, instruction.source, message, understood, hint))

    def resolve(reference, instruction):
        return resolve_reference(reference, ids, names, pack, instruction, fail)

    for instruction in instructions:
        values = instruction.values
        if instruction.op == "create":
            count = values["count"]
            if not 1 <= count <= MAX_PARTS or len(ids) + count > MAX_PARTS:
                fail("quantity", instruction)
            if "name" in values and not valid_name(values["name"]):
                fail("name", instruction)
            for _ in range(count):
                id_ = f"obj{len(ids) + 1}"
                ids.append(id_)
                operations.append(Create(id_, line=instruction.line))
                if values.get("unparented", False):
                    no_default_parent.add(id_)
                if "name" in values:
                    names[id_] = values["name"]
                    operations.append(SetProperty((id_,), "Name", values["name"], instruction.line))
            continue
        targets = resolve(values["reference"], instruction)
        op = instruction.op
        if op in {"size", "position"}:
            prop, value = ("Size" if op == "size" else "Position"), tuple(values[c] for c in "xyz")
        elif op in {"color", "rgb"}:
            prop, value = "Color", values["color"] if op == "color" else tuple(values[c] for c in "rgb")
        elif op == "parent":
            prop, value = "Parent", values["container"]
            explicitly_placed.update(targets)
        elif op == "name":
            prop, value = "Name", values["name"]
        else:
            prop, value = "Anchored", values["value"]
        problem = property_problem(prop, value)
        if problem:
            fail(problem, instruction)
        operations.append(SetProperty(targets, prop, value, instruction.line))
        if prop == "Name":
            for id_ in targets:
                names[id_] = value
    # Implicit placement is a defined finalization step; explicit writes stay ordered.
    for id_ in ids:
        if id_ not in no_default_parent and id_ not in explicitly_placed:
            operations.append(SetProperty((id_,), "Parent", "workspace"))
    return Program(tuple(operations))
