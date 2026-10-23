"""Language-guide lookup uses the same expression vocabulary as compilation."""
import re

SYMBOL_MEANINGS={'+':'arithmetic.add','-':'arithmetic.subtract','*':'arithmetic.multiply','/':'arithmetic.divide','//':'arithmetic.floor','%':'arithmetic.modulo','^':'arithmetic.power','..':'arithmetic.concat','==':'comparison.eq','~=':'comparison.ne','!=':'comparison.ne','>':'comparison.gt','<':'comparison.lt','>=':'comparison.ge','<=':'comparison.le'}
ARITHMETIC={'+':'add','-':'subtract','*':'multiply','/':'divide','//':'floor','%':'modulo','^':'power','..':'concat'}
ALL_MEANINGS=set(SYMBOL_MEANINGS.values())|{'logic.and','logic.or','logic.not','value.true','value.false'}


def terms(pack):
    result=dict(SYMBOL_MEANINGS)
    for group in ('comparisons','operators','arithmetic','booleans'):
        for phrase,value in (pack.logic or {}).get(group,{}).items():
            meaning='comparison.'+value if group=='comparisons' else 'logic.'+value if group=='operators' else 'arithmetic.'+ARITHMETIC[value] if group=='arithmetic' else 'value.'+str(value).lower()
            result[phrase]=meaning
    return result


def term_guide(source,start,end,pack):
    """Describe a selected expression phrase or the expression token at caret."""
    vocabulary=terms(pack)
    candidates=[]
    if start!=end:
        candidates=[source[start:end].strip()]
    else:
        for match in re.finditer(r'[^\W\d]\w*|\.\.|//|==|~=|!=|>=|<=|[+*/%^<>-]',source):
            if match.start()<=start<=match.end(): candidates.append(match[0])
    for candidate in candidates:
        phrase=next((p for p in vocabulary if pack.key(p)==pack.key(candidate)),None)
        meaning=vocabulary.get(phrase)
        data=pack.intelligence.get('terms',{}).get(meaning)
        if data:
            return dict(operation=meaning,semantic_id=meaning,phrase=phrase,description=data['description'],category=data['category'],
                        alternatives=[p for p,m in vocabulary.items() if m==meaning and p!=phrase],example=data['example'],arguments={},expected_arguments=[],patterns=[],concept=meaning,contexts=[])
    return None
