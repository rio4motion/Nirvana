"""Additive collection and function validation on the existing lexical walker."""
from . import ir
from .diagnostics import NirvanaError
from .language_pack import normalize
from .parser import Block, Word
from .values import kind


def returns(body):
    for op in body:
        if isinstance(op,ir.Return): return True
        if isinstance(op,ir.If) and returns(op.body) and returns(op.alternative): return True
    return False


def handle(v,node,depth,context,loops,declared):
    i=node.instruction if isinstance(node,Block) else node
    op,a,line=i.op,i.values,i.line
    val=lambda tokens,expected=None:v.value(tokens,i,expected)
    def declare(name,type_):
        key=v.name(name,i)
        if key in declared:v.fail('duplicate_variable',i,name=name)
        variable=v.new_variable(name,i,type_);v.variables[key]=variable;declared.add(key)
        return variable
    if op=='function_call':
        from .function_calls import invoke
        return (ir.Evaluate(invoke(v,i),line),),False
    if op=='function_answer':
        from .function_calls import invoke,fail
        from .parser import words
        token=words(i.source)[-1]
        name=a['answer']
        try:key=v.name(name,i)
        except NirvanaError:
            fail(v.pack,i,'function_answer_name',(token,))
        if key in declared:v.fail('duplicate_variable',i,name=name)
        value=invoke(v,i)
        if kind(value)=='nil':fail(v.pack,i,'function_answer_nil',(token,),name=a['name'])
        variable=declare(name,kind(value))
        return (ir.Remember(variable,value,line),),False
    if op=='method':
        from .interop import method,object_ref
        targets=v.targets(a,i)
        if len(targets)!=1:v.fail('interop',i)
        target=ir.ObjectRef(targets[0],False,'instance:'+v.classes[targets[0]])
        tokens=a['arguments']
        none=v.pack.logic.get('syntax',{}).get('none','none')
        arguments=() if len(tokens)==1 and v.pack.key(tokens[0].text)==v.pack.key(none) else (val(tokens),)
        return (ir.Evaluate(method(v,target,a['method'],arguments,i),line),),False
    if op in {'prompt_cooldown','prompt_hold_duration'}:
        targets=v.prompt_targets(v.targets(a,i),i)
        seconds=v.bounded(a['seconds'],i,'wait_limit',3600 if op=='prompt_cooldown' else 60)
        result=ir.PromptCooldown(targets,seconds,line) if op=='prompt_cooldown' else ir.DynamicProperty(targets,'HoldDuration',seconds,line)
        return (result,),False
    if op=='color_value':
        variable=v.variable(a['value'],i)
        if variable.kind!='color':v.fail('type_mismatch',i,expected='color',actual=variable.kind)
        targets=v.targets(a,i);v.supported(targets,'Color',i)
        return (ir.DynamicProperty(targets,'Color',variable,line),),False
    if op=='material_value':
        value=val(a['value'],'material');targets=v.targets(a,i);v.supported(targets,'Material',i)
        return (ir.DynamicProperty(targets,'Material',value,line),),False
    if op=='after':
        seconds=v.bounded(a['seconds'],i,'wait_limit',3600)
        previous=v.current_function;v.current_function=None
        try:body=v.walk(node.body,depth+1,context,loops=0)
        finally:v.current_function=previous
        return (ir.Delay(seconds,body,line),),False
    if op in {'list','dictionary'}:
        variable=declare(a['name'],op)
        return (ir.Remember(variable,ir.Collection(op),line),),False
    if op in {'append','insert','remove'}:
        collection=val(a['collection'])
        if kind(collection) not in ({'list','dictionary','value'} if op=='remove' else {'list','value'}):v.fail('collection_type',i)
        index=val(a['index']) if 'index' in a else None
        if index is not None:
            expected='string' if kind(collection)=='dictionary' else 'number' if kind(collection)=='list' else None
            if expected and kind(index)!=expected:v.fail('type_mismatch',i,expected=expected,actual=kind(index))
        value=val(a['value']) if 'value' in a else None
        if value is not None and kind(value)=='nil':v.fail('collection_nil',i)
        return (ir.CollectionEdit(op,collection,index,value,line),),False
    if op=='entry_set':
        collection=val(a['collection'])
        if kind(collection) not in {'dictionary','value'}:v.fail('type_mismatch',i,expected='dictionary',actual=kind(collection))
        key=val((Word(a['key'],quoted=True),),'string')
        value=val(a['value'])
        if kind(value)=='nil':v.fail('collection_nil',i)
        return (ir.CollectionEdit('set',collection,key,value,line),),False
    if op in {'index_set','index_increase','index_decrease'}:
        target=val(a['target'])
        if not isinstance(target,ir.Index):v.fail('collection_index',i)
        value=val(a.get('value',a.get('amount')),None if op=='index_set' else 'number')
        if kind(value)=='nil':v.fail('collection_nil',i)
        return (ir.CollectionEdit(op[6:],target.collection,target.index,value,line),),False
    if op in {'each','each_pair'}:
        collection=val(a['collection'])
        if kind(collection) not in {'list','dictionary','value'}:v.fail('collection_type',i)
        variable=v.new_variable(a['name'],i,'value')
        key=v.new_variable(a['key'],i,'value') if op=='each_pair' else None
        if key and normalize(key.name)==normalize(variable.name):v.fail('duplicate_variable',i,name=key.name)
        body=v.walk(node.body,depth+1,context,parameter=tuple(x for x in (key,variable) if x),loops=loops+1)
        return (ir.Each(variable,collection,body,key,line),),False
    if op=='function':
        if depth:v.fail('scope',i)
        if 'type' not in a and not a.get('procedure'):v.fail('function_signature',i)
        key=v.name(a['name'],i)
        from .interop import NATIVES,SPECIAL
        if key in NATIVES or key in SPECIAL:v.fail('function_signature',i)
        if key in v.functions or len(v.functions)>=16:v.fail('function_signature',i)
        from .function_syntax import parameters as parse_parameters
        parameters=[]
        for type_,name in parse_parameters(i,v.pack):
            if any(normalize(p.name)==normalize(name.text) for p in parameters):v.fail('duplicate_variable',i,name=name.text)
            parameters.append(v.new_variable(name.text,i,type_))
        function=ir.Function(f'f{len(v.functions)+1}',a['name'],tuple(parameters),a.get('type','nil'),line=line)
        v.functions[key]=function
        previous=v.current_function;v.current_function=function
        try:body=v.walk(node.body,depth+1,None,parameter=tuple(parameters))
        finally:v.current_function=previous
        if not returns(body):
            if a.get('procedure'): body=(*body,ir.Return(ir.Literal(None,'nil'),line))
            else:v.fail('return_missing',i)
        function=ir.Function(function.id,function.name,function.parameters,function.kind,body,line)
        v.functions[key]=function
        return (function,),False
    if op=='return':
        if v.current_function is None:v.fail('return_scope',i)
        return (ir.Return(val(a['value'],v.current_function.kind),line),),True
    return None
