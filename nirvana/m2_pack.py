"""Language-neutral extension schema. All literal words are supplied by packs."""
from .m3_pack import SCHEMAS as M3_SCHEMAS
from .expansion_pack import OPENERS as EXTRA_OPENERS, CONTEXTS as EXTRA_CONTEXTS
SCHEMAS = {
    **M3_SCHEMAS,
    "if": ({"condition"}, {"condition":"expression"}),
    "otherwise": (set(), {}), "end": (set(), {}),
    "remember": ({"name", "value"}, {"name":"name", "value":"expression"}),
    "increase": ({"name", "amount"}, {"name":"name", "amount":"expression"}),
    "decrease": ({"name", "amount"}, {"name":"name", "amount":"expression"}),
    "repeat": ({"count"}, {"count":"expression"}),
    "wait": ({"seconds"}, {"seconds":"expression"}),
    "touch": ({"reference"}, {"reference":"reference"}),
    "untouch": ({"reference"}, {"reference":"reference"}),
    "damage": ({"amount"}, {"amount":"expression"}),
    "heal": ({"amount"}, {"amount":"expression"}),
    "destroy": ({"reference"}, {"reference":"reference"}),
    "action": ({"name"}, {"name":"name", "parameter":"name"}),
    "call": ({"name"}, {"name":"name", "amount":"expression"}),
    "assign": ({"name", "value"}, {"name":"name", "value":"expression"}),
    "show": ({"value"}, {"value":"expression"}),
    "elseif": ({"condition"}, {"condition":"expression"}),
    "while": ({"condition"}, {"condition":"expression"}),
    "count": ({"name", "start", "stop"}, {"name":"name", "start":"operand", "stop":"operand"}),
    "break": (set(), {}), "continue": (set(), {}),
    "property": ({"reference", "property", "value"}, {"reference":"reference", "property":"name", "value":"expression"}),
}
MESSAGES = {
    "unfinished": {"block", "line", "end"}, "nesting": {"line"},
    "unknown_variable": {"name"}, "variable_name": set(), "duplicate_variable": {"name"},
    "condition": set(), "repeat_limit": set(), "wait_limit": set(), "amount_limit": set(),
    "unsupported_event": {"forms"}, "scope": set(), "player_scope": set(),
    "unknown_action": {"name"}, "arguments": {"name"}, "declaration_limit": set(),
    "expression": set(), "type_mismatch": {"expected", "actual"},
    "loop_scope": set(), "property_name": {"name"}, "property_value": {"name"},
    "resource_limit": {"limit"},
    "unreachable": set(),
    "missing_argument": {"prefix", "expected"},
    **{f"expected_{kind}": set() for kind in ("number","value","reference","name","condition")},
    **{f"action_{op}": set() for op in SCHEMAS},
}
EVENTS = {"touch": ("touch", True), "untouch": ("untouch", True), "interact": ("interact", True), "hold_start":("hold_start",True),"hold_stop":("hold_stop",True)}
OPENERS = {"if", "repeat", "while", "count", "action", *EVENTS, *EXTRA_OPENERS}
CONTEXTS={"action":("top",),**{op:("top",) for op in EVENTS},"break":("loop",),"continue":("loop",),
          **EXTRA_CONTEXTS,
          "stat":("top",),"number_stat":("top",),**{op:("player",) for op in ("stat_set","stat_increase","stat_decrease","stat_reset","stat_read")},
          "otherwise":("if_branch",),"elseif":("if_branch",),"end":("block",),"damage":("player",),"heal":("player",)}
