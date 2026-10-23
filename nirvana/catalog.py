"""Data-only instruction descriptions for CLI help and future Academy clients."""
import json
from pathlib import Path
from .diagnostics import Diagnostic, NirvanaError
from .values import parse_value, kind
from .ir import Number
from .language_pack import normalize
from .parser import match_rule, words, recognized


def load_catalog():
    return json.loads((Path(__file__).parent / 'data/instructions.json').read_text(encoding='utf-8'))


def explain(source, pack):
    definitions=[c for c in pack.commands.values() if pack.key(source) in {pack.key(c.semantic_id),pack.key(c.primary),*map(pack.key,c.prefixes)}]
    if definitions:
        paragraphs=[]
        for command in definitions:
            rule=next((r for r in command.forms if tuple(map(pack.key,r.tokens[:len(source.split())]))==tuple(map(pack.key,source.split()))),command.forms[0])
            guide=command.guide(rule,pack.key);ro=pack.id=='ro'
            paragraphs.append('\n'.join((guide['phrase']+' — '+guide['description'],
                ('Înțeles: ' if ro else 'Meaning: ')+guide['semantic_id'],
                ('Alternative în acest context: ' if ro else 'Alternatives in this context: ')+', '.join(guide['alternatives']),
                ('Exemplu:\n' if ro else 'Example:\n')+guide['example'])))
        return '\n\n'.join(paragraphs)
    entries = load_catalog()['instructions']
    entry = next((item for item in entries if normalize(source) in {normalize(item['id']), normalize(item['canonical']), normalize(item['romanian'])}), None)
    if entry is None:
        try:
            tokens = words(source) if len(source) <= 4096 else []
        except ValueError:
            tokens = []
        matches = recognized(tokens,pack) if 0 < len(tokens) <= 128 else []
        if len(matches) != 1:
            raise NirvanaError(Diagnostic('syntax', 1, source, pack.message('syntax', text=source)))
        rule, values = matches[0]
        if rule.op in {'if','elseif','while'}:
            def invalid(*args,**kwargs):
                raise NirvanaError(Diagnostic('condition', 1, source, pack.message('condition')))
            result=parse_value(values['condition'], pack, lambda _: Number(0), invalid)
            if kind(result)!='boolean': invalid()
        entry = next((item for item in entries if item['canonical' if pack.id == 'en' else 'romanian'] == rule.pattern), None)
        if entry is None:
            base=next((r for r in pack.rules if r.op==rule.op and r.defaults==rule.defaults),None)
            entry=next((item for item in entries if base and item['canonical' if pack.id=='en' else 'romanian']==base.pattern),None)
        if entry is None:
            raise ValueError('No catalog entry exists for this instruction.')
    if pack.id=='ro':
        return '\n'.join((pack.message('action_'+entry['operation']), 'Engleză: '+entry['canonical'], 'Română: '+entry['romanian'],
                          'Exemplu:\n'+entry['romanian_example'], 'Folosește nirvana check pentru a verifica programul complet.'))
    return '\n'.join((entry['explanation'], 'English: ' + entry['canonical'], 'Romanian: ' + entry['romanian'],
                      'Luau concept: ' + entry['luau_concept'], 'Common mistakes: ' + ' '.join(entry['common_mistakes']),
                      'Example:\n' + entry['example'], 'Use nirvana check to validate a complete program.'))
