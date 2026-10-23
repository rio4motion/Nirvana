"""Generic template matcher; human-language grammar lives entirely in packs."""
import difflib
import json
import re
from dataclasses import dataclass, field
from .diagnostics import Diagnostic, NirvanaError
from .language_pack import INTEGER, NUMBER, ALL_SCHEMAS as SCHEMAS, SLOT, LanguagePack, normalize
from .m2_pack import OPENERS, EVENTS

TOKEN = re.compile(r'"(?:[^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*"|,|[^\s",#]+')


@dataclass(frozen=True)
class Word:
    text: str
    quoted: bool = False
    start: int = field(default=0,compare=False)
    end: int = field(default=0,compare=False)
    original: str | None = field(default=None,compare=False)


@dataclass(frozen=True)
class Instruction:
    op: str
    values: dict
    line: int
    source: str


@dataclass(frozen=True)
class Block:
    instruction: Instruction
    body: tuple
    alternative: tuple = ()


def words(line):
    result = []
    pos = 0
    while pos < len(line):
        if line[pos].isspace():
            pos += 1
            continue
        if line[pos] == "#":
            break
        match = TOKEN.match(line, pos)
        if not match:
            raise ValueError("Malformed quoted name.")
        token = match[0]
        quoted = token.startswith('"')
        result.append(Word(json.loads(token) if quoted else token, quoted, pos, match.end()))
        pos = match.end()
    # A sentence terminator is optional; decimal points inside numbers remain.
    if result and not result[-1].quoted:
        last=result[-1]
        if last.text.endswith(';') or last.text.endswith('.') and not last.text.endswith('..') and not NUMBER.fullmatch(last.text):
            result[-1]=Word(last.text[:-1],False,last.start,last.end-1,last.text)
            if not result[-1].text: result.pop()
    return result


def coalesce_commas(tokens):
    """Keep previously valid unquoted object names such as box,blue intact."""
    result=[]
    for token in tokens:
        if result and not token.quoted and not result[-1].quoted and result[-1].end==token.start and (token.text==',' or result[-1].text.endswith(',')):
            prior=result.pop()
            result.append(Word(prior.text+token.text,False,prior.start,token.end,
                               prior.text+(token.original or token.text) if token.original else None))
        else: result.append(token)
    return result


def match_rule(rule, tokens, pack):
    matches = []

    def walk(pi, ti, values):
        if pi == len(rule.tokens):
            if ti == len(tokens):
                matches.append(values)
            return
        if ti == len(tokens):
            return
        pattern = rule.tokens[pi]
        slot = SLOT.fullmatch(pattern)
        if not slot:
            if not tokens[ti].quoted and pack.key(tokens[ti].text) == pack.key(pattern):
                walk(pi + 1, ti + 1, values)
            return
        field = slot[1]
        kind = SCHEMAS[rule.op][1][field]
        # Commas make the boundaries of three expression axes unambiguous.
        # The original whitespace-separated coordinates keep their old meaning.
        axes=('x','y','z') if field=='x' else ('r','g','b') if field=='r' else ()
        if axes and rule.tokens[pi:pi+3]==tuple('{'+a+'}' for a in axes):
            remaining=tokens[ti:]; depth=0; separators=[]
            for index,token in enumerate(remaining):
                if not token.quoted:
                    depth+=token.text.count('(')-token.text.count(')')
                    if token.text==',' and depth==0: separators.append(index)
            if separators:
                if len(separators)!=2: return
                a,b=separators
                groups=(remaining[:a],remaining[a+1:b],remaining[b+1:])
                if any(not group for group in groups): return
                converted={}
                for axis,group in zip(axes,groups):
                    literal=len(group)==1 and not group[0].quoted and NUMBER.fullmatch(group[0].text)
                    if not literal and not pack.logic: return
                    converted[axis]=float(group[0].text) if literal else tuple(group)
                walk(pi+3,len(tokens),{**values,**converted})
                return
        if kind in pack.vocabulary:
            if rule.op=='function' and rule.defaults.get('natural') and kind=='types':
                articles=pack.intelligence.get('function_syntax',{}).get('articles',[])
                if not tokens[ti].quoted and pack.key(tokens[ti].text) in map(pack.key,articles):
                    ti+=1
                    if ti==len(tokens): return
            for word, value in pack.vocabulary[kind].items():
                terms = word.split()
                group = tokens[ti:ti + len(terms)]
                if len(group) == len(terms) and all(not t.quoted and pack.key(t.text) == pack.key(w) for t, w in zip(group, terms)):
                    walk(pi + 1, ti + len(terms), {**values, field: tuple(value) if kind == "colors" else value})
        elif kind in {"integer", "number"}:
            pattern = INTEGER if kind == "integer" else NUMBER
            if not tokens[ti].quoted and pattern.fullmatch(tokens[ti].text):
                value = int(tokens[ti].text) if kind == "integer" else float(tokens[ti].text)
                walk(pi + 1, ti + 1, {**values, field: value})
            elif kind == "number" and pack.logic and not tokens[ti].quoted:
                walk(pi + 1, ti + 1, {**values, field: (tokens[ti],)})
        elif kind == "name":
            token=coalesce_commas(tokens[ti:])[0]
            consumed=next((n+1 for n,w in enumerate(tokens[ti:]) if w.end==token.end),1)
            text=token.original or token.text if rule.op in {'create','name'} and field=='name' else token.text
            if rule.op in {'assign','increase','decrease'} and ('[' in text or ']' in text): return
            walk(pi + 1, ti + consumed, {**values, field: text})
        elif kind == "operand":
            walk(pi + 1, ti + 1, {**values, field: (tokens[ti],)})
        else:
            for end in range(ti + 1, len(tokens) + 1):
                group = tokens[ti:end]
                if kind=='indexed' and (group[0].quoted or '[' not in group[0].text): continue
                if kind == "reference" and any(t.quoted for t in group) and (len(group) != 1 or not group[0].quoted):
                    article_name=len(group)==2 and not group[0].quoted and pack.key(group[0].text) in map(pack.key,pack.intelligence.get('articles',[])) and group[1].quoted
                    if not article_name:continue
                walk(pi + 1, end, {**values, field: tuple(coalesce_commas(group) if kind=='reference' else group)})

    defaults = {key:(Word(str(value)),) if SCHEMAS[rule.op][1][key]=="expression" else value for key,value in rule.defaults.items()}
    walk(0, 0, defaults)
    return matches


def recognized(tokens,pack):
    """Collapse overlapping forms only when operation AND arguments agree."""
    matches=[]
    for rule in pack.recognition_rules or pack.rules:
        for values in match_rule(rule,tokens,pack):
            if not any(rule.op==old.op and values==args for old,args in matches):
                matches.append((rule,values))
    # An explicit collection-removal sentence outranks the legacy broad
    # destroy-reference synonym. Quoted object names still match only destroy.
    if any(rule.op=='remove' for rule,_ in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='destroy']
    if any(rule.op=='rgb' for rule,_ in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='color_value']
    if any(rule.op=='color' for rule,_ in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='color_value' and not (rule.op=='property' and pack.vocabulary.get('properties',{}).get(pack.key(args.get('property','')))=='Color')]
        colors=[(rule,args) for rule,args in matches if rule.op=='color']
        specificity=max(sum(not SLOT.fullmatch(t) for t in rule.tokens) for rule,_ in colors)
        matches=[(rule,args) for rule,args in matches if rule.op!='color' or sum(not SLOT.fullmatch(t) for t in rule.tokens)==specificity]
    stored_colors=[rule for rule,_ in matches if rule.op=='color_value']
    if stored_colors:
        specificity=max(sum(not SLOT.fullmatch(t) for t in rule.tokens) for rule in stored_colors)
        matches=[(rule,args) for rule,args in matches if rule.op!='color_value' or sum(not SLOT.fullmatch(t) for t in rule.tokens)==specificity]
    if any(rule.op=='property' for rule,_ in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='material_value']
    # A complete result clause outranks the no-result form's open parameter
    # slot. Parameter grammar subsequently checks every word in that slot.
    if any(rule.op=='function' and 'type' in args for rule,args in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='function' or 'type' in args]
    # The exact answer clause belongs to the capture sentence, rather than to
    # the older call's open-ended input slot. Boolean and remains an operator.
    if any(rule.op=='function_answer' for rule,_ in matches):
        matches=[(rule,args) for rule,args in matches if rule.op!='function_call']
    if not matches and tokens:
        # Only a call-shaped line is considered; the shared expression parser
        # must still prove that its complete result is one user-function Invoke.
        call_rule=next((r for r in pack.rules if r.op=='function_call' and '{arguments}' not in r.tokens),None)
        if call_rule and not tokens[0].quoted:
            first=tokens[0].text
            name=first.split('(',1)[0]
            if name.isidentifier() and ('(' in first or len(tokens)>1 and not tokens[1].quoted and tokens[1].text.startswith('(')):
                matches=[(call_rule,{'name':name,'_compact':tuple(tokens)})]
    return matches


def duplicate_meaning(tokens,pack,line_no,line):
    for command in pack.commands.values():
        for first in command.prefixes:
            a=first.split()
            if len(tokens)<=len(a) or any(w.quoted or pack.key(w.text)!=pack.key(t) for w,t in zip(tokens,a)): continue
            for second in command.prefixes:
                b=second.split(); rest=tokens[len(a):]
                if len(rest)<=len(b) or any(w.quoted or pack.key(w.text)!=pack.key(t) for w,t in zip(rest,b)): continue
                left=recognized(tokens[len(a):],pack)
                right=recognized(tokens[:len(a)]+tokens[len(a)+len(b):],pack)
                if len(left)==len(right)==1 and left[0][0].op==right[0][0].op==command.operation and left[0][1]==right[0][1]:
                    end=tokens[len(a)+len(b)].start
                    edits=({'start':tokens[0].start,'end':rest[0].start,'insert_text':'','label':second},
                           {'start':rest[0].start,'end':end,'insert_text':'','label':first})
                    message=pack.intelligence['messages']['duplicate_meaning'].format(first=first,second=second)
                    return Diagnostic('duplicate_meaning',line_no,line,message,start=tokens[0].start,end=end,corrections=edits)


def coordinate_guidance(tokens, pack, line_no, line):
    """Suggest explicit boundaries, never accept an inferred coordinate split.

    Try the actual command prefix with harmless placeholder axes. This keeps
    numbered/quoted references and operation-scoped synonyms out of the error
    span. Candidate edits only insert commas; source expressions stay intact.
    """
    if not pack.logic:
        return None
    from .ir import Variable
    from .values import parse_value, kind

    def invalid(*args, **kwargs):
        raise ValueError("Not a complete numeric expression")

    for rule in pack.recognition_rules or pack.rules:
        axes = ('r', 'g', 'b') if rule.op == 'rgb' else ('x', 'y', 'z')
        if rule.tokens[-3:] != tuple('{' + axis + '}' for axis in axes):
            continue
        for cut in range(1, len(tokens) - 2):
            if not match_rule(rule, [*tokens[:cut], Word('0'), Word('0'), Word('0')], pack):
                continue
            group = tokens[cut:]
            if any(t.text == ',' and not t.quoted for t in group):
                continue
            # Three complete single-token axes already have explicit boundaries.
            # This preserves literal, variable and compact expression coordinates.
            cache = {}

            def numeric(a, b):
                if (a, b) not in cache:
                    try:
                        value = parse_value(group[a:b], pack, lambda name: Variable('candidate', name), invalid)
                        cache[a, b] = kind(value) == 'number'
                    except (ValueError, RecursionError):
                        cache[a, b] = False
                return cache[a, b]

            if len(group) == 3 and all(numeric(i, i + 1) for i in range(3)):
                continue
            edits = []
            for a in range(1, len(group) - 1):
                if not numeric(0, a):
                    continue
                for b in range(a + 1, len(group)):
                    if not numeric(a, b) or not numeric(b, len(group)):
                        continue
                    start, end = group[0].start, group[-1].end
                    commas = (group[a - 1].end, group[b - 1].end)
                    replacement = line[start:commas[0]] + ',' + line[commas[0]:commas[1]] + ',' + line[commas[1]:end]
                    edits.append(dict(start=start, end=end, insert_text=replacement, label=replacement))
                    if len(edits) == 3:
                        break
                if len(edits) == 3:
                    break
            if not edits:
                continue
            example = line[:edits[0]['start']] + edits[0]['insert_text'] + line[edits[0]['end']:]
            return Diagnostic('coordinate_expressions', line_no, line,
                              pack.diagnostics.get('coordinate_expressions', pack.message('ambiguous_syntax')),
                              suggestion=pack.message('suggestion', text=example),
                              start=group[0].start, end=group[-1].end, corrections=tuple(edits))


def grammar_guidance(tokens,pack,line_no,line):
    if not pack.commands or not tokens: return None
    best=0; expected=set()
    for rule in pack.recognition_rules:
        ti=0
        for pattern in rule.tokens:
            if ti>=len(tokens):
                if ti>best: best=ti; expected=set()
                if ti==best: expected.add(pattern)
                break
            if SLOT.fullmatch(pattern):
                field=SLOT.fullmatch(pattern)[1]
                kind=SCHEMAS[rule.op][1][field]
                if kind=='integer' and (tokens[ti].quoted or not INTEGER.fullmatch(tokens[ti].text)): break
                ti+=1
            elif not tokens[ti].quoted and pack.key(tokens[ti].text)==pack.key(pattern): ti+=1
            else:
                if ti>best: best=ti; expected=set()
                if ti==best: expected.add(pattern)
                break
    if not best or not expected: return None
    labels=[]
    for term in sorted(expected)[:8]:
        slot=SLOT.fullmatch(term)
        label=next((command.argument_labels[slot[1]] for command in pack.commands.values() if slot[1] in command.argument_labels),slot[1]) if slot else term
        labels.append(label)
    prefix=line[:tokens[best-1].end].strip()
    messages=pack.intelligence['messages']
    if best==len(tokens):
        return Diagnostic('partial_statement',line_no,line,messages['partial_expected'].format(prefix=prefix,expected=', '.join(labels)),start=tokens[-1].end,end=tokens[-1].end)
    if all(not SLOT.fullmatch(term) for term in expected):
        bad=tokens[best]
        fixes=tuple(dict(start=bad.start,end=bad.end,insert_text=label,label=label) for label in labels)
        return Diagnostic('syntax',line_no,line,messages['unknown_word'].format(prefix=prefix,word=bad.text,expected=', '.join(labels)),start=bad.start,end=bad.end,corrections=fixes)


def parse(source: str, pack: LanguagePack) -> tuple[Instruction, ...]:
    instructions = []
    for line_no, line in enumerate(source.splitlines(), 1):
        try:
            if len(line) > 4096:
                raise ValueError("Line too long.")
            tokens = words(line)
            if len(tokens) > 128 or any(len(w.text) > 1000 for w in tokens):
                raise ValueError("Instruction too long.")
        except (ValueError, RecursionError):
            tokens = None
        if tokens == []:
            continue
        matches = []
        if tokens is not None:
            from .function_calls import answer_guidance
            answer_error=answer_guidance(tokens,pack,line_no,line)
            if answer_error: raise NirvanaError(answer_error)
            matches=[Instruction(rule.op,values,line_no,line) for rule,values in recognized(tokens,pack)]
            if not matches or all(m.op=='function' and m.values.get('procedure') for m in matches):
                from .function_syntax import return_type_guidance
                guidance=return_type_guidance(tokens,pack,line_no,line)
                if guidance: raise NirvanaError(guidance)
            # Valid registered forms stay authoritative. On failure, give the
            # coordinate error before generic guidance, which cannot infer the
            # width of a numbered object reference.
            if not matches:
                from .function_calls import guidance
                call_error=guidance(tokens,pack,line_no,line)
                if call_error: raise NirvanaError(call_error)
                coordinates = coordinate_guidance(tokens, pack, line_no, line)
                if coordinates:
                    raise NirvanaError(coordinates)
        if len(matches) == 1:
            instructions.append(matches[0])
            continue
        if len(matches) > 1:
            raise NirvanaError(Diagnostic("ambiguous_syntax", line_no, line, pack.message("ambiguous_syntax")))
        if tokens:
            duplicate=duplicate_meaning(tokens,pack,line_no,line)
            if duplicate: raise NirvanaError(duplicate)
        if pack.logic and tokens and len(tokens)<128:
            for rule in pack.recognition_rules:
                last=SLOT.fullmatch(rule.tokens[-1])
                if last and match_rule(rule,[*tokens,Word("0")],pack):
                    field=last[1]; field_kind=SCHEMAS[rule.op][1][field]
                    expected="condition" if field=="condition" else "number" if field_kind in {"number","integer","operand"} or rule.op in {"increase","decrease","repeat","wait","damage","heal","call"} else field_kind if field_kind in {"reference","name"} else "value"
                    raise NirvanaError(Diagnostic("missing_argument",line_no,line,pack.message("missing_argument",prefix=line.strip(),expected=pack.message("expected_"+expected))))
        samples = []
        examples = dict(name="house", reference="house", count="5", color=next(iter(pack.vocabulary["colors"])), container=next(iter(pack.vocabulary["containers"])), x="4", y="4", z="4", r="255", g="0", b="0", condition="score is above 0", value="0", amount="10", seconds="2", parameter="amount", start="1", stop="5", property=next(iter(pack.vocabulary.get("properties", {"transparency":0}))), **{"class":"Folder", "alias":"found"})
        if pack.logic and tokens:
            first = pack.key(tokens[0].text)
            for rule in pack.recognition_rules:
                if first == pack.key(rule.tokens[0]) and rule.op in {*EVENTS, "if"}:
                    key = "unsupported_event" if rule.op in EVENTS else "condition"
                    values = {"forms": ", ".join(r.pattern for r in pack.rules if r.op in EVENTS)} if key == "unsupported_event" else {}
                    raise NirvanaError(Diagnostic(key, line_no, line, pack.message(key, **values)))
        for rule in pack.rules:
            # Pack extensions may introduce fields not used by the old examples.
            # Diagnostic suggestions must never turn an invalid line into a crash.
            arguments = {field:examples.get(field, 'E' if field == 'key' else '0') for field in SCHEMAS[rule.op][1]}
            samples.append(rule.pattern.format(**arguments))
        guidance=grammar_guidance(tokens,pack,line_no,line) if tokens else None
        if guidance: raise NirvanaError(guidance)
        guesses = difflib.get_close_matches(line.strip(), samples, n=1, cutoff=0.72)
        hint = pack.message("suggestion", text=guesses[0]) if guesses else ""
        message=pack.message("syntax",text=line.strip()); start=end=None; corrections=()
        if tokens and pack.commands and not tokens[0].quoted:
            prefixes=list(dict.fromkeys(r.tokens[0] for r in pack.recognition_rules))
            choices=difflib.get_close_matches(pack.key(tokens[0].text),list(map(pack.key,prefixes)),n=2,cutoff=0.65)
            labels=[next(p for p in prefixes if pack.key(p)==choice) for choice in choices]
            messages=pack.intelligence.get('messages',{})
            if labels and 'misspelled_command' in messages:
                message=messages['misspelled_command'].format(word=tokens[0].text,expected=', '.join(labels))
                corrections=tuple(dict(start=tokens[0].start,end=tokens[0].end,insert_text=p,label=p) for p in labels)
            elif 'unknown_command' in messages: message=messages['unknown_command'].format(word=tokens[0].text)
            start=tokens[0].start;end=tokens[0].end
        raise NirvanaError(Diagnostic("syntax", line_no, line, message, suggestion=hint,start=start,end=end,corrections=corrections))
    return nest(instructions, pack)


def nest(instructions, pack):
    root = []
    current = root
    stack = []
    for instruction in instructions:
        op = instruction.op
        if op in OPENERS:
            if len(stack) >= 16:
                raise NirvanaError(Diagnostic("nesting", instruction.line, instruction.source, pack.message("nesting", line=stack[-1][0].line)))
            body = []
            stack.append([instruction, current, body, None, []])
            current = body
        elif op == "elseif":
            if not stack or stack[-1][0].op != "if" or stack[-1][3] is not None:
                raise NirvanaError(Diagnostic("nesting", instruction.line, instruction.source, pack.message("nesting", line=instruction.line)))
            branch = []
            stack[-1][4].append((instruction, branch))
            current = branch
        elif op == "otherwise":
            if not stack or stack[-1][0].op != "if" or stack[-1][3] is not None:
                affected = stack[-1][0].line if stack else instruction.line
                raise NirvanaError(Diagnostic("nesting", instruction.line, instruction.source, pack.message("nesting", line=affected)))
            stack[-1][3] = []
            current = stack[-1][3]
        elif op == "end":
            if not stack:
                raise NirvanaError(Diagnostic("nesting", instruction.line, instruction.source, pack.message("nesting", line=instruction.line)))
            opener, current, body, alternative, branches = stack.pop()
            for branch, branch_body in reversed(branches):
                alternative = (Block(Instruction("if", branch.values, branch.line, branch.source), tuple(branch_body), tuple(alternative or ())),)
            current.append(Block(opener, tuple(body), tuple(alternative or ())))
        else:
            current.append(instruction)
    if stack:
        opener = stack[-1][0]
        end = next(rule.pattern for rule in pack.rules if rule.op == "end")
        raise NirvanaError(Diagnostic("unfinished", opener.line, opener.source, pack.message("unfinished", block=opener.source.strip(), line=opener.line, end=end)))
    return tuple(root)
