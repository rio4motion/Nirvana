"""Approved answer-saving sentences lower to the existing Remember/Invoke IR."""
import json
import random
import unittest

from nirvana import ir
from nirvana.assistance import assist
from nirvana.compiler import compile_ir, compile_source
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import from_dict,PackError
from test_m3 import LuauHostMixin, LUAU, COMPILER


DOUBLE = '''create a function called doubleNumber that takes a number called value and gives back a number
return value * 2
end
'''
CAPTURE = 'local outputs={};local function print(...) table.insert(outputs,table.pack(...)) end'


class FunctionAnswerTests(unittest.TestCase):
    def equivalent(self, prefix, arguments, name='doubledValue', function='doubleNumber'):
        compact = prefix + f'remember {name} as {function}({arguments})'
        natural = prefix + f'run the function called {function}' + (f' with {arguments}' if arguments else '') + f' and save the answer as {name}'
        self.assertEqual(ir.trace(compile_ir(compact)), ir.trace(compile_ir(natural)))
        return compile_ir(natural)

    def error(self, source, code, language='en'):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir(source, language)
        diagnostic = caught.exception.diagnostic
        self.assertEqual(diagnostic.code, code, diagnostic.format())
        return diagnostic

    def test_approved_sentence_is_remember_invoke(self):
        p = self.equivalent(DOUBLE, '5')
        self.assertIsInstance(p.operations[-1], ir.Remember)
        self.assertIsInstance(p.operations[-1].value, ir.Invoke)
        self.assertEqual(p.operations[-1].variable.kind, 'number')

    def test_zero_and_multiple_inputs(self):
        self.equivalent('function answer with none returns number\nreturn 42\nend\n', '', function='answer')
        prefix = 'function choose with boolean condition, text first, text second returns text\nif condition\nreturn first\notherwise\nreturn second\nend\nend\n'
        self.equivalent(prefix, 'true and not false, "yes", "no"', function='choose')

    def test_nested_calls_collections_strings_and_boolean_boundary(self):
        prefix = DOUBLE + 'function pick with dictionary data, boolean flag returns value\nreturn data["answer"]\nend\n'
        self.equivalent(prefix, '{"answer": [doubleNumber(5), "and save the answer as untouched"]}, true and false or true', function='pick')
        self.equivalent('function keep with list xs returns list\nreturn xs\nend\n', 'a list of 1,2,3', function='keep')

    def test_names_quotes_spacing_comments_and_terminators(self):
        for name in ('save', 'answer', 'called', 'with', 'înălțime', 'saveTheAnswerAs'):
            with self.subTest(name=name):
                self.equivalent(f'function {name} with text x returns text\nreturn x\nend\n', '"as # with, \\\"quoted\\\""', name=name+'Value', function=name)
        old = DOUBLE + 'remember doubledValue as doubleNumber(5)'
        new = DOUBLE + '  RUN THE FUNCTION CALLED "doubleNumber" WITH 5 AND SAVE THE ANSWER AS "doubledValue"; # keep'
        self.assertEqual(ir.trace(compile_ir(old)), ir.trace(compile_ir(new)))

    def test_scope_shadowing_and_duplicate_rules_match_remember(self):
        for declaration in ('remember localValue as doubleNumber(5)', 'run the function called doubleNumber with 5 and save the answer as localValue'):
            self.error(DOUBLE+'if true\n'+declaration+'\nend\nshow localValue', 'unknown_variable')
        self.error(DOUBLE+'remember doubledValue as 1\nrun the function called doubleNumber with 5 and save the answer as doubledValue', 'duplicate_variable')
        compact = DOUBLE+'remember doubledValue as 1\nif true\nremember doubledValue as doubleNumber(5)\nshow doubledValue\nend\nshow doubledValue'
        natural = compact.replace('remember doubledValue as doubleNumber(5)', 'run the function called doubleNumber with 5 and save the answer as doubledValue')
        self.assertEqual(ir.trace(compile_ir(compact)), ir.trace(compile_ir(natural)))

    def test_incomplete_and_invalid_names_have_precise_ranges(self):
        for suffix, code, text in (
            ('run the function called and save the answer as result', 'function_call_name', ''),
            ('run the function called doubleNumber with and save the answer as result', 'function_call_inputs', ''),
            ('run the function called doubleNumber with 5 and save the answer as', 'function_answer_name', ''),
            ('run the function called doubleNumber with 5 and save the answer', 'function_answer_syntax', ''),
            ('run the function called doubleNumber with 5 and save the answer as "two words"', 'function_answer_name', '"two words"'),
            ('run the function called doubleNumber with 5 and save the answer as true', 'function_answer_name', 'true')):
            with self.subTest(suffix=suffix):
                d = self.error(DOUBLE+suffix, code)
                self.assertIsNotNone(d.start)
                self.assertEqual(d.source[d.start:d.end], text)
                self.assertEqual(d.line, 4)

    def test_existing_function_diagnostics_and_input_ranges(self):
        for call, code in (
            ('doubleNumber', 'function_call_missing'),
            ('doubleNumber with 1,2', 'function_call_extra'),
            ('doubleNumber with 1,,2', 'function_call_separators'),
            ('doubleNumber with "wrong"', 'function_call_type'),
            ('missing with 5', 'function_call_unknown')):
            d = self.error(DOUBLE+'run the function called '+call+' and save the answer as result', code)
            if code == 'function_call_type': self.assertEqual(d.source[d.start:d.end], '"wrong"')
        d = self.error(DOUBLE+'run the function called doubleNuber with 5 and save the answer as result', 'function_call_unknown')
        self.assertEqual(len(d.corrections), 1)
        edit = d.corrections[0]
        compile_ir(DOUBLE+d.source[:edit['start']]+edit['insert_text']+d.source[edit['end']:])

    def test_no_answer_is_explained_and_compact_nil_semantics_remain(self):
        prefix = 'create a function called openDoor\nshow "open"\nend\n'
        self.error(prefix+'run the function called openDoor and save the answer as result', 'function_answer_nil')
        compile_ir(prefix+'remember result as openDoor()')
        d=self.error(prefix+'run the function called openDor and save the answer as result', 'function_call_unknown')
        self.assertFalse(d.corrections)

    def test_boolean_and_with_variable_called_save_remains_an_input(self):
        prefix='remember save as true\nfunction keep with boolean flag returns boolean\nreturn flag\nend\n'
        compile_ir(prefix+'run the function called keep with true and save')
        self.equivalent(prefix,'true and save',function='keep')

    def test_typed_results_generic_results_and_all_input_types(self):
        values = {'number':'2', 'text':'"Alex"', 'boolean':'true and false', 'list':'[1,2]', 'dictionary':'{"a":1}', 'value':'nil', 'color':'rgb(1,2,3)', 'vector':'vector3(1,2,3)', 'material':'material("Neon")'}
        for type_, value in values.items():
            with self.subTest(type=type_):
                self.equivalent(f'function identity with {type_} x returns {type_}\nreturn x\nend\n', value, function='identity')

    def test_limits_and_rejected_extra_sentence_text(self):
        params = ', '.join(f'number p{i}' for i in range(16))
        prefix = f'function total with {params} returns number\nreturn p0\nend\n'
        self.equivalent(prefix, ','.join(str(i) for i in range(16)), function='total')
        self.error(prefix+'run the function called total with '+','.join(str(i) for i in range(17))+' and save the answer as result', 'function_call_limit')
        self.error(DOUBLE+'run the function called doubleNumber with 5 and save the answer as result extra', 'function_answer_syntax')
        self.error(DOUBLE+'run the function called doubleNumber with 5 and save the answer as result and save the answer as other', 'function_answer_syntax')

    def test_romanian_parity_diacritics_and_preserved_identifiers(self):
        english = DOUBLE+'run the function called doubleNumber with 5 and save the answer as doubledValue\nshow doubledValue'
        for header, call, end, show in (
            ('creeaza o functie numita doubleNumber care primeste un numar numit value si returneaza un numar', 'executa functia numita doubleNumber cu 5 si salveaza raspunsul ca doubledValue', 'sfarsit', 'afiseaza'),
            ('creează o funcție numită doubleNumber care primește un număr numit value și returnează un număr', 'execută funcția numită doubleNumber cu 5 și salvează răspunsul ca doubledValue', 'sfârșit', 'afișează')):
            romanian = f'{header}\nreturneaza value * 2\n{end}\n{call}\n{show} doubledValue'
            self.assertEqual(ir.trace(compile_ir(english)), ir.trace(compile_ir(romanian, 'ro')))

    def test_romanian_zero_and_multiple_inputs_have_equivalent_ir(self):
        en='function join with text a, text b returns text\nreturn a..b\nend\nrun the function called join with "and save the answer as", " si " and save the answer as result'
        ro='functie join cu text a, text b returneaza text\nreturneaza a..b\nsfarsit\nexecuta functia numita join cu "and save the answer as", " si " si salveaza raspunsul ca result'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        en='function answer with none returns number\nreturn 42\nend\nrun the function called answer and save the answer as result'
        ro='functie answer cu nimic returneaza numar\nreturneaza 42\nsfarsit\nexecuta functia numita answer si salveaza raspunsul ca result'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))

    def test_older_packs_and_rejected_implicit_capture_names(self):
        from test_m3 import ROOT
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf8'))
        old=json.loads(json.dumps(data))
        old['rules']=[r for r in old['rules'] if r['op']!='function_answer']
        old['intelligence']['commands'].pop('function_answer')
        old['diagnostics'].pop('action_function_answer')
        pack=from_dict(old)
        compile_ir(DOUBLE+'remember result as doubleNumber(5)',pack=pack)
        with self.assertRaises(NirvanaError):
            compile_ir(DOUBLE+'run the function called doubleNumber with 5 and save the answer as result',pack=pack)
        rule=next(r for r in data['rules'] if r['op']=='function_answer')
        rule['pattern']=rule['pattern'].replace('{name}','doubleNumber')
        rule['defaults']={'name':'doubleNumber'}
        with self.assertRaises(PackError):from_dict(data)

    def test_editor_sees_saved_result_and_incomplete_result_name(self):
        prefix = DOUBLE+'run the function called doubleNumber with 5 and save the answer as doubledValue\n'
        result = assist(prefix+'show doubled')
        self.assertIn({'name':'doubledValue','kind':'number'}, result['symbols']['variables'])
        self.assertIn('doubledValue', [c['label'] for c in result['completions']])
        draft = assist(DOUBLE+'run the function called doubleNumber with 5 and save the answer as ')
        self.assertTrue(draft['diagnostics'])
        self.assertEqual(draft['diagnostics'][0]['severity'], 'hint')
        self.assertEqual(draft['completions'], [])

    def test_seeded_expression_equivalence(self):
        rng = random.Random(20261017)
        for _ in range(32):
            expression = f'({rng.randrange(20)} + {rng.randrange(20)}) * {rng.randrange(1,5)}'
            self.equivalent(DOUBLE, expression)

    def test_examples_are_bilingual_and_generated_files_are_fresh(self):
        from test_m3 import ROOT
        sources=[]
        for name,language in (('natural_answers','en'),('natural_answers-ro','ro')):
            source=(ROOT/f'examples/{name}.nir').read_text(encoding='utf8')
            sources.append(ir.trace(compile_ir(source,language)))
            self.assertEqual(compile_source(source,language),(ROOT/f'examples/{name}.luau').read_text(encoding='utf8'))
        self.assertEqual(*sources)


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(), 'Official Luau toolchain unavailable')
class FunctionAnswerRuntimeTests(LuauHostMixin, unittest.TestCase):
    def test_approved_example_prints_ten(self):
        self.run_luau(DOUBLE+'run the function called doubleNumber with 5 and save the answer as doubledValue\nshow doubledValue', 'assert(#outputs==1 and outputs[1][1]==10 and #warnings==0)', setup=CAPTURE)

    def test_inputs_execute_once_in_written_order_and_result_is_not_printed(self):
        self.run_luau('''remember count as 0
function nextValue with none returns number
increase count by 1
return count
end
function subtract with number a, number b returns number
return a-b
end
run the function called subtract with nextValue(), nextValue() and save the answer as result
show count
show result''', 'assert(#outputs==2 and outputs[1][1]==2 and outputs[2][1]==-1 and #warnings==0)', setup=CAPTURE)

    def test_capture_in_functions_events_delays_and_collection_aliases(self):
        self.run_luau('''remember count as 0
function extend with list xs returns list
add 2 to xs
return xs
end
create a function called work that gives back number
run the function called extend with [1] and save the answer as xs
return xs[2]
end
create a part named pad
when player touches pad
run the function called work and save the answer as first
increase count by first
after 0.2 seconds
run the function called work and save the answer as second
increase count by second
end
end''', 'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(_nv_v1==2);advance(0.2);assert(_nv_v1==4 and #warnings==0)')

    def test_recursive_answer_capture_preserves_depth_guard(self):
        self.run_luau('''function recurse with number n returns number
run the function called recurse with n+1 and save the answer as next
return next
end
create a part named pad
when player touches pad
run the function called recurse with 0 and save the answer as result
end''', 'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"32",1,true));advance(1);objects[1].Touched:Fire(hit);assert(#warnings==2)')

    def test_capture_shares_existing_call_budget(self):
        self.run_luau('''function answer with none returns number
return 1
end
create a part named pad
when player touches pad
repeat 3 times
run the function called answer and save the answer as result
end
end''', 'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1)', limits={'action_calls':2})
