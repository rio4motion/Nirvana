"""Conservative, optional Roblox advice. Every offered edit is compiler checked."""
import hashlib
import re
from . import ir
from .compiler import compile_ir
from .diagnostics import NirvanaError


def context_diagnostics(source,pack,limits=None):
    try: program=compile_ir(source,pack=pack,limits=limits)
    except NirvanaError: return []
    lines=source.splitlines(keepends=True); offsets=[0]
    for line in lines: offsets.append(offsets[-1]+len(line))
    roots=[op for op in program.operations if isinstance(op,ir.Create) and op.kind == 'Part']
    configured={op.id:{} for op in roots}; touched=set()
    def walk(body):
        for op in body:
            if isinstance(op,(ir.SetProperty,ir.DynamicProperty)) and not getattr(op,'implicit',False):
                for id_ in op.ids:
                    if id_ in configured: configured[id_][op.property]=op
            if isinstance(op,ir.Event): touched.update(op.ids)
            if isinstance(op,ir.Destroy):
                for id_ in op.ids:
                    if id_ in configured: configured[id_]['destroyed']=op
            if hasattr(op,'body'): walk(op.body)
            if isinstance(op,ir.If): walk(op.alternative)
    walk(program.operations)
    results=[]; ro=pack.id=='ro'
    for index,obj in enumerate(roots):
        props=configured[obj.id]
        if 'destroyed' in props: continue
        reference=pack.render['reference'].format(index=index+1)
        raw=lines[obj.line-1]; indent=raw[:len(raw)-len(raw.lstrip())]
        insertion=offsets[obj.line]
        relevant=[raw,*[lines[p.line-1] for p in props.values() if p.line]]
        fingerprint=hashlib.sha256('\n'.join(text.rstrip('\r\n') for text in relevant).encode()).hexdigest()[:16]
        def advice(code,severity,op,values,message):
            rule=next(r for r in pack.rules if r.op==op and all(k in {'reference',*values} for k in re.findall(r'\{(\w+)\}',r.pattern)))
            text=indent+rule.pattern.format(reference=reference,**values)+'\n'
            if not raw.endswith('\n'): text='\n'+text
            candidate=source[:insertion]+text+source[insertion:]
            try: compile_ir(candidate,pack=pack,limits=limits)
            except NirvanaError: return
            label=('Adaugă: ' if ro else 'Insert: ')+text.strip()
            correction=dict(label=label,insert_text=text,start=insertion,end=insertion,kind='suggestion',explanation=message,guide=pack.commands[op].guide(rule,pack.key))
            results.append(dict(id=f'{code}:{index}',fingerprint=fingerprint,code=code,severity=severity,message=message,
                                start=offsets[obj.line-1]+len(indent),end=offsets[obj.line]-len(raw)+len(raw.rstrip()),corrections=[correction]))
        messages=pack.intelligence.get('messages',{})
        if 'Position' not in props and 'position' in messages:
            advice('part_position','suggestion','position',dict(x=0,y=5,z=0),messages['position'])
        if 'Anchored' not in props and 'anchor' in messages:
            advice('part_anchor','warning','anchor',{},messages['anchor'])
        size=props.get('Size')
        if obj.id in touched and isinstance(size,ir.SetProperty) and min(size.value)<0.1 and 'touch_size' in messages:
            # No size replacement: the intended dimensions cannot be inferred.
            results.append(dict(id=f'part_touch_size:{index}',fingerprint=fingerprint,code='part_touch_size',severity='suggestion',
                                message=messages['touch_size'],start=offsets[size.line-1],end=offsets[size.line],corrections=[]))
        if len(results)>=12: break
    return results
