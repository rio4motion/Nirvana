"""Optional M3 grammar schemas; literal words remain in language packs."""
from .expansion_pack import SCHEMAS as EXPANSION_SCHEMAS, MESSAGES as EXPANSION_MESSAGES
SCHEMAS = {
    **EXPANSION_SCHEMAS,
    "stat": ({"name","value"}, {"name":"name","value":"expression"}),
    "number_stat": ({"name","value"}, {"name":"name","value":"expression"}),
    "stat_set": ({"name","value"}, {"name":"name","value":"expression"}),
    "stat_increase": ({"name","amount"}, {"name":"name","amount":"expression"}),
    "stat_decrease": ({"name","amount"}, {"name":"name","amount":"expression"}),
    "stat_reset": ({"name"}, {"name":"name"}),
    "stat_read": ({"name","alias"}, {"name":"name","alias":"name"}),
    "prompt": ({"reference"}, {"reference":"reference"}),
    "prompt_key": ({"reference", "key"}, {"reference":"reference", "key":"name"}),
    "prompt_property": ({"reference", "property", "value"}, {"reference":"reference", "property":"name", "value":"expression"}),
    "interact": ({"reference"}, {"reference":"reference"}),
    "instance": ({"class", "name"}, {"class": "classname", "name": "name"}),
    "parent_object": ({"reference", "container"}, {"reference": "reference", "container": "reference"}),
    "find": ({"class", "name", "container", "alias"}, {"class": "classname", "name": "name", "container": "reference", "alias": "name"}),
}
MESSAGES = {
    **EXPANSION_MESSAGES,
    "stat_unknown": {"name"}, "stat_definition": set(),
    "prompt_target": set(), "prompt_duplicate": set(), "event_duplicate": set(), "prompt_key_value": set(),
    "instance_class": {"name"}, "instance_property": {"name", "class"},
    "instance_parent": set(), "instance_value": {"name"}, "instance_container": set(),
}
