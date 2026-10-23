"""Generate/check the Academy instruction catalog from the bundled grammar."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nirvana.language_pack import load_pack




def sample(pack, op, pattern):
    from nirvana.m3_pack import SCHEMAS as M3_SCHEMAS
    if op=='function_answer':
        with_inputs='{arguments}' in pattern
        name='doubleNumber' if with_inputs else 'answer'
        number_type=next(k for k,v in pack.vocabulary['types'].items() if v=='number')
        parameters=number_type+' value' if with_inputs else pack.logic['syntax']['none']
        header=next(r.pattern for r in pack.rules if r.op=='function').format(name=name,parameters=parameters,type=number_type)
        returned=next(r.pattern for r in pack.rules if r.op=='return').format(value='value * 2' if with_inputs else '42')
        end=next(r.pattern for r in pack.rules if r.op=='end')
        call=pattern.format(name=name,arguments='5',answer='result')
        show=next(r.pattern for r in pack.rules if r.op=='show').format(value='result')
        return '\n'.join((header,returned,end,call,show))
    if op=='function_call':
        with_inputs='{arguments}' in pattern
        name='greetPlayer' if with_inputs else 'openDoor'
        text_type=next(k for k,v in pack.vocabulary['types'].items() if v=='string')
        parameters=text_type+' playerName' if with_inputs else pack.logic['syntax']['none']
        header=next(r.pattern for r in pack.rules if r.op=='function').format(name=name,parameters=parameters,type='nil')
        show=next(r.pattern for r in pack.rules if r.op=='show').format(value='playerName' if with_inputs else '"Opening door!"')
        return_=next(r.pattern for r in pack.rules if r.op=='return').format(value=pack.logic['syntax']['nil'])
        end=next(r.pattern for r in pack.rules if r.op=='end')
        return '\n'.join((header,show,return_,end,pattern.format(name=name,arguments='"Alex"')))
    if op=='function':
        rule=next(r for r in pack.recognition_rules if r.op==op and r.pattern==pattern)
        type_=next(k for k,v in pack.vocabulary['types'].items() if v=='number')
        params=type_+' '+(pack.intelligence['function_syntax']['called'][0]+' ' if rule.defaults.get('natural') else '')+'value'
        has_inputs='{parameters}' in pattern
        header=pattern.format(name='double',parameters=params,type=type_)
        result='value * 2' if has_inputs else '42'
        body_op='show' if rule.defaults.get('procedure') else 'return'
        body=next(r.pattern for r in pack.rules if r.op==body_op).format(value=result)
        end=next(r.pattern for r in pack.rules if r.op=='end')
        call=next(r.pattern for r in pack.rules if r.op=='show').format(value='double(5)' if has_inputs else 'double()')
        return '\n'.join((header,body,end,call))
    if op in M3_SCHEMAS: return pack.commands[op].examples[0]
    def line(operation, **values):
        rule = next(rule for rule in pack.rules if rule.op == operation and set(values) == {token[1:-1] for token in rule.tokens if token.startswith('{')})
        return rule.pattern.format(**values)

    name = 'score' if op in {'remember', 'increase', 'decrease'} else 'award' if op in {'action', 'call'} else 'tower' if op == 'name' else 'house'
    comparison = next(word for word, value in pack.logic['comparisons'].items() if value == 'gt')
    condition = f'score {comparison} 0'
    values = dict(name=name, reference='house', count=5, color=next(iter(pack.vocabulary['colors'])), container='workspace', x=4, y=4, z=4, r=12, g=34, b=56, condition=condition, value=0, amount=10, seconds=2, parameter='amount', start=1, stop=3, property=next(iter(pack.vocabulary['properties'])))
    instruction = pattern.format(**values)
    end = line('end')
    remember = line('remember', name='score', value=0)
    create = line('create', name='house')
    increase = line('increase', name='score', amount=1)
    if op == 'assign':
        return '\n'.join((line('remember',name=name,value=1), instruction))
    if op == 'show': return instruction
    if op == 'property': return '\n'.join((create,instruction))
    if op == 'elseif': return '\n'.join((remember,line('if',condition=condition),instruction,increase,end))
    if op == 'while': return '\n'.join((remember,instruction,line('break'),end))
    if op == 'count': return '\n'.join((instruction,line('show',value=name),end))
    if op in {'break','continue'}: return '\n'.join((line('repeat',count=2),instruction,end))
    if op == 'create' or op in {'remember', 'wait'}:
        return instruction
    if op in {'color','rgb','parent','size','position','anchor','name','destroy'}:
        return '\n'.join((create, instruction))
    if op in {'increase','decrease'}:
        return '\n'.join((remember, instruction))
    if op == 'if':
        return '\n'.join((remember, instruction, increase, end))
    if op == 'otherwise':
        return '\n'.join((remember, line('if', condition=condition), increase, instruction, line('decrease', name='score', amount=1), end))
    if op in {'repeat','end'}:
        return '\n'.join((line('repeat', count=1) if op == 'end' else instruction, line('wait', seconds=0), end))
    if op in {'touch','untouch','damage','heal'}:
        return '\n'.join((create, instruction if op in {'touch','untouch'} else line('touch', reference='house'), line('damage', amount=20) if op in {'touch','untouch'} else instruction, end))
    parameter = '{parameter}' in pattern if op == 'action' else '{amount}' in pattern
    definition = line('action', name='award', **({'parameter':'amount'} if parameter else {}))
    call = line('call', name='award', **({'amount':10} if parameter else {}))
    if op=='action': definition=instruction
    if op=='call': call=instruction
    return '\n'.join((remember, definition, line('increase', name='score', amount='amount' if parameter else 1), end, call))


def build():
    en, ro = load_pack(), load_pack('ro')
    entries = []
    for index, (english, romanian) in enumerate(zip(en.rules, ro.rules)):
        assert english.op == romanian.op
        definition=en.commands[english.op]
        explanation, concept, mistakes = definition.description,definition.concept,list(definition.mistakes)
        entries.append(dict(id=f'{english.op}-{index + 1}', operation=english.op, canonical=english.pattern, explanation=explanation, romanian=romanian.pattern,
                            example=sample(en, english.op, english.pattern), romanian_example=sample(ro, romanian.op, romanian.pattern), luau_concept=concept, common_mistakes=mistakes, semantic_id=definition.semantic_id, guide=definition.guide(english,en.key), romanian_guide=ro.commands[romanian.op].guide(romanian,ro.key)))
    entries.append(dict(id='comparisons', operation='if', canonical='comparisons', explanation='Compare compatible values using words or == ~= > < >= <=. Boolean values support equality only.',
                        romanian='comparații', example='remember score as 1\nif score is at least 1\nend', romanian_example='reține score ca 1\ndacă score este cel puțin 1\nsfârșit',
                        luau_concept='== ~= > < >= <=', common_mistakes=['A comparison needs both a left value and a right value.'], phrases={'en':en.logic['comparisons'],'ro':ro.logic['comparisons']}))
    entries.append(dict(id='logic', operation='if', canonical='logic', explanation='Combine boolean expressions. not binds before and, then or. Use parentheses to group differently.',
                        romanian='logică', example='remember score as 1\nif not score below 0 and score at most 10 or score equal to 20\nend',
                        romanian_example='reține score ca 1\ndacă nu score sub 0 și score cel mult 10 sau score egal cu 20\nsfârșit', luau_concept='not / and / or',
                        common_mistakes=['Use boolean expressions on each side of and/or.', 'Close every opening parenthesis.'], phrases={'en':en.logic['operators'],'ro':ro.logic['operators']}))
    return dict(schema_version=1, milestone='M3 complete / M4 continuation', instructions=entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'nirvana/data/instructions.json'
    catalog = build()
    if args.check:
        if not output.is_file() or json.loads(output.read_text(encoding='utf-8')) != catalog:
            parser.error('Instruction catalog is stale. Run tools/build_catalog.py.')
        print('Instruction catalog matches the bundled grammar.')
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Generated {len(catalog["instructions"])} instruction catalog entries.')


if __name__ == '__main__':
    main()
