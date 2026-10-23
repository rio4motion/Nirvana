"""Bounded function-header grammar shared by validation and editor symbols.

Language words remain in packs. No global word replacement or expression
interpretation takes place here; identifiers retain their exact spelling.
"""
from .diagnostics import Diagnostic, NirvanaError
from .parser import Word, match_rule, words


def diagnostic(pack, instruction, code, tokens=(), example=None, **values):
    template=pack.intelligence.get('messages',{}).get(code)
    message=template.format(**values) if template else pack.message('function_signature')
    start=tokens[0].start if tokens else len(instruction.source.rstrip())
    end=tokens[-1].end if tokens else start
    example_template=pack.intelligence.get('messages',{}).get('function_example')
    hint=(example_template.format(example=example) if example_template else pack.message('suggestion',text=example)) if example else ''
    return Diagnostic(code,instruction.line,instruction.source,message,suggestion=hint,start=start,end=end)


def parameters(instruction, pack):
    """Return (type, name-token) pairs, without allocating compiler symbols."""
    a=instruction.values
    tokens=a.get('parameters',())
    if not tokens: return ()
    natural=a.get('natural',False)
    syntax=pack.intelligence.get('function_syntax',{})
    articles=set(map(pack.key,syntax.get('articles',()))) if natural else set()
    called=set(map(pack.key,syntax.get('called',()))) if natural else set()
    connector=pack.key(syntax.get('and','')) if natural else None
    types={pack.key(word):kind for word,kind in pack.vocabulary.get('types',{}).items()}
    none=pack.logic.get('syntax',{}).get('none','none')
    if len(tokens)==1 and pack.key(tokens[0].text)==pack.key(none) and (not natural or not tokens[0].quoted): return ()
    result=[]; index=0

    def fail(code, group=(), **values):
        example=pack.commands['function'].examples[0].splitlines()[0] if 'function' in pack.commands else None
        if code=='function_parameter_name':
            # This is an example name, never an automatic source edit.
            at=group[-1].end
            example=instruction.source[:at]+' inputValue'+instruction.source[at:]
            group=(Word('',False,at,at),)
        raise NirvanaError(diagnostic(pack,instruction,code,group,example,**values))

    while index<len(tokens):
        if len(result)>=16: fail('function_parameter_limit',tokens[index:])
        if natural and not tokens[index].quoted and pack.key(tokens[index].text) in articles:
            index+=1
        if index==len(tokens): fail('function_parameter_type',tokens[-1:])
        type_token=tokens[index]; type_=types.get(pack.key(type_token.text)) if not type_token.quoted else None
        if not type_token.quoted and (type_token.text==',' or natural and pack.key(type_token.text)==connector):
            fail('function_parameter_format',(type_token,))
        if type_ is None or type_=='nil': fail('function_parameter_type',(type_token,))
        index+=1
        if natural:
            if index==len(tokens): fail('function_parameter_called',(type_token,))
            marker=tokens[index]
            if marker.quoted or pack.key(marker.text) not in called: fail('function_parameter_called',(marker,))
            index+=1
        else: marker=type_token
        if index==len(tokens) or not tokens[index].quoted and tokens[index].text==',':
            fail('function_parameter_name',(marker,),type=type_token.text)
        name=tokens[index]
        if name.quoted: fail('function_parameter_format',(name,))
        result.append((type_,name));index+=1
        if index==len(tokens): break
        separator=tokens[index]
        if not separator.quoted and separator.text==',':
            index+=1
            if natural and index<len(tokens) and not tokens[index].quoted and pack.key(tokens[index].text)==connector:
                index+=1
        elif natural and not separator.quoted and pack.key(separator.text)==connector:
            index+=1
        else: fail('function_parameter_format',(separator,))
        if index==len(tokens): fail('function_parameter_format',(separator,))
    return tuple(result)


def return_type_guidance(tokens, pack, line_no, line):
    """Recognize a result-clause prefix with a missing/invalid final type.

    Probe the registered templates using one known type. The probe only makes
    a diagnostic; it never accepts a repaired declaration or guesses a type.
    """
    from .parser import Instruction
    types=pack.vocabulary.get('types',{})
    if not types: return None
    sample=Word(next(iter(types)))
    for rule in pack.recognition_rules:
        if rule.op!='function' or rule.tokens[-1]!='{type}': continue
        for width in range(min(2,len(tokens))+1):
            prefix=tokens[:-width] if width else tokens
            candidates=match_rule(rule,[*prefix,sample],pack)
            if candidates:
                # A keyword may be an input name ("text called returns").
                # Only diagnose a result clause after a complete input list.
                try:
                    parameters(Instruction('function',candidates[0],line_no,line),pack)
                except NirvanaError:
                    continue
                # A fully valid header is handled by normal recognition.
                if match_rule(rule,tokens,pack): return None
                span=tokens[len(prefix):]
                return diagnostic(pack,Instruction('function',{},line_no,line),'function_return_type',span)
    return None
