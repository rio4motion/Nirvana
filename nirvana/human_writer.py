"""Render IR through a language pack without losing unnamed object identity."""
from .ir import Create, format_number as number
import json


def write_nirvana(program, pack):
    creations = [op for op in program.operations if isinstance(op, Create)]
    ordinals = {op.id: i for i, op in enumerate(creations, 1)}
    placed = {id_ for op in program.operations if not isinstance(op, Create) and op.property == "Parent" for id_ in op.ids}
    lines = []
    skip = set()

    def reference(id_):
        return pack.references["single"][0] if len(creations) == 1 else pack.render["reference"].format(index=ordinals[id_])

    def render(key, **values):
        return pack.render[key].format(**values)

    for i, op in enumerate(program.operations):
        if i in skip:
            continue
        if isinstance(op, Create):
            name = None
            if i + 1 < len(program.operations):
                next_op = program.operations[i + 1]
                if not isinstance(next_op, Create) and next_op.property == "Name" and next_op.ids == (op.id,):
                    name = next_op.value
                    skip.add(i + 1)
            key = "create" + ("_named" if name is not None else "") + ("_unparented" if op.id not in placed else "")
            lines.append(render(key, **({"name": json.dumps(name, ensure_ascii=False)} if name is not None else {})))
            continue
        for id_ in op.ids:
            ref = reference(id_)
            if op.property == "Name":
                text = render("name", reference=ref, name=json.dumps(op.value, ensure_ascii=False))
            elif op.property == "Color":
                color = next((word for word, rgb in pack.vocabulary["colors"].items() if tuple(rgb) == op.value), None)
                text = render("color", reference=ref, color=color) if color else render("rgb", reference=ref, **dict(zip("rgb", map(number, op.value))))
            elif op.property in {"Size", "Position"}:
                text = render(op.property.lower(), reference=ref, **dict(zip("xyz", map(number, op.value))))
            elif op.property == "Parent":
                word = next(word for word, value in pack.vocabulary["containers"].items() if value == op.value)
                text = render("parent", reference=ref, container=word)
            else:
                text = render("anchor" if op.value else "unanchor", reference=ref)
            lines.append(text)
    return "\n".join(lines) + ("\n" if lines else "")
