"""Language-neutral collection/function schemas; no target API strings."""
SCHEMAS = {
    'method': ({'method','reference','arguments'}, {'method':'name','reference':'reference','arguments':'expression'}),
    'prompt_cooldown': ({'reference','seconds'}, {'reference':'reference','seconds':'expression'}),
    'prompt_hold_duration': ({'reference','seconds'}, {'reference':'reference','seconds':'expression'}),
    'hold_start': ({'reference'}, {'reference':'reference'}),
    'hold_stop': ({'reference'}, {'reference':'reference'}),
    'color_value': ({'reference','value'}, {'reference':'reference','value':'name'}),
    'material_value': ({'reference','value'}, {'reference':'reference','value':'expression'}),
    'after': ({'seconds'}, {'seconds':'expression'}),
    'list': ({'name'}, {'name':'name'}),
    'dictionary': ({'name'}, {'name':'name'}),
    'append': ({'value','collection'}, {'value':'expression','collection':'expression'}),
    'insert': ({'value','index','collection'}, {'value':'expression','index':'expression','collection':'expression'}),
    'remove': ({'index','collection'}, {'index':'expression','collection':'expression'}),
    'index_set': ({'target','value'}, {'target':'indexed','value':'expression'}),
    'entry_set': ({'key','collection','value'}, {'key':'name','collection':'expression','value':'expression'}),
    'index_increase': ({'target','amount'}, {'target':'indexed','amount':'expression'}),
    'index_decrease': ({'target','amount'}, {'target':'indexed','amount':'expression'}),
    'each': ({'name','collection'}, {'name':'name','collection':'expression'}),
    'each_pair': ({'key','name','collection'}, {'key':'name','name':'name','collection':'expression'}),
    'function': ({'name'}, {'name':'name','parameters':'expression','type':'types','natural':'boolean','procedure':'boolean'}),
    'function_call': ({'name'}, {'name':'name','arguments':'expression'}),
    'function_answer': ({'name','answer'}, {'name':'name','arguments':'expression','answer':'name'}),
    'return': ({'value'}, {'value':'expression'}),
}
MESSAGES = {
    'interop':set(),
    'property_read':set(),
    'collection_type': set(), 'collection_index': set(), 'collection_nil': set(),
    'function_unknown': {'name'}, 'function_arguments': {'name'},
    'function_signature': set(), 'return_scope': set(), 'return_missing': set(),
}
OPENERS = {'each','each_pair','function','after'}
CONTEXTS = {'function':('top',), 'return':('function',)}
