"""Natural headers: semantic equivalence, rejection, editor and Luau evidence."""
import json
import unittest
import unicodedata
from nirvana import ir
from nirvana.compiler import compile_ir, compile_source
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import load_pack, from_dict, PackError
from nirvana.parser import parse, recognized, words
from nirvana.assistance import assist
from test_m3 import LuauHostMixin, LUAU, COMPILER, ROOT


class NaturalFunctionTests(unittest.TestCase):
    def error(self, source, code, language='en'):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir(source, language)
        d=caught.exception.diagnostic
        self.assertEqual(d.code,code,d.format())
        self.assertGreater(d.line,0)
        return d

    def equivalent(self, compact, natural, language='en'):
        self.assertEqual(ir.trace(compile_ir(compact)),ir.trace(compile_ir(natural,language)))

    def test_approved_headers_have_one_parse_and_equivalent_ir(self):
        compact='function totalReward with list amounts returns number\nreturn length of amounts\nend\nshow totalReward([2,3,5])'
        for header in ('the function totalReward with a list called amounts returns a number',
                       'create a function called totalReward that takes a list called amounts and gives back a number'):
            with self.subTest(header=header):
                self.assertEqual(len(recognized(words(header),load_pack())),1)
                self.equivalent(compact,header+'\n'+compact.split('\n',1)[1])
                self.assertEqual(parse(header+'\nreturn 1\nend',load_pack())[0].instruction.op,'function')

    def test_articles_are_scoped_and_optional_in_natural_type_positions(self):
        compact='function f with number value returns number\nreturn value\nend'
        for article in ('','a ','an ','the '):
            self.equivalent(compact,f'the function f with {article}number called value returns {article}number\nreturn value\nend')
        self.error('function f with a number called value returns number\nreturn value\nend','function_parameter_type')

    def test_every_supported_parameter_and_return_type(self):
        types=load_pack().vocabulary['types']
        for word,kind in types.items():
            if kind=='nil': continue
            with self.subTest(type=word):
                compact=f'function identity with {word} inputValue returns {word}\nreturn inputValue\nend'
                for header in (f'the function identity with {word} called inputValue returns {word}',
                               f'create a function called identity that takes {word} called inputValue and gives back {word}'):
                    self.equivalent(compact,header+'\nreturn inputValue\nend')
        self.equivalent('function empty with none returns nil\nreturn nil\nend','the function empty returns nil\nreturn nil\nend')

    def test_no_inputs_with_explicit_result(self):
        for header in ('the function answer returns a number','create a function called answer that gives back a number'):
            self.equivalent('function answer with none returns number\nreturn 42\nend\nshow answer()',header+'\nreturn 42\nend\nshow answer()')

    def test_no_result_is_existing_nil_function_and_actions_stay_separate(self):
        for header in ('create a function called openDoor','the function openDoor'):
            self.equivalent('function openDoor with none returns nil\nshow "Opening door"\nreturn nil\nend',header+'\nshow "Opening door"\nend')
            self.error(header+'\nend\ndo openDoor','unknown_action')
        self.error('create a function called f\nreturn 1\nend','type_mismatch')
        self.error('function f with none returns nil\nshow 1\nend','return_missing')
        self.assertIsInstance(compile_ir('action wave\nshow 1\nend\ndo wave').operations[0],ir.Action)

    def test_no_result_with_typed_input_and_fallthrough_branch(self):
        for header in ('create a function called greetPlayer that takes text called playerName','the function greetPlayer with text called playerName'):
            self.equivalent('function greetPlayer with text playerName returns nil\nshow playerName\nreturn nil\nend',header+'\nshow playerName\nend')
        source='create a function called f that takes a number called value\nif value > 0\nreturn nil\nend\nshow value\nend'
        self.equivalent('function f with number value returns nil\nif value > 0\nreturn nil\nend\nshow value\nreturn nil\nend',source)

    def test_multiple_parameters_comma_and_final_conjunction(self):
        compact='function combine with number x, number y, number z returns number\nreturn x+y*z\nend\nshow combine(1,2,3)'
        for inputs in ('a number called x, a number called y, and a number called z',
                       'number called x and number called y and number called z',
                       'number called x, number called y, number called z'):
            self.equivalent(compact,f'create a function called combine that takes {inputs} and gives back a number\n'+compact.split('\n',1)[1])

    def test_keyword_like_identifiers_and_quoted_text_are_preserved(self):
        for name in ('called','returns','with','that','a','number','rewardsList','înălțime'):
            self.equivalent(f'function f with text {name} returns text\nreturn {name}\nend',f'the function f with text called {name} returns text\nreturn {name}\nend')
            self.equivalent(f'function f with text {name} returns nil\nshow {name}\nreturn nil\nend',f'the function f with text called {name}\nshow {name}\nend')
        source='create a function called createFunction\nshow "a list called amounts and gives back a number"\nend'
        self.assertEqual(compile_ir(source).operations[0].body[0].value.value,'a list called amounts and gives back a number')
        self.error('create a function called "A name with spaces"\nend','variable_name')
        self.error('the function f with text called "name with spaces" returns text\nreturn "x"\nend','function_parameter_format')

    def test_comments_terminators_and_source_spans(self):
        source='  the function doubleNumber with a number called value returns a number. # comment\nreturn value*2\nend;'
        self.equivalent('function doubleNumber with number value returns number\nreturn value*2\nend',source)
        bad='  function TotalRewards with list returns number # comment'
        d=self.error('\n'+bad+'\nreturn 1\nend','function_parameter_name')
        self.assertEqual((d.line,d.start,d.end),(2,bad.index(' returns'),bad.index(' returns')))
        self.assertIn('list inputValue returns number',d.suggestion)
        self.assertIn('forgot',d.message)

    def test_invalid_signatures_have_specific_diagnostics(self):
        cases=[('the function f with a list called returns number','function_parameter_name'),
               ('the function f with a list amounts returns number','function_parameter_called'),
               ('the function f with potato called amounts returns number','function_parameter_type'),
               ('the function f with nil called amounts returns number','function_parameter_type'),
               ('the function f with a number called x, returns number','function_parameter_format'),
               ('the function f with number called x number called y returns number','function_parameter_format'),
               ('the function f with number called x and returns number','function_parameter_format'),
               ('the function f with number called x,,number called y returns number','function_parameter_format'),
               ('function f with list returns number','function_parameter_name')]
        for header,code in cases:
            with self.subTest(header=header): self.error(header+'\nreturn 1\nend',code)

    def test_missing_or_invalid_result_type_never_becomes_no_result(self):
        for header in ('the function f returns','the function f returns a','the function f returns potato',
                       'create a function called f that gives back',
                       'create a function called f that takes number called x and gives back potato',
                       'function f with none returns potato'):
            with self.subTest(header=header):
                d=self.error(header+'\nreturn 1\nend','function_return_type')
                self.assertIsNotNone(d.start)

    def test_argument_counts_types_and_return_paths_are_preserved(self):
        prefix='create a function called doubleNumber that takes a number called value and gives back a number\nreturn value*2\nend\n'
        self.error(prefix+'show doubleNumber()','function_arguments')
        self.error(prefix+'show doubleNumber(1,2)','function_arguments')
        self.error(prefix+'show doubleNumber("x")','type_mismatch')
        self.error(prefix.replace('return value*2','return "x"'),'type_mismatch')
        self.error(prefix.replace('return value*2','if value > 0\nreturn value\nend'),'return_missing')
        self.error(prefix+'show value','unknown_variable')

    def test_nested_functions_forward_calls_and_duplicate_names_stay_rejected(self):
        self.error('repeat 1 times\ncreate a function called inner\nend\nend','scope')
        self.error('create a function called outer\ncreate a function called inner\nend\nend','scope')
        self.error('show later()\ncreate a function called later\nend','function_unknown')
        self.error('create a function called f\nend\ncreate a function called f\nend','function_signature')
        self.error('the function f with number called x and text called x returns number\nreturn 1\nend','duplicate_variable')
        self.error('create a function called math_abs\nend','function_signature')

    def test_parameter_function_and_variable_limits(self):
        params=', '.join(f'number called p{i}' for i in range(16))
        compile_ir(f'the function f with {params} returns number\nreturn p15\nend')
        self.error(f'the function f with {params}, number called extra returns number\nreturn 1\nend','function_parameter_limit')
        self.error('\n'.join(f'create a function called f{i}\nend' for i in range(17)),'function_signature')
        self.error('\n'.join(f'remember v{i} as 0' for i in range(32))+'\nthe function f with number called x returns number\nreturn x\nend','declaration_limit')

    def test_romanian_both_styles_diacritics_and_identifier_parity(self):
        compact='function combine with list amounts, number multiplier returns number\nreturn amounts[1]*multiplier\nend\nshow combine([3],2)'
        for header in ('funcția combine cu o listă numită amounts și un număr numit multiplier returnează un număr',
                       'creează o funcție numită combine care primește o listă numită amounts și un număr numit multiplier și returnează un număr'):
            source=header+'\nreturnează amounts[1]*multiplier\nsfârșit\nafișează combine([3],2)'
            self.equivalent(compact,source,'ro')
            plain=''.join(c for c in unicodedata.normalize('NFD',source) if not unicodedata.combining(c))
            self.equivalent(compact,plain,'ro')
        source='creează o funcție numită greet care primește text numit înălțime\nafișează înălțime\nsfârșit'
        self.assertEqual(compile_ir(source,'ro').operations[0].parameters[0].name,'înălțime')
        d=self.error('creeaza o functie numita f care primeste o lista numita\nsfarsit','function_parameter_name','ro')
        self.assertIn('nume',d.message)

    def test_unfinished_natural_block_uses_existing_nesting_diagnostic(self):
        self.error('create a function called f\nshow 1','unfinished')

    def test_editor_symbols_calls_and_scopes_use_shared_parameter_grammar(self):
        header='create a function called doubleNumber that takes a number called value and gives back a number'
        labels=lambda s,lang='en':[c['label'] for c in assist(s,language=lang)['completions']]
        self.assertIn('value',labels(header+'\nreturn val'))
        self.assertIn('doubleNumber(',labels(header+'\nreturn value*2\nend\nshow dou'))
        self.assertNotIn('value',labels(header+'\nreturn value*2\nend\nshow val'))
        self.assertIn('value',labels('creeaza o functie numita f care primeste un numar numit value\nafiseaza val','ro'))
        assist('the function bad with list called\nshow ')
        assist('create a function called noInputs\nend\nshow no')

    def test_old_pack_without_natural_vocabulary_still_compiles(self):
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['rules']=[r for r in data['rules'] if not r['defaults'].get('natural')]
        data['intelligence'].pop('function_syntax')
        c=data['intelligence']['commands']['function']
        c['forms']=[r for r in c['forms'] if not r['defaults'].get('natural')]
        self.assertTrue(compile_source('function f with number x returns number\nreturn x\nend\nshow f(2)',pack=from_dict(data)))

    def test_pack_validation_keeps_function_shape_and_vocabulary_explicit(self):
        for mutation in ('missing_syntax','missing_result','invalid_called'):
            with self.subTest(mutation=mutation):
                data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
                if mutation=='missing_syntax':data['intelligence'].pop('function_syntax')
                elif mutation=='missing_result':
                    data['rules'].append(dict(op='function',pattern='define bare {name}',defaults={}))
                else:data['intelligence']['function_syntax']['called']=['called name']
                with self.assertRaises(PackError):from_dict(data)

    def test_generated_luau_preserves_operation_and_precedence(self):
        compact='function f with number x, number y returns number\nreturn x+y*2\nend\nshow f(3,4)'
        natural='the function f with number called x and number called y returns a number\nreturn x+y*2\nend\nshow f(3,4)'
        # Source comments may change. All generated executable lines agree.
        executable=lambda s:'\n'.join(line for line in compile_source(s).splitlines() if not line.lstrip().startswith('--'))
        self.assertEqual(executable(compact),executable(natural))

    def test_delivered_bilingual_examples_match_and_are_fresh(self):
        en=(ROOT/'examples/natural_functions.nir').read_text(encoding='utf-8')
        ro=(ROOT/'examples/natural_functions-ro.nir').read_text(encoding='utf-8')
        self.equivalent(en,ro,'ro')
        for name,lang in (('natural_functions','en'),('natural_functions-ro','ro')):
            self.assertEqual(compile_source((ROOT/f'examples/{name}.nir').read_text(encoding='utf-8'),lang),(ROOT/f'examples/{name}.luau').read_text(encoding='utf-8'))


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class NaturalFunctionRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_both_styles_execute_collection_inputs_and_nested_expressions(self):
        for header in ('the function reward with a list called amounts and a number called multiplier returns a number',
                       'create a function called reward that takes a list called amounts, and a number called multiplier and gives back a number'):
            self.run_luau(header+'\nremember total as 0\nfor each amount in amounts\nincrease total by amount\nend\nreturn total*multiplier\nend\nremember result as reward([2,3,5],2+1)', 'assert(_nv_v5==30 and #warnings==0)')

    def test_no_result_fallthrough_explicit_exit_and_parenting(self):
        self.run_luau('''remember count as 0
create a function called openDoor that takes text called playerName
create a part named door
increase count by 1
show playerName
end
remember result as openDoor("A")
show openDoor("B")''','assert(_nv_v1==2 and _nv_v3==nil and #objects==2 and objects[1].Parent==workspace and objects[2].Parent==workspace and #warnings==0)')

    def test_recursion_guard_and_recovery_remain_active(self):
        self.run_luau('''create a function called recurse that takes a number called n and gives back a number
return recurse(n+1)
end
create a part named pad
when player touches pad
show recurse(0)
end''','local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"32",1,true));advance(1);objects[1].Touched:Fire(hit);assert(#warnings==2)')

    def test_romanian_natural_function_runs(self):
        self.run_luau('''creeaza o functie numita doubleNumber care primeste un numar numit value si returneaza un numar
returneaza value*2
sfarsit
retine result ca doubleNumber(7)''','assert(_nv_v2==14 and #warnings==0)',language='ro')

    def test_delivered_examples_execute_and_no_result_calls_return_nil(self):
        for name,lang in (('natural_functions','en'),('natural_functions-ro','ro')):
            source=(ROOT/f'examples/{name}.nir').read_text(encoding='utf-8')
            self.run_luau(source,'assert(_nv_v7==20 and _nv_v8.Bonus==20 and #warnings==0);assert(_nv_invoke(_nv_ctx,_nv_functions.f3,99,"Ada")==nil);assert(_nv_invoke(_nv_ctx,_nv_functions.f4,99)==nil)',language=lang)


class NaturalEntryTests(unittest.TestCase):
    error=NaturalFunctionTests.error
    equivalent=NaturalFunctionTests.equivalent
    def test_entry_assignment_ir_and_literal_key_spelling(self):
        for key in ('Bonus','bonus','Player Bonus','and','returns','Înălțime','to'):
            with self.subTest(key=key):
                quoted=json.dumps(key,ensure_ascii=False)
                self.equivalent(f'remember settings as {{}}\nset settings[{quoted}] to 1',f'remember settings as {{}}\nset the {quoted} entry in settings to 1')
        self.equivalent('create a dictionary named settings\nset settings["Bonus"] to 1','create a dictionary named settings\nset the Bonus entry in settings to 1')
        self.equivalent('remember settings as {}\nset settings["Bonus"] to 1','remember settings as {}\nset Bonus entry in settings to 1')

    def test_entry_assignment_nested_values_and_scopes(self):
        before='remember data as {"Settings": {}}\nrepeat 1 times\nset data["Settings"]["Bonus"] to [1,2+3]\nend'
        after='remember data as {"Settings": {}}\nrepeat 1 times\nset the Bonus entry in data["Settings"] to [1,2+3]\nend'
        self.equivalent(before,after)
        self.error('create a list named settings\nset the Bonus entry in settings to 1','type_mismatch')
        self.error('remember settings as {}\nset the Bonus entry in settings to nil','collection_nil')
        self.error('set the Bonus entry in missing to 1','unknown_variable')
        self.error('remember settings as {}\nset the Bonus entry in settings to','missing_argument')
        self.error('remember settings as {}\nset the "\\ud800" entry in settings to 1','expression')

    def test_entry_assignment_romanian_parity_and_overlap_rejection(self):
        self.equivalent('remember settings as {}\nset settings["Bonus"] to 1','retine settings ca {}\nseteaza intrarea Bonus din settings la 1','ro')
        self.equivalent('remember settings as {}\nset settings["Bonus"] to 1','reține settings ca {}\nsetează intrarea Bonus din settings la 1','ro')
        # Legacy "set the to ..." can also begin here: quote this literal key.
        self.error('remember settings as {}\nset the to entry in settings to 1','ambiguous_syntax')


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class NaturalEntryRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_dictionary_writes_preserve_aliases_case_and_runtime_guards(self):
        self.run_luau('''remember settings as {}
remember alias as settings
set the Bonus entry in alias to 2
set the bonus entry in settings to 3
set the "Player Bonus" entry in settings to [4,5]
show settings["Bonus"]''','''assert(_nv_v1==_nv_v2 and _nv_v1.Bonus==2 and _nv_v1.bonus==3 and _nv_v1["Player Bonus"][2]==5 and #warnings==0)
assert(not pcall(function() _nv_collection_edit(_nv_ctx,"set",_nv_v1,"cycle",_nv_v1,99) end))''')
