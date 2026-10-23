"""Natural/compact statement calls use the existing Invoke/Evaluate behavior."""
import json
import unittest
from nirvana import ir
from nirvana.compiler import compile_ir,compile_source
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import load_pack,from_dict
from nirvana.parser import words,recognized
from nirvana.assistance import assist
from test_m3 import LuauHostMixin,LUAU,COMPILER,ROOT


class FunctionCallTests(unittest.TestCase):
    def error(self,source,code,language='en'):
        with self.assertRaises(NirvanaError) as caught:compile_ir(source,language)
        d=caught.exception.diagnostic
        self.assertEqual(d.code,code,d.format())
        self.assertGreater(d.line,0)
        return d

    def equivalent(self,compact,natural,language='en'):
        self.assertEqual(ir.trace(compile_ir(compact)),ir.trace(compile_ir(natural,language)))

    def test_no_input_calls_all_declaration_styles_and_compact_statements(self):
        for header in ('function openDoor with none returns nil','the function openDoor returns nil',
                       'create a function called openDoor that gives back nil','the function openDoor','create a function called openDoor'):
            body='\nshow "Opening door!"\nreturn nil\nend\n'
            prefix=header+body
            with self.subTest(header=header):
                self.equivalent(prefix+'openDoor()',prefix+'run the function called openDoor')
                p=compile_ir(prefix+'run the function called openDoor')
                self.assertIsInstance(p.operations[-1],ir.Evaluate)
                self.assertIsInstance(p.operations[-1].value,ir.Invoke)

    def test_typed_input_calls_all_declaration_styles(self):
        for header in ('function greetPlayer with text playerName returns nil',
                       'the function greetPlayer with text called playerName returns nil',
                       'create a function called greetPlayer that takes text called playerName and gives back nil',
                       'the function greetPlayer with text called playerName',
                       'create a function called greetPlayer that takes text called playerName'):
            prefix=header+'\nshow playerName\nreturn nil\nend\n'
            self.equivalent(prefix+'greetPlayer("Alex")',prefix+'run the function called greetPlayer with "Alex"')

    def test_existing_expression_invoke_matches_statement_invoke(self):
        prefix='function f with number x returns number\nreturn x*2\nend\n'
        old=compile_ir(prefix+'show f(3)').operations[-1].value
        new=compile_ir(prefix+'run the function called f with 3').operations[-1].value
        self.assertEqual(old,new)
        compile_ir(prefix+'remember result as f(3)\nset result to f(result)')

    def test_multiple_inputs_nested_calls_collections_and_precedence(self):
        prefix='function f with text playerName, number amount, dictionary data returns nil\nshow amount\nreturn nil\nend\nfunction n with number value returns number\nreturn value\nend\n'
        args='"Alex, and with cu", n(2+3*4), {"Entries": [1, n(2)], "Text": "a,b"}'
        self.equivalent(prefix+f'f({args})',prefix+f'run the function called f with {args}')

    def test_each_supported_input_type_uses_existing_checks(self):
        args={'number':'2','string':'"Alex"','boolean':'true and false','list':'[1,2]','dictionary':'{"a":1}',
              'value':'nil','color':'rgb(1,2,3)','vector':'vector3(1,2,3)','material':'material("Neon")'}
        for word,type_ in load_pack().vocabulary['types'].items():
            if type_=='nil':continue
            with self.subTest(type=word):
                prefix=f'function f with {word} x returns nil\nreturn nil\nend\n'
                self.equivalent(prefix+f'f({args[type_]})',prefix+f'run the function called f with {args[type_]}')

    def test_calls_in_supported_blocks_actions_functions_events_and_delays(self):
        prefix='remember count as 0\ncreate a function called bump\nincrease count by 1\nend\n'
        program='''if true
CALL
end
repeat 2 times
CALL
end
count i from 1 to 2
CALL
end
remember xs as [1]
for each item in xs
CALL
end
while count < 7
CALL
end
action work
CALL
end
do work
create a function called outer
CALL
end
outer()
after 0 seconds
CALL
end
create a part named pad
when player touches pad
CALL
end'''
        self.equivalent(prefix+program.replace('CALL','bump()'),prefix+program.replace('CALL','run the function called bump'))

    def test_keyword_function_names_and_quoted_strings_preserved(self):
        for name in ('with','called','run','function','cu','returns','înălțime'):
            prefix=f'create a function called {name} that takes text called textValue\nshow textValue\nend\n'
            self.equivalent(prefix+f'{name}("run the function called with")',prefix+f'run the function called {name} with "run the function called with"')
        self.error('run the function called "open Door"','function_call_name')
        self.equivalent('create a function called openDoor\nend\nopenDoor()','create a function called openDoor\nend\nrun the function called "openDoor"')

    def test_unknown_name_correction_is_from_accessible_compatible_declaration(self):
        prefix='create a function called greetPlayer that takes text called playerName\nshow playerName\nend\n'
        call='  run the function called greetPlayr with "Alex" # untouched'
        d=self.error(prefix+call,'function_call_unknown')
        self.assertEqual(call[d.start:d.end],'greetPlayr')
        self.assertEqual(len(d.corrections),1)
        edit=d.corrections[0]
        corrected=call[:edit['start']]+edit['insert_text']+call[edit['end']:]
        compile_ir(prefix+corrected)
        self.assertTrue(corrected.endswith('# untouched'))
        self.assertIn('greetPlayer',d.suggestion)
        self.assertFalse(self.error(prefix+'run the function called greetPlayr with 1','function_call_unknown').corrections)

    def test_forward_inaccessible_and_action_names_do_not_become_functions(self):
        self.error('run the function called later\ncreate a function called later\nend','function_call_unknown')
        self.error('action work\nend\nrun the function called work','function_call_unknown')
        self.error('run the function called math_abs with -1','function_call_unknown')
        self.error('create a function called f\nend\ndo f','unknown_action')
        self.error('if true\ncreate a function called f\nend\nend\nrun the function called f','scope')
        self.error('create a function called f that takes number called value\nend\nrun the function called f with value','unknown_variable')

    def test_missing_name_and_missing_with_expression_have_exact_ranges(self):
        for source,code in (('run the function called','function_call_name'),('run the function called f with','function_call_inputs')):
            d=self.error(source,code)
            self.assertEqual((d.start,d.end),(len(source),len(source)))

    def test_missing_extra_unneeded_and_wrong_type_inputs(self):
        prefix='create a function called greetPlayer that takes text called playerName\nshow playerName\nend\n'
        d=self.error(prefix+'run the function called greetPlayer','function_call_missing')
        self.assertIn('playerName (text)',d.message)
        self.error(prefix+'run the function called greetPlayer with "Alex", 10','function_call_extra')
        d=self.error(prefix+'run the function called greetPlayer with 10','function_call_type')
        self.assertEqual(d.source[d.start:d.end],'10')
        self.error('create a function called openDoor\nend\nrun the function called openDoor with 1','function_call_unneeded')

    def test_incorrect_separators_and_unbalanced_values_rejected(self):
        prefix='function f with number x, number y returns nil\nreturn nil\nend\n'
        for args in ('1,,2',',1,2','1,2,','1 2','(1, 2','[1,2),3','1;2'):
            with self.subTest(args=args):self.error(prefix+'run the function called f with '+args,'function_call_separators')
        booleans='function f with boolean x, boolean y returns nil\nreturn nil\nend\n'
        self.error(booleans+'run the function called f with true and false','function_call_missing')
        compile_ir(booleans+'run the function called f with true and false, not false')

    def test_no_implicit_return_capture_or_extra_sentence_interpretation(self):
        prefix='create a function called f that gives back number\nreturn 1\nend\n'
        self.error(prefix+'run the function called f using 1','function_call_syntax')
        self.error(prefix+'run the function called f with 1 and store the answer as result','unknown_variable')
        self.error(prefix+'f()+1','function_call_syntax')
        self.error(prefix+'f()[1]','collection_type')
        self.error(prefix+'(f())','syntax')

    def test_all_sixteen_inputs_and_excess_limit(self):
        params=', '.join(f'number p{i}' for i in range(16))
        prefix=f'function f with {params} returns nil\nreturn nil\nend\n'
        arguments=', '.join(str(i) for i in range(16))
        self.equivalent(prefix+f'f({arguments})',prefix+f'run the function called f with {arguments}')
        self.error(prefix+f'run the function called f with {arguments},16','function_call_limit')

    def test_existing_unbracketed_list_input_keeps_its_comma_semantics(self):
        prefix='function f with list xs returns nil\nreturn nil\nend\n'
        for count in (2,17):
            values=','.join(str(i) for i in range(count))
            self.equivalent(prefix+f'f(a list of {values})',prefix+f'run the function called f with a list of {values}')
        two='function f with list xs, number n returns nil\nreturn nil\nend\n'
        self.error(two+'run the function called f with a list of 1,2','function_call_separators')
        # A suggested spelling must also compile under the full, greedy grammar.
        d=self.error(two+'run the function called ff with a list of 1,2','function_call_unknown')
        self.assertFalse(d.corrections)

    def test_aggregate_expression_token_and_depth_caps_match_compact_calls(self):
        prefix='function f with number x, number y returns nil\nreturn nil\nend\n'
        for depth in (30,61,62,63,64,65):
            argument='('*depth+'1'+')'*depth
            calls=(f'f({argument},{argument})',f'run the function called f with {argument},{argument}')
            results=[]
            for call in calls:
                try:results.append(ir.trace(compile_ir(prefix+call)))
                except NirvanaError:results.append(None)
            self.assertEqual(results[0],results[1],f'depth {depth}')

    def test_romanian_forms_diacritics_no_diacritics_and_name_identity(self):
        en='create a function called greetPlayer that takes text called playerName\nshow playerName\nend\nrun the function called greetPlayer with "Alex"'
        for source in ('creează o funcție numită greetPlayer care primește text numit playerName\nafișează playerName\nsfârșit\nexecută funcția numită greetPlayer cu "Alex"',
                       'creeaza o functie numita greetPlayer care primeste text numit playerName\nafiseaza playerName\nsfarsit\nexecuta functia numita greetPlayer cu "Alex"'):
            self.equivalent(en,source,'ro')
        self.error('executa functia numita','function_call_name','ro')
        d=self.error('creeaza o functie numita openDoor\nsfarsit\nexecuta functia numita openDor','function_call_unknown','ro')
        self.assertIn('openDoor',d.suggestion)

    def test_comments_terminators_spacing_case_and_compact_whitespace(self):
        prefix='create a function called f that takes text called textValue\nshow textValue\nend\n'
        self.equivalent(prefix+'f ( "a,b" ); # ok',prefix+'  RUN  THE FUNCTION CALLED f WITH "a,b"; # ok')

    def test_editor_actual_function_names_typed_inputs_and_comma_position(self):
        prefix='remember amount as 10\nremember playerName as "Alex"\ncreate a function called giveReward that takes text called who and number called count\nend\n'
        labels=lambda source:[c['label'] for c in assist(prefix+source)['completions']]
        self.assertIn('giveReward',labels('run the function called give'))
        self.assertIn('playerName',labels('run the function called giveReward with '))
        self.assertNotIn('amount',labels('run the function called giveReward with '))
        self.assertIn('amount',labels('run the function called giveReward with "Alex", '))
        self.assertNotIn('playerName',labels('run the function called giveReward with "Alex", '))
        result=assist(prefix+'run the function called giveRewrd with "Alex", 1')
        self.assertEqual(result['diagnostics'][0]['code'],'function_call_unknown')
        self.assertIn('giveReward',[c['label'] for c in result['diagnostics'][0]['corrections']])

    def test_editor_romanian_and_old_packs_without_call_rules(self):
        source='creeaza o functie numita openDoor\nsfarsit\nexecuta functia numita op'
        self.assertIn('openDoor',[c['label'] for c in assist(source,language='ro')['completions']])
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['rules']=[r for r in data['rules'] if r['op']!='function_call']
        data['intelligence']['commands'].pop('function_call');data['diagnostics'].pop('action_function_call')
        pack=from_dict(data)
        self.assertTrue(compile_source('function f with none returns number\nreturn 1\nend\nshow f()',pack=pack))
        with self.assertRaises(NirvanaError):compile_ir('f()',pack=pack)

    def test_delivered_examples_ir_parity_and_freshness(self):
        en=(ROOT/'examples/natural_calls.nir').read_text(encoding='utf-8')
        ro=(ROOT/'examples/natural_calls-ro.nir').read_text(encoding='utf-8')
        self.equivalent(en,ro,'ro')
        for name,lang in (('natural_calls','en'),('natural_calls-ro','ro')):
            source=(ROOT/f'examples/{name}.nir').read_text(encoding='utf-8')
            self.assertEqual(compile_source(source,lang),(ROOT/f'examples/{name}.luau').read_text(encoding='utf-8'))


CAPTURE='local outputs={};local function print(...) table.insert(outputs,table.pack(...)) end'


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class FunctionCallRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_declaration_does_not_execute_body_and_both_calls_execute_once(self):
        prefix='remember count as 0\ncreate a function called bump\nincrease count by 1\nend\n'
        self.run_luau(prefix,'assert(_nv_v1==0 and #outputs==0)',setup=CAPTURE)
        for call in ('bump()','run the function called bump'):
            self.run_luau(prefix+call,'assert(_nv_v1==1 and #outputs==0 and #warnings==0)',setup=CAPTURE)

    def test_function_output_only_no_automatic_nil_or_result_print(self):
        self.run_luau('''create a function called openDoor
show "Opening door!"
end
create a function called greetPlayer that takes text called playerName
show playerName
end
create a function called answer that gives back number
return 42
end
run the function called openDoor
run the function called greetPlayer with "Alex"
run the function called answer
answer()''','assert(#outputs==2 and outputs[1][1]=="Opening door!" and outputs[2][1]=="Alex" and #warnings==0)',setup=CAPTURE)

    def test_arguments_evaluate_once_in_order_and_discarded_results_keep_side_effects(self):
        prefix='''remember count as 0
remember result as 0
function nextValue with none returns number
increase count by 1
return count
end
function subtract with number a, number b returns number
set result to a-b
return result
end
'''
        for call in ('subtract(nextValue(),nextValue())','run the function called subtract with nextValue(),nextValue()'):
            self.run_luau(prefix+call,'assert(_nv_v1==2 and _nv_v2==-1 and #outputs==0 and #warnings==0)',setup=CAPTURE)

    def test_calls_in_event_after_delay_and_outer_action(self):
        self.run_luau('''remember count as 0
create a function called add that takes number called amount
increase count by amount
end
action award
run the function called add with 2
end
create a part named pad
when player touches pad
do award
after 0.2 seconds
run the function called add with 3
end
end''','local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(_nv_v1==2);advance(0.2);assert(_nv_v1==5 and #warnings==0)')

    def test_recursive_natural_calls_keep_depth_guard_and_recover(self):
        self.run_luau('''create a function called recurse that takes number called n
run the function called recurse with n+1
end
create a part named pad
when player touches pad
run the function called recurse with 0
end''','local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"32",1,true));advance(1);objects[1].Touched:Fire(hit);assert(#warnings==2)')

    def test_call_budget_is_shared_across_statement_calls(self):
        self.run_luau('''remember count as 0
create a function called bump
increase count by 1
end
create a part named pad
when player touches pad
repeat 3 times
run the function called bump
end
end''','local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(_nv_v1==2 and #warnings==1)',limits=dict(action_calls=2))

    def test_collection_argument_runtime_narrowing_and_creation_budget_remain_guarded(self):
        source='''create a function called build that takes number called count
repeat count times
create a part named effect
end
end
remember data as {"count":2}
create a part named pad
when player touches pad
run the function called build with data["count"]
end'''
        self.run_luau(source,'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#objects==2 and #warnings==1)',limits=dict(creations=1))
        self.run_luau(source.replace('"count":2','"count":"bad"'),'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#objects==1 and #warnings==1)')

    def test_romanian_multiple_inputs_runtime(self):
        self.run_luau('''creeaza o functie numita giveReward care primeste text numit playerName si numar numit amount
afiseaza playerName
afiseaza amount
sfarsit
executa functia numita giveReward cu "Alex", 10''','assert(#outputs==2 and outputs[1][1]=="Alex" and outputs[2][1]==10 and #warnings==0)',setup=CAPTURE,language='ro')

    def test_delivered_bilingual_examples_have_only_six_body_outputs(self):
        for name,lang in (('natural_calls','en'),('natural_calls-ro','ro')):
            source=(ROOT/f'examples/{name}.nir').read_text(encoding='utf-8')
            self.run_luau(source,'assert(#outputs==6 and outputs[1][1]=="Opening door!" and outputs[2][1]=="Alex" and outputs[4][1]==10 and outputs[6][1]==20 and #warnings==0)',setup=CAPTURE,language=lang)
