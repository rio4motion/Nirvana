"""Closed Roblox class/property registry shared by validation and assistance.

These are compiler policy ranges, not promises about every Roblox property.
Adding a class does not permit arbitrary property writes or engine services.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PropertySpec:
    kind: str
    lower: float = -1_000_000
    upper: float = 1_000_000
    integer: bool = False


NUMBER = PropertySpec("number")
BOOLEAN = PropertySpec("boolean")
TEXT = PropertySpec("string")
COMMON = {"Name": TEXT}
PART = {**COMMON, **{p: BOOLEAN for p in ("Anchored", "CanCollide", "CanTouch", "CanQuery", "CastShadow", "Massless")},
        "Transparency": PropertySpec("number", 0, 1), "Reflectance": PropertySpec("number", 0, 1),
        "Material": PropertySpec("material"), "Color":PropertySpec('color'), **{p: PropertySpec("vector") for p in ("Size", "Position")}}
CLASSES = {
    "Part": PART, "Folder": COMMON, "Model": COMMON,
    "IntValue": {**COMMON, "Value": PropertySpec("number", integer=True)},
    "NumberValue": {**COMMON, "Value": NUMBER},
    "BoolValue": {**COMMON, "Value": BOOLEAN},
    "StringValue": {**COMMON, "Value": TEXT},
    "ProximityPrompt": {**COMMON, "KeyboardKeyCode": PropertySpec("key"), "ActionText": TEXT, "ObjectText": TEXT,
                        "HoldDuration": PropertySpec("number", 0, 60), "MaxActivationDistance": PropertySpec("number", 0, 100),
                        "Enabled": BOOLEAN, "RequiresLineOfSight": BOOLEAN},
}
CONTAINERS = {"workspace": "Workspace", "replicatedstorage": "ReplicatedStorage", "serverstorage": "ServerStorage"}


def can_parent(child, parent):
    if child == "ProximityPrompt":
        return parent == "Part"  # Model prompts need a PrimaryPart; deferred deliberately.
    return parent in {"Part", "Folder", "Model", *CONTAINERS.values()}
