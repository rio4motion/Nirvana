"""Offline grammar-aware editor API. Ranges are Python Unicode character offsets.

No source is changed by analysis. Clients explicitly apply a completion's edit.
Incomplete current statements and unfinished blocks receive hints, not errors.
"""
from dataclasses import asdict, dataclass
from functools import lru_cache
import difflib
import json
import re
from . import ir
from .compiler import compile_ir
from .diagnostics import NirvanaError
from .language_pack import ALL_SCHEMAS, NUMBER, SLOT, load_pack, normalize
from .m2_pack import OPENERS, EVENTS, CONTEXTS
from .parser import match_rule, words, Word, recognized
from .references import resolve, is_part_form
from .values import parse_value, kind, LEX


class ObjectName(str):
    """A visible name also retains its class for typed editor suggestions."""
    def __new__(cls, name, class_='Part'):
        value = super().__new__(cls,name)
        value.class_ = class_
        return value


class ActionSymbols(dict):
    def __init__(self):
        super().__init__();self.functions={};self.function_names={};self.function_parameters={}


def preview_invoke(name,args,actions,objects):
    from .interop import NATIVES
    key=normalize(name)
    if key in actions.functions:return ir.Invoke(name,args,actions.functions[key])
    if name in NATIVES:return ir.Native(name,args,NATIVES[name][1])
    if name=='object' and len(args)==1 and isinstance(args[0],ir.Literal):
        target=next(o for o in objects if normalize(o)==normalize(args[0].value))
        return ir.ObjectRef(str(target),False,'instance:'+target.class_)
    if name=='service' and len(args)==1 and isinstance(args[0],ir.Literal):
        return ir.ObjectRef(args[0].value,True,'instance:'+args[0].value)
    if name=='object_is_a':return ir.Native(name,args,'boolean')
    if name=='method' and len(args)>=2 and isinstance(args[1],ir.Literal):
        from .interop import METHODS
        return ir.Method(args[0],args[1].value,args[2:],METHODS[args[1].value][1])
    if name=='read_property' and len(args)==2 and isinstance(args[1],ir.Literal):
        from .instances import CLASSES,COMMON
        return ir.PropertyAccess(args[0],args[1].value,CLASSES.get(args[0].kind.split(':')[1],COMMON)[args[1].value].kind)
    raise KeyError(name)


def preview_property(name,prop,objects):
    from .instances import CLASSES
    target=next((o for o in objects if normalize(o)==normalize(name)),None)
    class_=getattr(target,'class_','Part')
    return ir.PropertyRead(name,prop,CLASSES[class_][prop].kind)


def object_ids(reference,objects,pack):
    return [i for i,o in enumerate(objects) if not is_part_form(reference,pack) or getattr(o,'class_','Part')=='Part']


@dataclass(frozen=True)
class Completion:
    label: str
    insert_text: str
    start: int
    end: int
    kind: str
    explanation: str
    guide: dict | None = None


@lru_cache(maxsize=8)
def _pack(language):
    return load_pack(language)


def _instruction(line, pack):
    try:
        if len(line)>4096:
            return None
        tokens = words(line)
        if len(tokens)>128 or any(len(w.text)>1000 for w in tokens):
            return None
    except (ValueError, RecursionError):
        return None
    matched = recognized(tokens,pack)
    return matched[0] if len(matched)==1 else None


def _variable_span(line,name,pack):
    """Find an identifier use, excluding quoted data and grammar words."""
    matched=_instruction(line,pack)
    if not matched:return None
    rule,values=matched
    fields=ALL_SCHEMAS[rule.op][1]
    if rule.op in {'assign','increase','decrease'} and normalize(values['name'])==normalize(name):
        token=words(line)[rule.tokens.index('{name}')]
        return token.start,token.end
    candidates=[token for field,value in values.items() if (fields.get(field) in {'expression','operand','number'} or field=='_compact') and isinstance(value,tuple) for token in value if not token.quoted]
    for token in candidates:
        for match in LEX.finditer(token.text):
            if match[0].isidentifier() and normalize(match[0])==normalize(name) and not line[token.start+match.end():].lstrip().startswith('('):
                return token.start+match.start(),token.start+match.end()
    return None


def _symbols(source, pack):
    variables, objects, actions, stack = {}, [], ActionSymbols(), []
    for line in source.splitlines():
        matched = _instruction(line,pack)
        if not matched:
            continue
        rule,values = matched
        if rule.op in OPENERS:
            if len(stack)>=16: continue
            stack.append(dict(op=rule.op, variables=dict(variables), objects=list(objects), values=values, alternative=False, requires_player=False))
            if rule.op=="action" and "parameter" in values:
                name=values["parameter"]; variables[normalize(name)]=ir.Variable(name,name)
            if rule.op=="count":
                name=values["name"]; variables[normalize(name)]=ir.Variable(name,name)
            if rule.op in {'each','each_pair'}:
                for field in ('name','key'):
                    if field in values:
                        name=values[field];variables[normalize(name)]=ir.Variable(name,name,'value')
            if rule.op=='function':
                from .function_syntax import parameters
                from .parser import Instruction
                try:
                    inputs=parameters(Instruction('function',values,0,line),pack)
                except NirvanaError:
                    continue
                for type_,token in inputs:
                    name=token.text;variables[normalize(name)]=ir.Variable(name,name,type_)
                actions.functions[normalize(values['name'])]=values.get('type','nil')
                if len(stack)==1 and values['name'].isidentifier():
                    key=normalize(values['name'])
                    actions.function_names[key]=values['name']
                    actions.function_parameters[key]=inputs
        elif rule.op in {"otherwise","elseif"} and stack:
            variables=dict(stack[-1]["variables"]); objects=list(stack[-1]["objects"])
            stack[-1]["alternative"] = rule.op=="otherwise"
        elif rule.op=="end" and stack:
            frame=stack.pop(); variables=frame["variables"]; objects=frame["objects"]
            if frame["op"]=="action": actions[normalize(frame["values"]["name"])]=dict(frame["values"],requires_player=frame['requires_player'])
        elif rule.op in {'damage','heal','stat_set','stat_increase','stat_decrease','stat_reset','stat_read'} or rule.op=='call' and actions.get(normalize(values['name']),{}).get('requires_player'):
            for frame in stack:
                if frame['op']=='action': frame['requires_player']=True
            if rule.op=='stat_read':
                name=values['alias'];variables[normalize(name)]=ir.Variable(name,name)
        elif rule.op=="remember":
            name=values["name"]
            try:
                value=parse_value(values["value"],pack,lambda n:variables[normalize(n)],lambda *a,**kw:(_ for _ in ()).throw(ValueError()),lambda n,args:preview_invoke(n,args,actions,objects),lambda n,p:preview_property(n,p,objects))
                variables[normalize(name)]=ir.Variable(name,name,kind(value))
            except (ValueError,KeyError,StopIteration,IndexError):
                pass
        elif rule.op=='function_answer':
            type_=actions.functions.get(normalize(values['name']))
            name=values['answer']
            if type_ and type_!='nil' and name.isidentifier():
                variables[normalize(name)]=ir.Variable(name,name,type_)
        elif rule.op in {'list','dictionary'}:
            name=values['name'];variables[normalize(name)]=ir.Variable(name,name,rule.op)
        elif rule.op=="create":
            for _ in range(min(max(values["count"],0),128-len(objects))):
                objects.append(ObjectName(values.get("name",'')))
        elif rule.op in {'instance','find'}:
            text=' '.join(w.text for w in values['class'])
            class_=next((v for k,v in pack.vocabulary.get('classes',{}).items() if pack.key(k)==pack.key(text)),text)
            if len(objects)<128: objects.append(ObjectName(values.get('alias',values['name']),class_))
        elif rule.op=="destroy":
            ids=object_ids(values['reference'],objects,pack); names={i:n for i,n in enumerate(objects) if n}
            try:
                targets=resolve(values['reference'],ids,names,pack,None,lambda *a,**kw:(_ for _ in ()).throw(ValueError()))
                for target in targets: objects[target]=ObjectName('',getattr(objects[target],'class_','Part'))
            except ValueError:
                pass
        elif rule.op=="name":
            try:
                targets=resolve(values['reference'],object_ids(values['reference'],objects,pack),{i:n for i,n in enumerate(objects) if n},pack,None,lambda *a,**kw:(_ for _ in ()).throw(ValueError()))
                for target in targets: objects[target]=ObjectName(values['name'],getattr(objects[target],'class_','Part'))
            except ValueError:
                pass
    return variables,objects,actions,stack


def _allowed(rule, stack, pack):
    definition=pack.commands.get(rule.op)
    contexts=definition.contexts if definition else ()
    # Old packs retain their validated compiler contexts without metadata.
    if not definition:
        contexts=CONTEXTS.get(rule.op,())
    if 'top' in contexts and stack: return False
    if 'loop' in contexts and not any(f['op'] in {'repeat','while','count','each','each_pair'} for f in stack): return False
    if 'function' in contexts and not any(f['op']=='function' for f in stack): return False
    if 'player' in contexts and not any(f['op'] in {*EVENTS,'action'} for f in stack): return False
    if 'block' in contexts and not stack: return False
    if 'if_branch' in contexts and (not stack or stack[-1]['op']!='if' or stack[-1]['alternative']): return False
    return True


def _draft_state(text):
    quoted=escaped=False
    parentheses=0
    for char in text:
        if escaped:
            escaped=False
        elif quoted and char=='\\':
            escaped=True
        elif char=='"':
            quoted=not quoted
        elif not quoted:
            if char=='#': return True,False,parentheses
            if char=='(': parentheses+=1
            elif char==')': parentheses-=1
    return False,quoted,parentheses


def assist(source, cursor=None, language="en", *, selection_end=None, limits=None):
    """Return serializable completions, diagnostics, and visible symbols at a cursor.

    Completion edits contain exclusive end offsets and replace only their range.
    A complete compiler validation also runs; source is never evaluated.
    """
    if len(source)>1_048_576: raise ValueError("Source exceeds 1 MiB.")
    cursor=len(source) if cursor is None else cursor
    if not 0<=cursor<=len(source): raise ValueError("Cursor is outside the source.")
    selection_end=cursor if selection_end is None else selection_end
    if not cursor<=selection_end<=len(source): raise ValueError('Selection is outside the source.')
    pack=_pack(language); ro=language=="ro"
    line_start=source.rfind("\n",0,cursor)+1
    line_end=source.find("\n",cursor)
    if line_end<0: line_end=len(source)
    prefix=source[line_start:cursor]
    variables,objects,actions,stack=_symbols(source[:line_start],pack)
    stats=[]
    for prior in source[:line_start].splitlines():
        matched=_instruction(prior,pack)
        if matched and matched[0].op in {'stat','number_stat'}: stats.append(matched[1]['name'])
    # Keep quoted names together, including a quote still being typed.
    matches=list(re.finditer(r'"(?:[^"\\]|\\.)*(?:"|$)|,|[^\s,]+',prefix))
    editing=bool(matches and matches[-1].end()==len(prefix) and matches[-1].group()!=',')
    current=matches[-1].group() if editing else ""
    start=line_start+(matches[-1].start() if editing else len(prefix))
    # Expressions can be written without spaces: complete just the identifier
    # after punctuation, preserving the parentheses/operator already entered.
    if editing and not current.startswith('"'):
        word=re.search(r'[^\W\d]\w*$',current)
        if word and word.start() and any(c in '()+-*/%^<>=~!' for c in current[:word.start()]):
            start+=word.start(); current=word[0]
    end=cursor
    if editing:
        tail=re.match(r'\w*' if current.isidentifier() else r'[^\s,]*',source[cursor:line_end]); end+=len(tail[0])
    before=source[line_start:start] if editing else prefix
    try: tokens=words(before)
    except ValueError: tokens=[]
    def preview(group):
        try:
            return parse_value(group,pack,lambda n:variables[normalize(n)],lambda *a,**kw:(_ for _ in ()).throw(ValueError()),lambda n,args:preview_invoke(n,args,actions,objects),lambda n,p:preview_property(n,p,objects))
        except (IndexError,StopIteration,AttributeError,TypeError):
            raise ValueError('Incomplete expression') from None
    suggestions={}
    active_rule=None
    viable=False
    expected=set()

    def add(label, explanation, suggestion_kind="completion", edit_start=start, edit_end=end, insert=None, guide_override=None):
        insert=label if insert is None else insert
        key=(edit_start,edit_end,insert)
        command=pack.commands.get(active_rule.op) if active_rule else None
        guide=guide_override or (command.guide(active_rule,pack.key) if command else None)
        if key in suggestions:
            from .expansion_pack import SCHEMAS as EXTRA_SCHEMAS
            previous=(suggestions[key].guide or {}).get('operation')
            if guide and guide.get('operation') in EXTRA_SCHEMAS and previous not in EXTRA_SCHEMAS:return
        suggestions[key]=Completion(label,insert,edit_start,edit_end,suggestion_kind,explanation,guide)

    def wanted_kind(rule,field):
        field_kind=ALL_SCHEMAS[rule.op][1][field]
        wanted="number" if field_kind!="expression" or rule.op in {"increase","decrease","repeat","wait","damage","heal","call"} else None
        if rule.op in {'function_call','function_answer'} and field=='arguments':
            position=rule.tokens.index('{name}')
            if position<len(tokens):
                inputs=actions.function_parameters.get(normalize(tokens[position].text),())
                from .function_calls import argument_groups
                try:groups=argument_groups(tokens[position+2:],lambda _:(_ for _ in ()).throw(ValueError()),partial=True)
                except ValueError:groups=()
                if groups and len(groups)<=len(inputs):wanted=inputs[len(groups)-1][0]
        if rule.op=="assign":
            name_position=next((i for i,t in enumerate(rule.tokens) if t=='{name}'),-1)
            if 0<=name_position<len(tokens): wanted=getattr(variables.get(normalize(tokens[name_position].text)),"kind",None)
        if rule.op in {"property","prompt_property"}:
            prop_position=next(i for i,t in enumerate(rule.tokens) if t=='{property}')
            separator=rule.tokens[prop_position-1]
            prop_token=next((tokens[i+1].text for i,t in enumerate(tokens[:-1]) if normalize(t.text)==normalize(separator)),None)
            prop=next((v for k,v in pack.vocabulary.get('properties',{}).items() if pack.key(k)==pack.key(prop_token or '')),None)
            from .instances import CLASSES
            target=next((o for o in objects if o and any(t.text==o for t in tokens)),None)
            class_='ProximityPrompt' if rule.op=='prompt_property' else getattr(target,'class_','Part')
            spec=CLASSES.get(class_,{}).get(prop)
            wanted=spec.kind if spec else None
        return wanted

    def choices(rule,field):
        field_kind=ALL_SCHEMAS[rule.op][1][field]
        if rule.op in {'function_call','function_answer'} and field=='name':return list(actions.function_names.values())
        if rule.op=='function' and field=='parameters':return [pack.logic.get('syntax',{}).get('none','none')]+list(pack.vocabulary.get('types',{}))
        if rule.op=='method' and field=='method':
            from .interop import METHODS
            return list(METHODS)
        if rule.op=='color_value' and field=='value':return [v.name for v in variables.values() if v.kind=='color']
        if field_kind=='indexed':return [v.name+'[' for v in variables.values() if v.kind in {'list','dictionary','value'}]
        if rule.op.startswith('stat_') and field=='name': return stats
        if rule.op=='prompt_key' and field=='key': return list('EFQRGHABCDIJKLMNOPSTUVWXYZ')
        if field_kind=='classname': return list(pack.vocabulary.get('classes',{}))
        if field_kind=='integer': return ['1','2']
        if field_kind in pack.vocabulary: return list(pack.vocabulary[field_kind])
        if field=="property":
            from .instances import CLASSES
            target=next((o for o in objects if o and any(t.text==o for t in tokens)),None)
            props=CLASSES.get('ProximityPrompt' if rule.op=='prompt_property' else getattr(target,'class_','Part'),{})
            return [word for word,prop in pack.vocabulary.get('properties',{}).items() if prop in props]
        if field_kind=="reference":
            names=[json.dumps(n,ensure_ascii=False) if not n.isidentifier() or pack.key(n) in {pack.key(s) for s in pack.references['all']+pack.references['single']} else n for n in objects if n]
            unique=[]
            for name in names:
                try:
                    resolve(words(name),object_ids(words(name),objects,pack),{i:n for i,n in enumerate(objects) if n},pack,None,lambda *a,**kw:(_ for _ in ()).throw(ValueError()))
                    unique.append(name)
                except ValueError: pass
            names=unique+[article+' '+name for article in pack.intelligence.get('articles',[]) for name in unique]
            if objects:
                parts=[o for o in objects if getattr(o,'class_','Part')=='Part']
                if parts: names+=pack.references['all']+(pack.references['single'] if len(parts)==1 else [])
                names += [pack.render['reference'].format(index=i+1) for i in range(len(parts))]
            if rule.op in {'parent_object','find'} and field=='container': names+=['workspace','replicatedstorage','serverstorage']
            return list(dict.fromkeys(names))
        if field=="name" and rule.op=="call": return [v['name'] for v in actions.values() if not v.get('requires_player') or any(f['op'] in {*EVENTS,'action'} for f in stack)]
        if field=="name" and rule.op in {"increase","decrease","assign"}: return [v.name for v in variables.values() if rule.op=="assign" or v.kind=="number"]
        if field_kind in {"number","integer","operand","expression"}:
            wanted=wanted_kind(rule,field)
            result=[v.name for v in variables.values() if wanted is None or v.kind==wanted]
            if wanted in {None,'number'}: result+=['1','4'] if rule.op=='size' else ['0','1']
            if field_kind=="expression" and wanted in {None,'boolean'}:
                result+=list(pack.logic.get('booleans',{}))
            if field_kind=="expression" and wanted in {None,'string'}: result+=['""']
            if wanted=='material': result+=list(pack.vocabulary.get('materials',{}))
            if wanted=='key': result+=list('EFQRGHABCDIJKLMNOPSTUVWXYZ')
            from .interop import NATIVES,SPECIAL
            result += [actions.function_names.get(name,name)+'(' for name,type_ in actions.functions.items() if wanted is None or type_ in {wanted,'value'}]
            result += [name+'(' for name,signature in NATIVES.items() if wanted is None or signature[1]==wanted]
            if wanted is None:result += [name+'(' for name in sorted(SPECIAL)]
            return result
        return []

    def expression_suggestions(group,rule,field):
        nonlocal viable
        wanted=wanted_kind(rule,field)
        def parsed(group):
            # Temporarily close open parentheses when predicting the next
            # operator. This is analysis only; it never edits the user's code.
            opened=sum(w.text.count('(')-w.text.count(')') for w in group if not w.quoted)
            padded=list(group)+([Word(')'*opened)] if 0<opened<=64 else [])
            return preview(padded)
        all_phrases=list(pack.logic['comparisons'])+list(pack.logic['operators'])+list(pack.logic.get('arithmetic',{}))+['+','-','*','/','//','%','^','..']
        # Find an operator phrase crossing the caret: "health is gre" -> "greater than".
        for phrase in all_phrases:
            terms=phrase.split()
            for n in range(min(len(group),len(terms)-1)+1):
                if n and any(w.quoted or pack.key(w.text)!=pack.key(t) for w,t in zip(group[-n:],terms[:n])): continue
                remainder=" ".join(terms[n:])
                lhs=group[:-n] if n else group
                if not lhs: continue
                try:
                    left=parsed(lhs)
                except (ValueError,KeyError): continue
                op=pack.logic['operators'].get(phrase)
                comparison=pack.logic['comparisons'].get(phrase)
                if wanted in {'number','string','material'} and (comparison or op): continue
                if comparison and comparison not in {'eq','ne'} and kind(left) not in {'number','string'}: continue
                if op=="not" or op in {'and','or'} and kind(left)!='boolean': continue
                if phrase in {'+','-','*','/','//','%','^'} and kind(left)!='number': continue
                if phrase=='..' and kind(left)!='string': continue
                if pack.key(remainder).startswith(pack.key(current)):
                    from .guide import term_guide
                    guide=term_guide(phrase,0,len(phrase),pack)
                    viable=True; add(remainder,guide['description'] if guide else ('Operator pentru expresie.' if ro else 'Expression operator.'),guide_override=guide)
        needs_value=not group
        if group:
            try:
                parsed(group)
                opened=sum(w.text.count('(')-w.text.count(')') for w in group if not w.quoted)
                if opened>0 and ')'.startswith(current):
                    viable=True; add(')', 'Închide paranteza.' if ro else 'Close the parentheses.')
            except (ValueError,KeyError): needs_value=True
        for choice in choices(rule,field) if needs_value else []:
            if pack.key(choice).startswith(pack.key(current)):
                viable=True; add(choice,pack.message('action_'+rule.op),'value')

    def walk(rule,pi,ti):
        nonlocal viable
        if pi==len(rule.tokens):
            if ti==len(tokens) and not current: viable=True
            return
        pattern=rule.tokens[pi]; slot=SLOT.fullmatch(pattern)
        if not slot:
            if ti<len(tokens):
                if not tokens[ti].quoted and pack.key(tokens[ti].text)==pack.key(pattern): walk(rule,pi+1,ti+1)
            elif pack.key(pattern).startswith(pack.key(current)):
                viable=True
                if current and pack.key(pattern)==pack.key(current) and pi+1<len(rule.tokens) and not SLOT.fullmatch(rule.tokens[pi+1]):
                    add(pattern+' '+rule.tokens[pi+1],pack.message('action_'+rule.op))
                else: add(pattern,pack.message('action_'+rule.op))
            return
        field=slot[1]; field_kind=ALL_SCHEMAS[rule.op][1][field]
        options=choices(rule,field)
        if rule.op in {'function_call','function_answer'} and field=='arguments':
            from .function_calls import argument_groups
            stop=len(tokens)
            if rule.op=='function_answer':
                clause=rule.tokens[pi+1:-1]
                for at in range(ti,len(tokens)):
                    if all(not w.quoted and pack.key(w.text)==pack.key(p) for w,p in zip(tokens[at:at+len(clause)],clause)) and len(tokens)-at>=len(clause):
                        stop=at;break
            try:groups=argument_groups(tokens[ti:stop],lambda _:(_ for _ in ()).throw(ValueError()),partial=True)
            except ValueError:return
            if stop<len(tokens):walk(rule,pi+1,stop)
            else:
                expression_suggestions(groups[-1],rule,field)
                if rule.op=='function_answer' and all(groups):
                    try:
                        for group in groups:preview(group)
                    except (ValueError,KeyError):return
                    walk(rule,pi+1,len(tokens))
            return
        if field_kind=='indexed' and not any(not t.quoted and '[' in t.text for t in tokens[ti:]):
            if ti==len(tokens):
                for choice in options:
                    if pack.key(choice).startswith(pack.key(current)):viable=True;add(choice,pack.message('action_'+rule.op),'value')
            return
        if field in {'x','r'} and any(t.text==',' and not t.quoted for t in tokens[ti:]):
            group=[]; depth=0; completed=0
            for token in tokens[ti:]:
                if not token.quoted: depth+=token.text.count('(')-token.text.count(')')
                if token.text==',' and not token.quoted and depth==0:
                    try: preview(group)
                    except (ValueError,KeyError): return
                    completed+=1;group=[]
                else: group.append(token)
            if completed<=2: expression_suggestions(group,rule,field)
            return
        if ti==len(tokens):
            expected.add(field_kind)
            for choice in options:
                if pack.key(choice).startswith(pack.key(current)):
                    viable=True; add(choice,pack.message('action_'+rule.op),'value')
            if field_kind=='name' and (not current or current.isidentifier()): viable=True
        if field_kind in {'expression','indexed'}:
            expression_suggestions(tokens[ti:],rule,field)
            for stop in range(ti+1,len(tokens)+1):
                try: preview(tokens[ti:stop])
                except (ValueError,KeyError): continue
                walk(rule,pi+1,stop)
        elif field_kind in {'reference','classname'} or field_kind in pack.vocabulary:
            for choice in options:
                try: candidate=words(choice)
                except ValueError: continue
                available=tokens[ti:]
                grammar={pack.key(s) for s in pack.references['all']+pack.references['single']+[pack.render['reference'].format(index=i+1) for i in range(len(objects))]}
                compare=normalize if field_kind=='reference' and pack.key(choice) not in grammar else pack.key
                if len(available)>=len(candidate) and all(a.quoted==b.quoted and compare(a.text)==compare(b.text) for a,b in zip(available,candidate)):
                    walk(rule,pi+1,ti+len(candidate))
                elif len(available)<len(candidate) and all(a.quoted==b.quoted and compare(a.text)==compare(b.text) for a,b in zip(available,candidate)):
                    remainder=' '.join(json.dumps(w.text,ensure_ascii=False) if w.quoted else w.text for w in candidate[len(available):])
                    if pack.key(remainder).startswith(pack.key(current)):
                        viable=True; add(remainder,pack.message('action_'+rule.op),'value')
        elif ti<len(tokens):
            token=tokens[ti]
            if field_kind=='name' or field_kind=='operand' or NUMBER.fullmatch(token.text) or normalize(token.text) in variables:
                walk(rule,pi+1,ti+1)

    # No assistance inside comments or literal text. An opening quote still offers named objects.
    in_comment,open_quote,open_parens=_draft_state(prefix)
    if not in_comment and len(prefix)<=4096 and len(tokens)<=128:
        from .function_calls import answer_clause
        saving_answer=answer_clause(tokens,pack) is not None
        for rule in pack.recognition_rules:
            if saving_answer and rule.op=='function_call':continue
            if rule.op=='call':
                name_position=rule.tokens.index('{name}')
                if name_position<len(tokens):
                    action=actions.get(normalize(tokens[name_position].text))
                    if action and ('{amount}' in rule.tokens and 'parameter' not in action or action.get('requires_player') and not any(f['op'] in {*EVENTS,'action'} for f in stack)): continue
            if _allowed(rule,stack,pack):
                active_rule=rule
                walk(rule,0,0)
    diagnostics=[]
    full_symbols=_symbols(source,pack)
    end_word=next(r.pattern for r in pack.rules if r.op=='end')
    draft=source+'\n'+('\n'.join(end_word for _ in full_symbols[3]))
    try:
        compile_ir(draft,pack=pack,limits=limits)
    except NirvanaError as error:
        d=error.diagnostic
        offsets=[0]
        for line in source.splitlines(keepends=True): offsets.append(offsets[-1]+len(line))
        offset=offsets[min(max(0,d.line-1),len(offsets)-1)]
        text=d.source
        error_start=offset; error_end=min(len(source),offset+len(text))
        fixes=[]
        if d.start is not None:
            error_start=offset+d.start; error_end=offset+d.end
        for edit in d.corrections:
            if d.code=='syntax' and viable and offset==line_start and cursor>=line_end: continue
            replacement=text[:edit['start']]+edit['insert_text']+text[edit['end']:]
            matched=_instruction(replacement,pack)
            command=pack.commands.get(matched[0].op) if matched else None
            guide=command.guide(matched[0],pack.key) if command else None
            fix=Completion(edit['label'],edit['insert_text'],offset+edit['start'],offset+edit['end'],'correction',d.message,guide)
            fixes.append(asdict(fix))
            if offset==line_start: suggestions[(fix.start,fix.end,fix.insert_text)]=fix
        quoted=re.search(r"(?<!\w)'([^']+)'",d.message)
        bad=quoted[1] if quoted else None
        error_variables,error_objects,error_actions,error_stack=_symbols(source[:offset],pack)
        pool=[v.name for v in error_variables.values()] if d.code=='unknown_variable' else [v['name'] for v in error_actions.values()] if d.code=='unknown_action' else [n for n in error_objects if n] if d.code=='unknown_reference' else list(pack.vocabulary.get('classes',{})) if d.code=='instance_class' else list(pack.vocabulary.get('properties',{})) if d.code=='property_name' else stats if d.code=='stat_unknown' else []
        if bad:
            found=(d.start,d.end) if d.start is not None else _variable_span(text,bad,pack) if d.code=='unknown_variable' else None
            if found is None and pool and d.code!='unknown_variable':
                match=re.search(r'(?<!\w)'+re.escape(bad)+r'(?!\w)',text)
                if match:found=match.span()
            if found is not None:
                error_start=offset+found[0]; error_end=offset+found[1]
                for correction in difflib.get_close_matches(bad,pool,n=3,cutoff=0.6):
                    explanation=(f'Ai vrut să scrii {correction}?' if ro else f'Did you mean {correction}?')
                    fix=Completion(correction,correction,error_start,error_end,'correction',explanation)
                    fixes.append(asdict(fix))
                    if error_start<=cursor<=line_end and offset==line_start: suggestions[(error_start,error_end,correction)]=fix
        if d.code=='syntax' and not d.corrections and not viable:
            verb=re.match(r'\s*(\S+)',text)
            if verb:
                pool=list(dict.fromkeys(r.tokens[0] for r in pack.recognition_rules if _allowed(r,stack,pack)))
                corrections=[] if pack.key(verb[1]) in map(pack.key,pool) else difflib.get_close_matches(verb[1],pool,n=2,cutoff=0.65)
                for correction in corrections:
                    error_start=offset+verb.start(1); error_end=offset+verb.end(1)
                    fix=Completion(correction,correction,error_start,error_end,'correction',pack.message('suggestion',text=correction))
                    fixes.append(asdict(fix))
                    if offset==line_start: suggestions[(error_start,error_end,correction)]=fix
        can_close=False
        if offset==line_start and cursor>=line_end and 0<open_parens<=64 and not open_quote:
            for addition in [')'*open_parens,'0'+')'*open_parens]:
                candidate=source[:cursor]+addition+source[cursor:]+'\n'+('\n'.join(end_word for _ in full_symbols[3]))
                try:
                    compile_ir(candidate,pack=pack,limits=limits)
                    can_close=True
                    break
                except NirvanaError:
                    pass
        incomplete=d.code in {'syntax','condition','expression','missing_argument','partial_statement','function_call_name','function_call_inputs','function_call_separators','function_answer_name','function_answer_syntax'} and offset==line_start and (viable or open_quote or can_close) and cursor>=line_end
        diagnostics.append(dict(code=d.code,severity='hint' if incomplete else 'error',message=d.message,start=error_start,end=error_end,corrections=fixes))
    if full_symbols[3] and not any(d['severity']=='error' for d in diagnostics):
        diagnostics.append(dict(code='unfinished',severity='hint',message=(f'Adaugă {end_word} pentru a închide blocul.' if ro else f'Add {end_word} to close the block.'),start=len(source),end=len(source),corrections=[]))
    guide=None
    # Prefer the actual parsed form; otherwise use its recognized leading words.
    line_text=source[line_start:line_end]
    full=_instruction(line_text,pack)
    candidates=[full[0]] if full else []
    if not candidates:
        try: typed=words(prefix)
        except ValueError: typed=[]
        scored=[]
        for rule in pack.recognition_rules:
            score=0
            for index,token in enumerate(rule.tokens):
                if index>=len(typed): break
                if SLOT.fullmatch(token): score+=1
                elif not typed[index].quoted and pack.key(token)==pack.key(typed[index].text): score+=2
                elif index==len(typed)-1 and not typed[index].quoted and pack.key(token).startswith(pack.key(typed[index].text)):
                    score+=1;break
                else: break
            if score: scored.append((score,rule))
        candidates=[r for _,r in sorted(scored,key=lambda item:-item[0])]
    if candidates and not in_comment:
        command=pack.commands.get(candidates[0].op)
        if command: guide=command.guide(candidates[0],pack.key)
    if not in_comment and candidates and candidates[0].op in {'remember','assign','show','if','elseif','while','repeat','increase','decrease','wait','call','damage','heal','position','size','rgb','count','property'}:
        try: quoted_word=any(w.quoted and w.start<=cursor-line_start<w.end for w in words(line_text))
        except ValueError: quoted_word=open_quote
        if not quoted_word:
            from .guide import term_guide
            guide=term_guide(source,cursor,selection_end,pack) or guide
    exact_command_word=any(pack.key(current)==pack.key(r.tokens[0]) for r in pack.recognition_rules)
    if not tokens and (not current or not exact_command_word):
        grouped={}
        for suggestion in suggestions.values():
            operation=(suggestion.guide or {}).get('semantic_id',suggestion.label)
            primary=(suggestion.guide or {}).get('phrase','').split(' ')[0]
            if operation not in grouped or suggestion.label==primary: grouped[operation]=suggestion
        suggestions={i:v for i,v in enumerate(grouped.values())}
    from .contextual import context_diagnostics
    if not any(d['severity']=='error' for d in diagnostics):
        diagnostics.extend(context_diagnostics(source,pack,limits))
    ranked=sorted(suggestions.values(),key=lambda c:(c.kind!='correction',c.label!=current,c.kind!='value',(c.guide or {}).get('semantic_id')!='object.create',c.label))
    return dict(completions=[asdict(c) for c in ranked[:40]],diagnostics=diagnostics,language=language,
                guide=guide, symbols=dict(variables=[dict(name=v.name,kind=v.kind) for v in variables.values()],objects=[n for n in objects if n],actions=[v['name'] for v in actions.values()]),cursor=cursor)
