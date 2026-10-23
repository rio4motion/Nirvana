"""Statement-call grammar and diagnostics; expressions keep the existing parser."""
import difflib
import json
from . import ir
from .diagnostics import Diagnostic, NirvanaError
from .language_pack import normalize
from .parser import Instruction, Word, words, recognized, coalesce_commas
from .values import kind


def type_name(pack, kind_):
    return next((word for word,value in pack.vocabulary.get('types',{}).items() if value==kind_),kind_)


def error(pack,instruction,code,tokens=(),**values):
    template=pack.intelligence.get('messages',{}).get(code)
    message=template.format(**values) if template else pack.message('expression')
    source_tokens=words(instruction.source)
    at=source_tokens[-1].end if source_tokens else len(instruction.source)
    return Diagnostic(code,instruction.line,instruction.source,message,
                      start=tokens[0].start if tokens else at,end=tokens[-1].end if tokens else at)


def fail(pack,instruction,code,tokens=(),**values):
    raise NirvanaError(error(pack,instruction,code,tokens,**values))


def name_token(instruction,pack):
    tokens=words(instruction.source)
    rule=next(r for r in pack.rules if r.op==instruction.op and '{name}' in r.tokens)
    return coalesce_commas(tokens[rule.tokens.index('{name}'):])[0]


def answer_clause(tokens,pack):
    """Locate only this pack's capture clause, outside nested/quoted values.

    Short Boolean expressions such as true and save stay ordinary inputs. Three
    literal clause words are required before an incomplete suffix is diagnosed.
    Shared with editor predictions; this does not parse input expressions.
    """
    rule=next((r for r in pack.rules if r.op=='function_answer'),None)
    if rule is None:return None
    position=rule.tokens.index('{name}')
    prefix=rule.tokens[:position];clause=rule.tokens[position+1:-1]
    if len(tokens)<position or any(w.quoted or pack.key(w.text)!=pack.key(p) for w,p in zip(tokens,prefix)):return None
    depth=0;boundaries=[]
    for index,token in enumerate(tokens):
        if not token.quoted:
            if depth==0 and len(tokens)-index>=3 and all(not w.quoted and pack.key(w.text)==pack.key(p) for w,p in zip(tokens[index:index+3],clause[:3])):
                boundaries.append(index)
            depth+=sum(token.text.count(c) for c in '([{')-sum(token.text.count(c) for c in ')]}')
    return (rule,position,clause,tuple(boundaries)) if boundaries else None


def answer_guidance(tokens,pack,line_no,line):
    located=answer_clause(tokens,pack)
    if located is None:return None
    rule,position,clause,boundaries=located
    i=Instruction('function_answer',{},line_no,line);cut=boundaries[0]
    if cut==position:return error(pack,i,'function_call_name')
    if len(boundaries)>1:return error(pack,i,'function_answer_syntax')
    if len(tokens)<cut+len(clause) or any(w.quoted or pack.key(w.text)!=pack.key(p) for w,p in zip(tokens[cut:cut+len(clause)],clause)):
        return error(pack,i,'function_answer_syntax')
    rest=tokens[cut+len(clause):]
    if not rest:return error(pack,i,'function_answer_name')
    if len(rest)!=1:return error(pack,i,'function_answer_syntax')
    input_rule=next((r for r in pack.recognition_rules if r.op=='function_answer' and '{arguments}' in r.tokens),None)
    if input_rule and cut==position+2 and not tokens[position+1].quoted and pack.key(tokens[position+1].text)==pack.key(input_rule.tokens[position+1]):
        # Mark the insertion immediately after with/cu, before the answer clause.
        at=tokens[position+1].end
        d=error(pack,i,'function_call_inputs')
        return Diagnostic(d.code,d.line,d.source,d.message,start=at,end=at)
    return None


def argument_groups(tokens,invalid,partial=False):
    """Split only top-level commas; never split quoted text or nested values."""
    if not tokens:return ((),) if partial else ()
    groups=[];group=[];stack=[]
    pairs={')':'(',']':'[','}':'{'}
    for token in tokens:
        if not token.quoted and token.text==',' and not stack:
            if not group:invalid((token,))
            groups.append(tuple(group));group=[]
            continue
        if not token.quoted:
            for char in token.text:
                if char in '([{':
                    stack.append(char)
                    if len(stack)>64:invalid((token,))
                elif char in ')]}':
                    if not stack or stack.pop()!=pairs[char]:invalid((token,))
        group.append(token)
    if not partial and (stack or not group):invalid(tokens[-1:])
    groups.append(tuple(group))
    return tuple(groups)


def arity(v,instruction,function,groups):
    expected,actual=len(function.parameters),len(groups)
    if not expected:
        fail(v.pack,instruction,'function_call_unneeded',groups[0] if groups else (),name=function.name)
    if actual<expected:
        missing=', '.join(f'{p.name} ({type_name(v.pack,p.kind)})' for p in function.parameters[actual:])
        fail(v.pack,instruction,'function_call_missing',name=function.name,expected=expected,actual=actual,parameters=missing)
    fail(v.pack,instruction,'function_call_extra',groups[expected],name=function.name,expected=expected,actual=actual)


def unknown(v,instruction,arguments):
    token=name_token(instruction,v.pack)
    d=error(v.pack,instruction,'function_call_unknown',(token,),name=instruction.values['name'])
    choices=[f for f in v.functions.values() if (instruction.op!='function_answer' or f.kind!='nil') and len(f.parameters)==len(arguments) and
             all(p.kind=='value' or kind(a) in {'value',p.kind} for a,p in zip(arguments,f.parameters))]
    by_key={normalize(f.name):f for f in choices}
    close=difflib.get_close_matches(normalize(instruction.values['name']),list(by_key),n=1,cutoff=0.65)
    if close:
        candidate=by_key[close[0]].name
        insertion=json.dumps(candidate,ensure_ascii=False) if token.quoted else candidate
        replacement=instruction.source[:token.start]+insertion+instruction.source[token.end:]
        matches=recognized(words(replacement),v.pack)
        # An unbracketed list expression owns commas too. A correction must
        # compile with the original full input expression, not a guessed split.
        try:
            checked=v.value((Word(candidate+'('),*instruction.values.get('arguments',()),Word(')')),instruction)
            valid=isinstance(checked,ir.Invoke)
        except NirvanaError:valid=False
        if valid and len(matches)==1 and matches[0][0].op==instruction.op and matches[0][1].get('name')==candidate:
            template=v.pack.intelligence.get('messages',{}).get('function_call_suggestion')
            hint=template.format(name=candidate) if template else v.pack.message('suggestion',text=replacement)
            d=Diagnostic(d.code,d.line,d.source,d.message,suggestion=hint,start=d.start,end=d.end,
                         corrections=({'start':token.start,'end':token.end,'insert_text':insertion,'label':candidate},))
    raise NirvanaError(d)


def invoke(v,instruction):
    a=instruction.values
    if '_compact' in a:
        value=v.value(a['_compact'],instruction)
        if not isinstance(value,ir.Invoke):fail(v.pack,instruction,'function_call_syntax',a['_compact'])
        return value
    token=name_token(instruction,v.pack)
    if not a['name'].isidentifier() or len(a['name'])>64:
        fail(v.pack,instruction,'function_call_name',(token,))
    tokens=a.get('arguments',())
    groups=argument_groups(tokens,lambda span:fail(v.pack,instruction,'function_call_separators',span))
    def arguments():
        # Only used to localize a rejected call. Acceptance always goes through
        # one complete call expression, including its aggregate token/depth caps.
        return tuple(v.value(group,instruction) for group in groups)
    expression=(Word(a['name']+'('),*tokens,Word(')'))
    try:value=v.value(expression,instruction)
    except NirvanaError as e:
        if e.diagnostic.code=='function_signature':
            fail(v.pack,instruction,'function_call_limit',tokens)
        if e.diagnostic.code in {'expression','condition'}:
            fail(v.pack,instruction,'function_call_separators',tokens)
        if e.diagnostic.code in {'function_unknown','function_arguments','type_mismatch'}:
            v.invoke(a['name'],arguments(),instruction,call_groups=groups)
            # A different interpretation of a comma must never repair the call.
            fail(v.pack,instruction,'function_call_separators',tokens)
        raise
    if not isinstance(value,ir.Invoke):unknown(v,instruction,arguments())
    return value


def guidance(tokens,pack,line_no,line):
    for rule in pack.rules:
        if rule.op!='function_call' or rule.tokens[-1]!='{name}':continue
        prefix=rule.tokens[:-1]
        if len(tokens)<len(prefix) or any(w.quoted or pack.key(w.text)!=pack.key(p) for w,p in zip(tokens,prefix)):continue
        instruction=Instruction('function_call',{},line_no,line)
        if len(tokens)==len(prefix):return error(pack,instruction,'function_call_name')
        input_rule=next((r for r in pack.rules if r.op=='function_call' and r.tokens[-1]=='{arguments}'),None)
        if input_rule and len(tokens)==len(prefix)+2 and not tokens[-1].quoted and pack.key(tokens[-1].text)==pack.key(input_rule.tokens[-2]):
            return error(pack,instruction,'function_call_inputs')
        return error(pack,instruction,'function_call_syntax',tokens[len(prefix):])
    return None
