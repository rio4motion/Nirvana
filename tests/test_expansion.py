import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from nirvana import ir
from nirvana.compiler import compile_ir, compile_source, translate_luau
from nirvana.diagnostics import NirvanaError
from nirvana.assistance import assist
from nirvana.editor_server import create_server, example
from nirvana.language_pack import from_dict, load_pack
from nirvana.catalog import explain

ROOT=Path(__file__).resolve().parents[1]
LUAU=ROOT/'.tools/luau/luau.exe'
COMPILER=ROOT/'.tools/luau/luau-compile.exe'


class ExpansionTests(unittest.TestCase):
    def error(self,source,code=None,language='en'):
        with self.assertRaises(NirvanaError) as caught: compile_ir(source,language)
        if code: self.assertEqual(caught.exception.diagnostic.code,code)
        return caught.exception.diagnostic

    def test_reverse_strings_never_become_tokens(self):
        for code in ['p.Anchored = "false"','p.Anchored = "true"','p.Parent = "workspace"','p.Parent = "game".Workspace','p.Color = "Color3".fromRGB(1,2,3)']:
            with self.subTest(code=code), self.assertRaises(NirvanaError): translate_luau('local p = Instance.new("Part"); '+code)

    def test_reverse_quoted_keywords_and_api(self):
        for code in ['"local" p = Instance.new("Part")','local p = "Instance".new("Part")','local p = Instance."new"("Part")']:
            with self.subTest(code=code),self.assertRaises(NirvanaError): translate_luau(code)

    def test_reverse_real_literals_and_quoted_names(self):
        output=translate_luau('local p = Instance.new("Part"); p.Name="false"; p.Anchored=false; p.Parent=workspace')
        self.assertIn('"false"',output); self.assertIn('unanchor',output)

    def test_typed_values_and_assignment(self):
        program=compile_ir('remember x as 1\nset x to 0\nremember title as "Hi"\nset title to title .. "!"\nremember enabled as true\nset enabled to false')
        self.assertEqual([op.variable.kind for op in program.operations if isinstance(op,ir.Remember)],['number','string','boolean'])

    def test_type_changes_are_rejected(self):
        for source in ['remember x as 1\nset x to "one"','remember flag as true\nincrease flag by 1','remember text as "a"\nwait text seconds','remember x as "a" + 1','remember x as true .. "a"']:
            with self.subTest(source=source): self.error(source,'type_mismatch')

    def test_boolean_names_are_reserved(self):
        self.error('remember true as 1','variable_name');self.error('reține adevărat ca 1','variable_name','ro')

    def test_parenthesized_conditions_and_else_if(self):
        p=compile_ir('remember flag as true\nif (flag and (2 + 3 > 4))\nshow "first"\notherwise if false\nshow "second"\notherwise if 1 == 1\nshow "third"\notherwise\nshow "last"\nend')
        self.assertIsInstance(p.operations[1].alternative[0],ir.If)

    def test_else_if_structure_rejected(self):
        for source in ['otherwise if true','repeat 1 times\notherwise if true\nend','if true\notherwise\notherwise if true\nend']:
            with self.subTest(source=source): self.error(source,'nesting')

    def test_bad_expressions(self):
        for expression in ['1 +','(1 + 2','1 @ 2','1 ** 2','"a" .. 1','true < false']:
            with self.subTest(expression=expression): self.error('remember x as '+expression)

    def test_repetition_and_counter_scope(self):
        compile_ir('remember n as 3\nrepeat n + 1 times\nend\ncount index from 1 to n\nshow index\nend')
        self.error('count index from 1 to 2\nend\nshow index','unknown_variable')

    def test_loop_control_scope(self):
        for source in ['break','continue','action work\nbreak\nend']:
            with self.subTest(source=source): self.error(source,'loop_scope')

    def test_repetition_negative_and_fractional(self):
        for n in ['-1','1.5','1001']:
            with self.subTest(n=n): self.error('repeat '+n+' times\nend','repeat_limit')

    def test_while_requires_boolean(self):
        self.error('while 1\nend','condition');compile_ir('while false\nbreak\nend')

    def test_destroy_recreate_keeps_old_ordinals(self):
        p=compile_ir('build a part called box\ndestroy box\nbuild a part called box\ncolor box green\ncolor part number 1 red')
        colors=[op for op in p.operations if isinstance(op,ir.SetProperty) and op.property=='Color']
        self.assertEqual([op.ids for op in colors],[('obj2',),('obj1',)])

    def test_destroyed_name_still_allows_safe_late_write(self):
        compile_ir('build a part called box\ndestroy box\ncolor box red')

    def test_duplicate_live_names_still_ambiguous(self):
        self.error('build a part called box\nbuild a part called box\ncolor box red','ambiguous_reference')

    def test_conditional_destroy_remains_conservative(self):
        self.error('build a part called box\nif true\ndestroy box\nend\nbuild a part called box\ncolor box red','ambiguous_reference')

    def test_declaration_boundaries(self):
        self.error('\n'.join(f'remember v{i} as 0' for i in range(33)),'declaration_limit')
        self.error('\n'.join(f'action a{i}\nend' for i in range(17)),'declaration_limit')
        self.error('repeat 1 times\n'*17+'end\n'*17,'nesting')

    def test_static_creation_limit(self):
        diagnostic=self.error('repeat 1000 times\nbuild 128 parts\nend','resource_limit')
        self.assertEqual(diagnostic.source,'repeat 1000 times')
        compile_ir('repeat 8 times\nbuild 128 parts\nend')

    def test_resource_proof_handles_optional_and_unused_work(self):
        for source in ['repeat 0 times\nrepeat 1000 times\nbuild 128 parts\nend\nend',
                       'if false\nrepeat 1000 times\nbuild 128 parts\nend\nend',
                       'action unused\nrepeat 1000 times\nbuild 128 parts\nend\nend']:
            with self.subTest(source=source): compile_ir(source)
        self.error('action work\nrepeat 1000 times\nbuild 128 parts\nend\nend\ndo work','resource_limit')

    def test_count_boundaries_and_expression_depth(self):
        compile_ir('count i from 1 to 1000\nend\ncount j from 3 to 1\nend')
        for source in ['count i from 0 to 1000\nend','count i from 1.5 to 2\nend',
                       'remember x as '+'('*100+'1'+')'*100,
                       'remember x as '+ '1+'*150+'1']:
            with self.subTest(source=source): self.error(source)

    def test_contact_end_english_and_romanian(self):
        en='build a part called box\nwhen player stops touching box\nshow "Bye"\nend'
        ro='creează o piesă numită box\ncând jucătorul nu mai atinge box\nafișează "Bye"\nsfârșit'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        self.assertIn('TouchEnded:Connect',compile_source(en))
        self.error('if true\nwhen player stops touching box\nend\nend','scope')

    def test_legacy_repeat_defaults_and_current_explanations(self):
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        rule=next(r for r in data['rules'] if r['op']=='repeat');rule['pattern']='repeat a few times';rule['defaults']={'count':3}
        self.assertEqual(compile_ir('repeat a few times\nend',pack=from_dict(data)).operations[0].count,3)
        self.assertIn('boolean expression',explain('if (true and 2 > 1)',load_pack()))
        self.assertIn('Exemplu:',explain('cât timp adevărat',load_pack('ro')))

    def test_missing_arguments_explain_expected_value(self):
        message=self.error('remember health as 1\nincrease health by','missing_argument').message
        self.assertIn('number',message);self.assertIn('increase health by',message)
        message=self.error('reține health ca 1\nmărește health cu','missing_argument','ro').message
        self.assertIn('număr',message);self.assertIn('mărește health cu',message)

    def test_pack_rejects_ambiguous_booleans_and_unsafe_properties(self):
        for booleans in [{'true':True,'TRUE':False},{'not':True,'false':False}]:
            data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'));data['logic']['booleans']=booleans
            with self.subTest(booleans=booleans),self.assertRaises(ValueError): from_dict(data)
        for category,word,target in [('properties','unsafe','Source'),('materials','lava','Lava')]:
            data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'));data['vocabulary'][category][word]=target
            with self.subTest(category=category),self.assertRaises(ValueError): from_dict(data)

    def test_unreachable_loop_instructions(self):
        self.error('repeat 2 times\nbreak\nshow 1\nend','unreachable')

    def test_property_types_and_ranges(self):
        for command in ['change box property transparency to 1.01','change box property cancollide to 1','change box property material to lava','change box property unknown to 1']:
            with self.subTest(command=command): self.error('build a part called box\n'+command)
        compile_ir('remember x as 3\nbuild a part called box\nmove box to x 0 0\nsize box to x 4 4\npaint box rgb x 0 255')

    def test_dynamic_axes_preserve_literal_validation(self):
        self.error('remember x as 1\nbuild a part\nsize the part to x 0 1','size')
        self.error('remember x as 1\nbuild a part\npaint the part rgb x 0 256','rgb')

    def test_english_romanian_extension_equivalence(self):
        en='remember score as (2 + 3) * 4\nremember label as "Hi" .. "!"\nremember flag as true\nset score to score / 2\nif flag and (score >= 10)\nshow label\notherwise if score < 0\nshow false\nend\nwhile score > 0\ndecrease score by 1\nif score == 5\nbreak\nend\nend\ncount i from 1 to 3\ncontinue\nend\nbuild a part called box\nmove box to score 0 0\nchange box property transparency to 0.5\nchange box property material to glass\nchange box property cancollide to false'
        ro='reține score ca (2 + 3) * 4\nreține label ca "Hi" .. "!"\nreține flag ca adevărat\nsetează score la score / 2\ndacă flag și (score >= 10)\nafișează label\naltfel dacă score < 0\nafișează fals\nsfârșit\ncât timp score > 0\nmicșorează score cu 1\ndacă score == 5\noprește bucla\nsfârșit\nsfârșit\nnumără i de la 1 până la 3\ncontinuă bucla\nsfârșit\ncreează o piesă numită box\nmută box la score 0 0\nschimbă box proprietatea transparență la 0.5\nschimbă box proprietatea material la sticlă\nschimbă box proprietatea coliziune la fals'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))

    def test_delivered_tour_languages_equivalent(self):
        en=(ROOT/'examples/language_tour.nir').read_text(encoding='utf-8')
        ro=(ROOT/'examples/language_tour-ro.nir').read_text(encoding='utf-8')
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain is required.')
class ExpansionRuntimeTests(unittest.TestCase):
    def run_luau(self,source,assertions,language='en'):
        host=(ROOT/'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8')
        host+='\nlocal Enum = {Material = {Glass="Glass",Neon="Neon",Wood="Wood",Plastic="Plastic"}}\n'
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'expanded.luau';file.write_text(host+compile_source(source,language)+'\n'+assertions,encoding='utf-8')
            syntax=subprocess.run([str(COMPILER),'--null',str(file)],capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(syntax.returncode,0,syntax.stderr)
            result=subprocess.run([str(LUAU),str(file)],capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_arithmetic_precedence_and_operators(self):
        self.run_luau('remember a as 2 + 3 * 4\nremember b as (2+3)*4\nremember c as 2^3^2\nremember d as -2^2\nremember e as 7//2 + 7%2\nremember f as 5/2\nset a to a - 4','assert(_nv_v1==10 and _nv_v2==20 and _nv_v3==512 and _nv_v4==-4 and _nv_v5==4 and _nv_v6==2.5)')

    def test_string_boolean_and_output(self):
        self.run_luau('remember label as "Hello" .. " world"\nremember enabled as true\nif enabled and label == "Hello world"\nset label to label .. "!"\notherwise if false\nset label to "bad"\nend\nshow label','assert(_nv_v1=="Hello world!" and _nv_v2==true)')

    def test_while_count_break_continue(self):
        self.run_luau('remember score as 0\nremember n as 3\nrepeat n times\nincrease score by 1\nend\nwhile score < 5\nincrease score by 1\nend\ncount i from 1 to 5\nif i == 2\ncontinue\nend\nif i == 4\nbreak\nend\nincrease score by i\nend','assert(_nv_v1==9)')

    def test_loop_exit_finalizes_created_parts(self):
        self.run_luau('repeat 2 times\nbuild a part\ncontinue\nend\nwhile true\nbuild a part\nbreak\nend','assert(#objects==3); for _,o in ipairs(objects) do assert(o.Parent==workspace) end')

    def test_dynamic_properties_and_material(self):
        self.run_luau('remember x as 12\nremember channel as 255\nbuild a part called box\nmove box to x 4 0\nsize box to x 2 3\npaint box rgb channel 0 0\nchange box property transparency to 0.5\nchange box property material to glass\nchange box property cancollide to false\nchange box property cantouch to true','local o=objects[1];assert(o.Position[1]==12 and o.Size[1]==12 and o.Color[1]==255 and o.Transparency==0.5 and o.Material=="Glass" and o.CanCollide==false and o.CanTouch==true)')

    def test_division_zero_and_numeric_overflow_report_line(self):
        for expression in ['1 / 0','1 % 0','1 // 0','1000000 + 1','2 ^ 100']:
            with self.subTest(expression=expression):
                self.run_luau('build a part called box\nwhen player touches box\nremember bad as '+expression+'\nend','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"line 3",1,true))')

    def test_dynamic_limits_reject_bad_values(self):
        for body in ['remember n as 1.5\nrepeat n times\nend','remember x as 0\nsize box to x 1 1','remember x as 0.5\npaint box rgb x 0 0','remember n as -1\nwait n seconds']:
            with self.subTest(body=body): self.run_luau('build a part called box\nwhen player touches box\n'+body+'\nend','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1)')

    def test_infinite_while_hits_shared_budget(self):
        self.run_luau('build a part called box\nwhen player touches box\nwhile true\ncontinue\nend\nend','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"10000",1,true))')

    def test_creation_budget_catches_nested_action_work(self):
        self.run_luau('build a part called box\nremember rounds as 10\naction produce\nrepeat 10 times\nbuild 20 parts\nend\nend\nwhen player touches box\nrepeat rounds times\ndo produce\nend\nend','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and #objects<=1025)')

    def test_rate_limit_spans_event_invocations(self):
        self.run_luau('build a part called box\nwhen player touches box\nrepeat 10 times\nbuild 100 parts\nend\nend','local _,_,_,a=makePlayer();local _,_,_,b=makePlayer();objects[1].Touched:Fire(a);objects[1].Touched:Fire(b);assert(#warnings>=1 and #objects<1500)')

    def test_destroy_recreate_at_runtime(self):
        self.run_luau('build a part called box\ndestroy box\nbuild a part called box\ncolor box blue','assert(objects[1].destroyed and objects[2].Color[3]==255 and #warnings==0)')

    def test_romanian_runtime_errors(self):
        self.run_luau('creează o piesă numită box\ncând jucătorul atinge box\nreține bad ca 1 / 0\nsfârșit','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"împărți",1,true))','ro')

    def test_live_instance_budget_and_external_destruction(self):
        self.run_luau('build a part called box\nwhen player touches box\nrepeat 8 times\nbuild 100 parts\nend\nend', '''
local _,_,_,hit=makePlayer()
for _=1,3 do objects[1].Touched:Fire(hit); advance(10) end
assert(#objects==2048 and _nv_live_count==2048 and #warnings==1)
assert(string.find(warnings[1],"2048",1,true))
for i=2,101 do objects[i]:Destroy() end
assert(_nv_live_count==1948)
objects[1].Touched:Fire(hit)
assert(#objects==2148 and _nv_live_count==2048 and #warnings==2)
''')

    def test_destroy_release_is_idempotent(self):
        self.run_luau('build a part\ndestroy the part', 'assert(_nv_live_count==0);objects[1]:Destroy();assert(_nv_live_count==0 and #warnings==0)')

    def test_property_diagnostics_distinguish_failures(self):
        self.run_luau('build a part called box\nwhen player touches box\nchange box property cancollide to true\nwait 1 seconds\ncolor box red\nend', '''
local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);objects[1]:Destroy();advance(1)
assert(#warnings==1 and string.find(warnings[1],"destroyed; cannot set Color",1,true))
local ok,message=pcall(function() _nv_write(42,"Color",{},7) end)
assert(not ok and string.find(message,"not a Roblox object",1,true))
ok,message=pcall(function() _nv_property(objects[1],"CanCollide",1,8) end)
assert(not ok and string.find(message,"must be boolean",1,true))
ok,message=pcall(function() _nv_property(objects[1],"Unknown",1,9) end)
assert(not ok and string.find(message,"Unsupported property",1,true))
''')

    def test_contact_end_filters_and_debounce(self):
        self.run_luau('build a part called box\nwhen player stops touching box\ndamage player by 2\nend','local _,_,h,hit=makePlayer();objects[1].TouchEnded:Fire({});objects[1].TouchEnded:Fire(hit);objects[1].TouchEnded:Fire(hit);assert(h.Health==98);advance(1);objects[1].TouchEnded:Fire(hit);assert(h.Health==96 and #warnings==0)')

    def test_numeric_program_runs_without_roblox(self):
        source='remember score as 0\naction add with n\nincrease score by n * 2\nend\ndo add with 3\nshow score'
        generated=compile_source(source)
        self.assertNotIn('GetService',generated)
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'plain.luau';file.write_text(generated+'\nassert(_nv_v1==6)',encoding='utf-8')
            result=subprocess.run([str(LUAU),str(file)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_action_call_budget_without_loops(self):
        actions=['action a0\nend']
        for index in range(1,5): actions.append('action a'+str(index)+'\n'+('do a'+str(index-1)+'\n')*10+'end')
        source='build a part called box\n'+'\n'.join(actions)+'\nwhen player touches box\ndo a4\nend'
        self.run_luau(source,'local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"10000 action calls",1,true))')

    def test_delivered_tour_bilingual_simulation(self):
        for name,language in [('language_tour','en'),('language_tour-ro','ro')]:
            with self.subTest(language=language):
                self.run_luau((ROOT/f'examples/{name}.nir').read_text(encoding='utf-8'), '''
assert(_nv_v1==3 and #objects==3 and objects[1].Material=="Neon")
assert(objects[2].Position[1]==-6 and objects[3].Position[1]==6)
for _,object in ipairs(objects) do assert(object.Parent==workspace and object.Anchored) end
local _,_,h,hit=makePlayer();objects[1].Touched:Fire(hit);assert(h.Health==98)
objects[1].TouchEnded:Fire(hit);assert(h.Health==99 and #warnings==0)
''',language)


class AssistanceTests(unittest.TestCase):
    def labels(self,source,language='en',cursor=None): return [c['label'] for c in assist(source,cursor,language)['completions']]

    def test_partial_commands_come_from_grammar(self):
        self.assertIn('remember',self.labels('reme'));self.assertIn('reține',self.labels('reț','ro'))
        self.assertNotIn('break',self.labels(''));self.assertNotIn('when',self.labels('repeat 2 times\n'))

    def test_comparison_phrase_at_caret(self):
        self.assertIn('greater than',self.labels('remember health as 100\nif health is gre'))
        self.assertIn('peste',self.labels('reține health ca 100\ndacă health este pe','ro'))

    def test_word_correction_range_and_optional_edit(self):
        source='remember health as 100\nincrease healt by 10'; result=assist(source)
        fix=next(c for c in result['completions'] if c['kind']=='correction')
        self.assertEqual(source[fix['start']:fix['end']],'healt')
        self.assertEqual(source[:fix['start']]+fix['insert_text']+source[fix['end']:],'remember health as 100\nincrease health by 10')
        self.assertIn('healt',source)

    def test_romanian_correction(self):
        result=assist('reține health ca 100\nmărește healt cu 10',language='ro')
        self.assertIn('health',[c['label'] for c in result['completions']]);self.assertIn('Ai vrut',result['completions'][0]['explanation'])

    def test_objects_actions_and_properties(self):
        self.assertIn('box',self.labels('build a part called box\ncolor bo'))
        self.assertIn('award',self.labels('action award\nend\ndo aw'))
        self.assertIn('transparency',self.labels('build a part called box\nchange box property tran'))
        self.assertIn('glass',self.labels('build a part called box\nchange box property material to gl'))

    def test_scope_and_future_declarations(self):
        source='if true\nremember hidden as 1\nend\nshow hi';self.assertNotIn('hidden',self.labels(source))
        self.assertNotIn('later',self.labels('show la\nremember later as 1',cursor=7))

    def test_typed_argument_suggestions(self):
        labels=self.labels('remember text as "hi"\nremember amount as 1\nincrease amount by ')
        self.assertIn('amount',labels);self.assertNotIn('text',labels);self.assertNotIn('true',labels)

    def test_operator_types_and_incomplete_expressions(self):
        labels=self.labels('remember amount as 1\nincrease amount by amount ')
        self.assertIn('*',labels);self.assertNotIn('greater than',labels);self.assertNotIn('and',labels)
        labels=self.labels('remember flag as true\nif flag ')
        self.assertIn('and',labels);self.assertNotIn('greater than',labels)
        labels=self.labels('build a part called box\nchange box property cancollide to ')
        self.assertIn('false',labels);self.assertNotIn('""',labels)
        self.assertIn('health',self.labels('remember health as 1\nshow (hea'))
        self.assertIn('health',self.labels('remember health as 1\nshow 1+hea'))
        self.assertIn('greater than',self.labels('remember health as 1\nif (health is gre'))
        for source in ['show "Hello','show "Hello\\"','show (1 +','show (1+2','if (true','reține text ca "Bună']:
            with self.subTest(source=source):
                self.assertFalse(any(d['severity']=='error' for d in assist(source,language='ro' if source.startswith('reține') else 'en')['diagnostics']))
        self.assertTrue(any(d['severity']=='error' for d in assist('show (1 @ 2')['diagnostics']))

    def test_ambiguous_references_rename_and_action_arity(self):
        self.assertNotIn('box',self.labels('build a part called box\nbuild a part called box\ncolor '))
        self.assertNotIn('the part',self.labels('build 2 parts\ncolor '))
        self.assertIn('box',self.labels('build a part\nname the part as box\ncolor bo'))
        self.assertIn('box',self.labels('build a part called box\ndestroy box\nbuild a part called box\ncolor bo'))
        self.assertNotIn('with',self.labels('action wave\nend\ndo wave '))
        self.assertNotIn('hit',self.labels('action hit\ndamage player by 1\nend\ndo '))
        self.assertIn('hit',self.labels('build a part called box\naction hit\ndamage player by 1\nend\nwhen player touches box\ndo '))

    def test_incomplete_statement_is_hint(self):
        result=assist('remember health as 100\nincrease health by ')
        self.assertFalse(any(d['severity']=='error' for d in result['diagnostics']))

    def test_missing_end_and_bad_structure(self):
        self.assertTrue(any(d['code']=='unfinished' for d in assist('if true\nshow 1')['diagnostics']))
        self.assertTrue(any(d['severity']=='error' for d in assist('otherwise')['diagnostics']))

    def test_misspelled_command_and_wrong_type(self):
        self.assertIn('increase',self.labels('remember health as 1\nincrese health by 1'))
        self.assertTrue(any(d['code']=='type_mismatch' for d in assist('remember flag as true\nincrease flag by 1')['diagnostics']))

    def test_middle_word_edit_does_not_replace_line(self):
        source='remember health as 1\nincrease hea by 10';cursor=source.index('hea by')+3
        item=next(c for c in assist(source,cursor)['completions'] if c['label']=='health')
        self.assertEqual(source[item['start']:item['end']],'hea')
        for suffix in [')',') * 2','+1']:
            source='remember health as 1\nshow (hea'+suffix;cursor=source.index('(hea')+4
            item=next(c for c in assist(source,cursor)['completions'] if c['label']=='health')
            self.assertEqual(source[item['start']:item['end']],'hea')
            self.assertEqual(source[item['end']:],suffix)

    def test_comments_do_not_get_suggestions(self): self.assertEqual(self.labels('# remember '),[])

    def test_example_languages_compile(self):
        for language in ['en','ro']: compile_ir(example(language),language)

    def test_cursor_and_size_validation(self):
        with self.assertRaises(ValueError): assist('',1)
        with self.assertRaises(ValueError): assist('x'*1_048_577)


class EditorServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=create_server(0);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.base=f'http://127.0.0.1:{cls.server.server_port}'
    @classmethod
    def tearDownClass(cls): cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def post(self,path,data,origin=None):
        request=Request(self.base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json',**({'Origin':origin} if origin else {})})
        with urlopen(request,timeout=5) as response: return json.load(response)
    def test_static_editor(self):
        for path in ['/','/editor.js','/editor.css']:
            with urlopen(self.base+path) as response:self.assertEqual(response.status,200)
    def test_api_and_utf16_ranges(self):
        source='remember text as "😀"\nremember health as 1\nincrease healt by 10'
        data=self.post('/api/assist',dict(source=source,cursor=len(source.encode('utf-16-le'))//2))
        fix=next(c for c in data['completions'] if c['kind']=='correction')
        self.assertEqual(fix['start'],len(source[:source.index('healt by')].encode('utf-16-le'))//2)
    def test_compilation_endpoint(self): self.assertIn('Instance.new',self.post('/api/compile',dict(source='build a part'))['luau'])
    def test_bad_requests_and_cross_origin(self):
        for data,origin in [(dict(source=1),None),(dict(source='',cursor=-1),None),(dict(source=''), 'https://example.com')]:
            with self.subTest(data=data,origin=origin),self.assertRaises(HTTPError): self.post('/api/assist',data,origin)
