"""Typed expressions shared by compilation and editor assistance; no evaluation of Python."""
import math
import re
from . import ir

LEX = re.compile(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[^\W\d]\w*|_|\.\.|//|==|~=|!=|>=|<=|[\[\]{},:()+\-*/%^<>]', re.UNICODE)


def kind(value):
    return "number" if isinstance(value, ir.Number) else "boolean" if isinstance(value, (ir.Compare, ir.Logic)) else value.kind


def parse_value(words, pack, lookup, fail, call_lookup=None, property_lookup=None):
    from .language_pack import normalize
    tokens = []
    for word in words:
        if word.quoted:
            tokens.append(("string", word.text))
            continue
        cursor = 0
        while cursor < len(word.text):
            match = LEX.match(word.text, cursor)
            if not match:
                fail("expression")
            tokens.append(("word", normalize(match[0])))
            cursor = match.end()
        if len(tokens) > 256:
            fail("expression")
    index = 0
    phrases = {}
    for phrase, meaning in pack.logic["comparisons"].items():
        phrases[tuple(pack.key(phrase).split())] = {"eq":"==", "ne":"~=", "gt":">", "lt":"<", "ge":">=", "le":"<="}[meaning]
    for phrase, meaning in pack.logic["operators"].items():
        phrases[tuple(pack.key(phrase).split())] = meaning
    for phrase,meaning in pack.logic.get('arithmetic',{}).items():
        phrases[tuple(pack.key(phrase).split())]=meaning
    booleans = {pack.key(k):v for k,v in pack.logic.get("booleans", {"true":True, "false":False}).items()}
    operators = {"or":1,"and":2,"==":3,"~=":3,"!=":3,">":3,"<":3,">=":3,"<=":3,"..":4,"+":5,"-":5,"*":6,"/":6,"//":6,"%":6,"^":8}

    def operator():
        for phrase, op in sorted(phrases.items(), key=lambda item:-len(item[0])):
            group = tokens[index:index + len(phrase)]
            if len(group) == len(phrase) and all(t[0]=='word' and pack.key(t[1])==p for t,p in zip(group,phrase)):
                return op, len(phrase)
        if index < len(tokens) and tokens[index][0] == "word" and tokens[index][1] in operators:
            return tokens[index][1], 1
        return None, 0

    def require(value, expected):
        if kind(value)=='value' and expected!='value': return ir.Checked(value,expected)
        if kind(value) != expected:
            fail("type_mismatch", expected=expected, actual=kind(value))
        return value

    syntax=pack.logic.get('syntax',{})
    def phrase(name):
        terms=syntax.get(name,'').split()
        return bool(terms) and len(tokens[index:index+len(terms)])==len(terms) and all(t[0]=='word' and pack.key(t[1])==pack.key(p) for t,p in zip(tokens[index:],terms))

    def expression(minimum=0, depth=0):
        nonlocal index
        if depth > 64:
            fail("expression")
        if index >= len(tokens):
            fail("expression")
        token_kind, text = tokens[index]
        op, width = operator()
        property_=next((v for word,v in pack.vocabulary.get('properties',{}).items() if token_kind=='word' and pack.key(word)==pack.key(text)),None)
        if property_ and index+2<len(tokens) and tokens[index+1]==('word',pack.key(syntax.get('of','of'))):
            index+=2;reference=tokens[index];index+=1
            if property_lookup is None:fail('property_read')
            left=property_lookup(reference[1],property_)
        elif phrase('length'):
            index+=len(syntax['length'].split())
            value=expression(9,depth+1)
            if kind(value) not in {'list','dictionary','string','value'}: fail('collection_type')
            left=ir.Length(value)
        elif token_kind=='word' and text in {'[','{'}:
            opening=text;closing=']' if text=='[' else '}'
            index+=1;entries=[]
            while index<len(tokens) and tokens[index]!=('word',closing):
                if len(entries)>=256: fail('collection_index')
                value=expression(depth=depth+1)
                if opening=='{':
                    value=require(value,'string')
                    if index>=len(tokens) or tokens[index]!=('word',':'): fail('expression')
                    index+=1;entry=expression(depth=depth+1)
                    if kind(entry)=='nil': fail('collection_nil')
                    entries.append((value,entry))
                else:
                    if kind(value)=='nil': fail('collection_nil')
                    entries.append(value)
                if index<len(tokens) and tokens[index]==('word',','): index+=1
                else: break
            if index>=len(tokens) or tokens[index]!=('word',closing): fail('expression')
            index+=1;left=ir.Collection('list' if opening=='[' else 'dictionary',tuple(entries))
        elif phrase('list'):
            index+=len(syntax['list'].split());entries=[expression(depth=depth+1)]
            while index<len(tokens) and tokens[index]==('word',','):
                index+=1;entries.append(expression(depth=depth+1))
            if any(kind(v)=='nil' for v in entries): fail('collection_nil')
            left=ir.Collection('list',tuple(entries))
        elif token_kind == "word" and (text in {"+","-"} or op == "not"):
            index += width if op == "not" else 1
            value = expression(7 if op != "not" else 3, depth + 1)
            expected = "boolean" if op == "not" else "number"
            value=require(value, expected)
            left = ir.Logic("not", value) if op == "not" else ir.Number(-value.value if text == "-" else value.value) if isinstance(value,ir.Number) else ir.Unary(text, value, "number")
        elif token_kind == "word" and text == "(":
            index += 1
            left = expression(depth=depth + 1)
            if index >= len(tokens) or tokens[index] != ("word",")"):
                fail("expression")
            index += 1
        else:
            index += 1
            if token_kind == "string":
                if len(text.encode("utf-8", errors="replace")) > 4096 or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
                    fail("expression")
                left = ir.Literal(text, "string")
            elif syntax.get('nil') and text==pack.key(syntax['nil']):
                left=ir.Literal(None,'nil')
            elif pack.key(text) in booleans:
                left = ir.Literal(booleans[pack.key(text)], "boolean")
            elif re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', text):
                value = float(text)
                if not math.isfinite(value) or abs(value) > 1_000_000:
                    fail("number")
                left = ir.Number(value)
            else:
                if index<len(tokens) and tokens[index]==('word','('):
                    index+=1;arguments=[]
                    while index<len(tokens) and tokens[index]!=('word',')'):
                        arguments.append(expression(depth=depth+1))
                        if len(arguments)>16: fail('function_signature')
                        if index<len(tokens) and tokens[index]==('word',','): index+=1
                        else: break
                    if index>=len(tokens) or tokens[index]!=('word',')'): fail('expression')
                    index+=1
                    if call_lookup is None: fail('function_unknown',name=text)
                    left=call_lookup(text,tuple(arguments))
                else: left = lookup(text)
        while index<len(tokens) and tokens[index]==('word','['):
            if kind(left) not in {'list','dictionary','value'}: fail('collection_type')
            index+=1;key=expression(depth=depth+1)
            if kind(left)=='list':
                key=require(key,'number')
                if isinstance(key,ir.Number) and (key.value%1!=0 or not 1<=key.value<=256): fail('collection_index')
            elif kind(left)=='dictionary': key=require(key,'string')
            if index>=len(tokens) or tokens[index]!=('word',']'): fail('expression')
            index+=1;left=ir.Index(left,key)
        while index < len(tokens):
            op,width = operator()
            precedence = operators.get(op, -1)
            if precedence < minimum:
                break
            index += width
            right = expression(precedence if op in {"^",".."} else precedence + 1, depth + 1)
            if op in {"and","or"}:
                left=require(left,"boolean"); right=require(right,"boolean")
                left = ir.Logic(op,left,right)
            elif precedence == 3:
                if kind(left)=='value' and kind(right)!='value': left=require(left,kind(right))
                right=require(right,kind(left))
                if op not in {"==","~=","!="} and kind(left) not in {"number","string"}:
                    fail("type_mismatch",expected="number or string",actual=kind(left))
                left = ir.Compare({"==":"eq","~=":"ne","!=":"ne",">":"gt","<":"lt",">=":"ge","<=":"le"}[op],left,right)
            else:
                expected = "string" if op == ".." else "number"
                left=require(left,expected); right=require(right,expected)
                left = ir.Binary(op,left,right,expected)
        return left

    result = expression()
    if index != len(tokens):
        fail("condition" if any(p in operators for _,p in tokens) else "expression")
    return result
