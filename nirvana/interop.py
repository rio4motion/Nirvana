"""Explicit typed interop registry. No user-supplied Luau code is emitted."""
from . import ir
from .instances import CLASSES, COMMON, CONTAINERS
from .values import kind
from .language_pack import normalize

NATIVES={
 'math_abs':(('number',),'number'), 'math_floor':(('number',),'number'),
 'math_min':(('number','number'),'number'), 'math_max':(('number','number'),'number'),
 'math_clamp':(('number','number','number'),'number'),
 'string_upper':(('string',),'string'), 'string_lower':(('string',),'string'),
 'string_length':(('string',),'number'), 'string_sub':(('string','number','number'),'string'),
 'vector3':(('number','number','number'),'vector'), 'rgb':(('number','number','number'),'color'),
 'material':(('string',),'material'),
}
METHODS={'Destroy':((), 'nil'),'IsA':(('string',),'boolean'),'GetFullName':((),'string')}
SPECIAL={'service','object','method','read_property','object_is_a'}


def checked(v,arguments,types,instruction,name):
    if len(arguments)!=len(types):v.fail('function_arguments',instruction,name=name)
    result=[]
    for argument,expected in zip(arguments,types):
        if kind(argument)=='value':argument=ir.Checked(argument,expected)
        elif kind(argument)!=expected:v.fail('type_mismatch',instruction,expected=expected,actual=kind(argument))
        result.append(argument)
    return tuple(result)


def literal(v,value,instruction):
    if not isinstance(value,ir.Literal) or value.kind!='string':v.fail('interop',instruction)
    return value.value


def object_ref(v,name,instruction):
    from .parser import Word
    ids=v.targets({'reference':(Word(name,True),)},instruction)
    if len(ids)!=1:v.fail('interop',instruction)
    return ir.ObjectRef(ids[0],False,'instance:'+v.classes[ids[0]])


def method(v,target,name,arguments,instruction):
    if not kind(target).startswith('instance:') or name not in METHODS:v.fail('interop',instruction)
    class_=kind(target).split(':',1)[1]
    if name=='Destroy' and class_ not in CLASSES:v.fail('interop',instruction)
    types,return_type=METHODS[name]
    return ir.Method(target,name,checked(v,arguments,types,instruction,name),return_type)


def invoke(v,name,args,instruction):
    if name in NATIVES:
        types,return_type=NATIVES[name]
        return ir.Native(name,checked(v,args,types,instruction,name),return_type)
    if name in {'service','object'}:
        if len(args)!=1:v.fail('function_arguments',instruction,name=name)
        text=literal(v,args[0],instruction)
        if name=='object':return object_ref(v,text,instruction)
        services={**{c:c for c in CONTAINERS.values()},'Players':'Players'}
        if text not in services:v.fail('interop',instruction)
        return ir.ObjectRef(text,True,'instance:'+text)
    if name=='object_is_a':
        if len(args)!=2:v.fail('function_arguments',instruction,name=name)
        return method(v,object_ref(v,literal(v,args[0],instruction),instruction),'IsA',(args[1],),instruction)
    if name in {'method','read_property'}:
        if len(args)<2:v.fail('function_arguments',instruction,name=name)
        target=args[0];field=literal(v,args[1],instruction)
        if name=='method':return method(v,target,field,args[2:],instruction)
        if len(args)!=2 or not kind(target).startswith('instance:'):v.fail('interop',instruction)
        class_=kind(target).split(':',1)[1]
        spec=CLASSES.get(class_,COMMON).get(field)
        if spec is None:v.fail('interop',instruction)
        return ir.PropertyAccess(target,field,spec.kind)
    return None
