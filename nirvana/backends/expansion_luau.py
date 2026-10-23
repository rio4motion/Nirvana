"""Additive emitters for universal operations using the Luau helper registry."""
from .. import ir
from .luau import quote
from ..instances import CLASSES


def expression(g,value):
    line=g.current_line
    if isinstance(value,ir.ObjectRef):
        g.require('_nv_ref')
        target=f'game:GetService({quote(value.id)})' if value.service else g.objects[value.id]
        return f'_nv_ref({target}, {quote(value.kind.split(":",1)[1])}, {line})'
    if isinstance(value,ir.Native):
        g.require('_nv_native');g.context()
        return f'_nv_native(_nv_ctx, {quote(value.name)}, {{{", ".join(g.expr(a) for a in value.arguments)}}}, {line})'
    if isinstance(value,ir.Method):
        g.require('_nv_method');g.context()
        return f'_nv_method(_nv_ctx, {g.expr(value.target)}, {quote(value.name)}, {{{", ".join(g.expr(a) for a in value.arguments)}}}, {line})'
    if isinstance(value,ir.PropertyAccess):
        g.require('_nv_read')
        return f'_nv_read({g.expr(value.target)}, {quote(value.target.kind.split(":",1)[1])}, {quote(value.property)}, {quote(value.kind)}, {line})'
    if isinstance(value,ir.PropertyRead):
        g.require('_nv_read')
        return f'_nv_read({g.objects[value.id]}, {quote(g.classes[value.id])}, {quote(value.property)}, {quote(value.kind)}, {line})'
    if isinstance(value,ir.Checked):return g.guard(g.expr(value.value),value.kind,line)
    if isinstance(value,ir.Collection):
        g.require('_nv_collection_new');g.context()
        entries=', '.join('{'+g.expr(k)+', '+g.expr(v)+'}' for k,v in value.entries) if value.kind=='dictionary' else ', '.join(g.expr(v) for v in value.entries)
        from ..values import kind
        # Generic values may evaluate to nil. Preserve every written slot so
        # the constructor rejects holes and trailing nil instead of truncating.
        packed=value.kind=='list' and any(kind(v)=='value' for v in value.entries)
        entries=f'table.pack({entries})' if packed else '{'+entries+'}'
        return f'_nv_collection_new(_nv_ctx, {quote(value.kind)}, {entries}, {line})'
    if isinstance(value,ir.Index):
        g.require('_nv_index');g.context()
        return f'_nv_index(_nv_ctx, {g.expr(value.collection)}, {g.expr(value.index)}, {line})'
    if isinstance(value,ir.Length):
        g.require('_nv_length');g.context()
        return f'_nv_length(_nv_ctx, {g.expr(value.collection)}, {line})'
    if isinstance(value,ir.Invoke):
        g.require('_nv_invoke','_nv_functions');g.context()
        arguments=''.join(', '+g.expr(v) for v in value.arguments)
        return f'_nv_invoke(_nv_ctx, _nv_functions.{value.id}, {line}{arguments})'
    return None


def operation(g,op,indent):
    if isinstance(op,ir.Evaluate):g.emit(g.expr(op.value),indent)
    elif isinstance(op,ir.PromptCooldown):
        g.require('_nv_set_cooldown')
        for id_ in op.ids:g.emit(f'_nv_set_cooldown({g.objects[id_]}, {g.expr(op.seconds)}, {op.line})',indent)
    elif isinstance(op,ir.Delay):
        g.require('_nv_delay');g.context()
        g.emit(f'_nv_delay(_nv_ctx, {g.expr(op.seconds)}, function()',indent)
        g.local_context+=1;g.block(op.body,indent+1);g.local_context-=1
        g.emit(f'end, {op.line})',indent)
    elif isinstance(op,ir.CollectionEdit):
        g.require('_nv_collection_edit');g.context()
        index=g.expr(op.index) if op.index is not None else 'nil'
        value=g.expr(op.value) if op.value is not None else 'nil'
        g.emit(f'_nv_collection_edit(_nv_ctx, {quote(op.operation)}, {g.expr(op.collection)}, {index}, {value}, {op.line})',indent)
    elif isinstance(op,ir.Each):
        g.require('_nv_snapshot','_nv_step');g.context()
        g.scope_count+=1;entry=f'_nv_entry_{g.scope_count}'
        g.emit(f'for _, {entry} in ipairs(_nv_snapshot(_nv_ctx, {g.expr(op.collection)}, {op.line})) do',indent)
        g.emit(f'_nv_step(_nv_ctx, {op.line})',indent+1)
        if op.key:g.emit(f'local {g.expr(op.key)} = {entry}[1]',indent+1)
        g.emit(f'local {g.expr(op.variable)} = {entry}[2]',indent+1)
        g.block(op.body,indent+1,loop=True);g.emit('end',indent)
    elif isinstance(op,ir.Function):
        g.require('_nv_functions')
        args=''.join(', '+g.expr(p) for p in op.parameters)
        g.emit(f'_nv_functions.{op.id} = function(_nv_ctx{args})',indent)
        for p in op.parameters:g.emit(f'{g.expr(p)} = {g.guard(g.expr(p),p.kind,op.line)}',indent+1)
        g.local_context+=1;g.function_scopes.append(len(g.scopes))
        g.block(op.body,indent+1)
        g.function_scopes.pop();g.local_context-=1
        g.emit('end',indent)
    elif isinstance(op,ir.Return):
        g.emit(f'local _nv_result = {g.expr(op.value)}',indent)
        for finalizers,_ in reversed(g.scopes[g.function_scopes[-1]:]):
            for finalizer in finalizers:
                for id_ in finalizer.ids:
                    if id_ in g.objects:
                        g.finalize(id_,op.line,indent)
        g.emit('return _nv_result',indent)
        return True,True
    else:return False,False
    return True,False
