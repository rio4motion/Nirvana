"""Language-independent, ordered operations. IDs never imply displayed names."""
from dataclasses import dataclass, fields, is_dataclass
from typing import Literal

Property = Literal["Name", "Color", "Parent", "Size", "Position", "Anchored"]
Value = str | bool | tuple[float, float, float]


def format_number(value):
    return str(int(value)) if value == int(value) else repr(value)


@dataclass(frozen=True)
class Create:
    id: str
    kind: str = "Part"
    line: int = 0


@dataclass(frozen=True)
class Find:
    id: str
    kind: str
    name: str
    container: str
    line: int = 0


@dataclass(frozen=True)
class StatDefinition:
    name: str
    initial: float
    integer: bool
    line: int = 0


@dataclass(frozen=True)
class StatRead:
    name: str
    kind: str = 'number'


@dataclass(frozen=True)
class StatWrite:
    name: str
    operation: str
    value: object = None
    line: int = 0


@dataclass(frozen=True)
class SetProperty:
    ids: tuple[str, ...]
    property: Property
    value: Value
    line: int = 0
    implicit: bool = False


@dataclass(frozen=True)
class Program:
    operations: tuple
    language: str = "en"
    limits: object = None


@dataclass(frozen=True)
class Number:
    value: float


@dataclass(frozen=True)
class Variable:
    id: str
    name: str
    kind: str = "number"


@dataclass(frozen=True)
class Compare:
    op: str
    left: Number | Variable
    right: Number | Variable


@dataclass(frozen=True)
class Logic:
    op: str
    left: object
    right: object | None = None


@dataclass(frozen=True)
class Remember:
    variable: Variable
    value: Number | Variable
    line: int = 0


@dataclass(frozen=True)
class Change:
    variable: Variable
    amount: Number | Variable
    sign: int = 1
    line: int = 0


@dataclass(frozen=True)
class If:
    condition: Compare | Logic
    body: tuple
    alternative: tuple = ()
    line: int = 0


@dataclass(frozen=True)
class Repeat:
    count: int
    body: tuple
    line: int = 0


@dataclass(frozen=True)
class Literal:
    value: str | bool
    kind: str


@dataclass(frozen=True)
class Binary:
    op: str
    left: object
    right: object
    kind: str


@dataclass(frozen=True)
class Unary:
    op: str
    value: object
    kind: str


@dataclass(frozen=True)
class Assign:
    variable: Variable
    value: object
    line: int = 0


@dataclass(frozen=True)
class Show:
    value: object
    line: int = 0


@dataclass(frozen=True)
class While:
    condition: object
    body: tuple
    line: int = 0


@dataclass(frozen=True)
class Count:
    variable: Variable
    start: object
    stop: object
    body: tuple
    line: int = 0


@dataclass(frozen=True)
class LoopControl:
    kind: str
    line: int = 0


@dataclass(frozen=True)
class DynamicProperty:
    ids: tuple[str, ...]
    property: str
    value: object
    line: int = 0


@dataclass(frozen=True)
class Wait:
    seconds: Number | Variable
    line: int = 0


@dataclass(frozen=True)
class Event:
    kind: str
    ids: tuple[str, ...]
    body: tuple
    line: int = 0


@dataclass(frozen=True)
class PlayerAction:
    kind: str
    amount: Number | Variable
    line: int = 0


@dataclass(frozen=True)
class Destroy:
    ids: tuple[str, ...]
    line: int = 0


@dataclass(frozen=True)
class Action:
    id: str
    name: str
    parameter: Variable | None
    body: tuple
    requires_player: bool
    line: int = 0


@dataclass(frozen=True)
class Call:
    id: str
    amount: Number | Variable | None
    requires_player: bool
    line: int = 0


def trace(program: Program) -> tuple:
    """Canonical operation trace for round-trip verification, ignoring source lines."""
    result = []
    for op in program.operations:
        if isinstance(op, Create):
            result.append(("create", op.id, op.kind))
        elif isinstance(op, SetProperty):
            result.extend(("set", id_, op.property, op.value) for id_ in op.ids)
        else:
            result.append(canonical(op))
    return tuple(result)


def canonical(value):
    if is_dataclass(value):
        return (type(value).__name__, tuple((f.name, canonical(getattr(value, f.name))) for f in fields(value) if f.name != "line"))
    if isinstance(value, tuple):
        return tuple(canonical(v) for v in value)
    return value


@dataclass(frozen=True)
class Collection:
    kind: str
    entries: tuple = ()


@dataclass(frozen=True)
class Index:
    collection: object
    index: object
    kind: str = 'value'


@dataclass(frozen=True)
class Length:
    collection: object
    kind: str = 'number'


@dataclass(frozen=True)
class Checked:
    value: object
    kind: str


@dataclass(frozen=True)
class CollectionEdit:
    operation: str
    collection: object
    index: object = None
    value: object = None
    line: int = 0


@dataclass(frozen=True)
class Each:
    variable: Variable
    collection: object
    body: tuple
    key: Variable | None = None
    line: int = 0


@dataclass(frozen=True)
class Function:
    id: str
    name: str
    parameters: tuple
    kind: str
    body: tuple = ()
    line: int = 0


@dataclass(frozen=True)
class Invoke:
    id: str
    arguments: tuple
    kind: str


@dataclass(frozen=True)
class Return:
    value: object
    line: int = 0


@dataclass(frozen=True)
class Delay:
    seconds: object
    body: tuple
    line: int = 0


@dataclass(frozen=True)
class PropertyRead:
    id: str
    property: str
    kind: str


@dataclass(frozen=True)
class PromptCooldown:
    ids: tuple
    seconds: object
    line: int = 0


@dataclass(frozen=True)
class ObjectRef:
    id: str
    service: bool
    kind: str


@dataclass(frozen=True)
class Native:
    name: str
    arguments: tuple
    kind: str


@dataclass(frozen=True)
class Method:
    target: object
    name: str
    arguments: tuple
    kind: str


@dataclass(frozen=True)
class PropertyAccess:
    target: object
    property: str
    kind: str


@dataclass(frozen=True)
class Evaluate:
    value: object
    line: int = 0
