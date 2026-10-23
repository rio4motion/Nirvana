import copy
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from nirvana import ir
from nirvana.assistance import assist
from nirvana.compiler import compile_ir, compile_source
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import load_pack, from_dict, PackError
from nirvana.parser import words, recognized
from nirvana.resource_config import resource_limits, ResourceLimits, HARD_MAXIMUMS
from nirvana.cli import main
from tools.build_catalog import sample

ROOT=Path(__file__).resolve().parents[1]


class IntelligenceTests(unittest.TestCase):
    def test_every_registered_form_preserves_canonical_meaning(self):
        for lang in ('en','ro'):
            pack=load_pack(lang)
            for rule in pack.recognition_rules:
                slots={t for t in rule.tokens if t.startswith('{')}
                base=next(r for r in pack.rules if r.op==rule.op and r.defaults==rule.defaults and {t for t in r.tokens if t.startswith('{')}==slots)
                with self.subTest(language=lang,form=rule.pattern):
                    self.assertEqual(ir.trace(compile_ir(sample(pack,rule.op,rule.pattern),lang)),ir.trace(compile_ir(sample(pack,base.op,base.pattern),lang)))

    def test_metadata_covers_both_languages_and_examples_compile(self):
        en,ro=load_pack(),load_pack('ro')
        self.assertEqual(set(en.commands),{r.op for r in en.rules})
        self.assertEqual(set(en.commands),set(ro.commands))
        for op,command in en.commands.items():
            self.assertEqual(command.semantic_id,ro.commands[op].semantic_id)
            for pack in (en,ro):
                definition=pack.commands[op]
                self.assertTrue(definition.description and definition.category and definition.concept)
                for example in definition.examples: compile_ir(example,pack=pack)

    def test_equivalent_creation_sentences(self):
        cases=['create a part named "Block"','build a part called "Block"','make part named "Block"','spawn a part called "Block"','  CREATE   A PART NAMED "Block"; # hello']
        expected=ir.trace(compile_ir(cases[0]))
        for source in cases: self.assertEqual(ir.trace(compile_ir(source)),expected)

    def test_romanian_grammar_and_diacritics(self):
        expected=ir.trace(compile_ir('create a part named "Bloc"\nmove Bloc to 0 5 0\nanchor Bloc'))
        for verb in ('creează','construiește','fă','creeaza','construieste','fa'):
            source=f'{verb} o piesa denumita "Bloc"\nseteaza pozitia Bloc la 0, 5, 0\nfixeaza Bloc'
            self.assertEqual(ir.trace(compile_ir(source,'ro')),expected)

    def test_identifiers_keep_diacritics_and_strings_keep_meaning(self):
        source='retine înălțime ca 1\nretine inaltime ca 2\narata înălțime\narata inaltime\narata "fals"'
        p=compile_ir(source,'ro');self.assertNotEqual(p.operations[0].variable.id,p.operations[1].variable.id)
        self.assertEqual(p.operations[-1].value,ir.Literal('fals','string'))
        with self.assertRaises(NirvanaError): compile_ir('retine adevarat ca 1','ro')
        for name in ('box,blue','box.','box;'):
            program=compile_ir(f'build a part called {name}\nanchor {name}')
            self.assertEqual(next(op.value for op in program.operations if isinstance(op,ir.SetProperty) and op.property=='Name'),name)
        # A terminator can still follow a reference when no exact punctuated
        # object name exists. Exact old aliases take precedence.
        compile_ir('build a part called box\nanchor box.')

    def test_arithmetic_and_comparison_words(self):
        en='store score as (2 plus 3) multiplied by 4\nif score is bigger than 10\nprint score\nelse if score equals 0\nlog "zero"\nfinish'
        ro='memoreaza score ca (2 plus 3) inmultit cu 4\ndaca score este mai mare decat 10\nscrie score\nsau daca score este egal 0\nsfarsit'
        for source,lang in ((en,'en'),(ro,'ro')): compile_ir(source,lang)

    def test_duplicate_meaning_bilingual_edits_compile(self):
        for lang,source in [('en','create build a part named "Block"'),('ro','creeaza construieste o piesa numita "Bloc"')]:
            with self.assertRaises(NirvanaError) as caught: compile_ir(source,lang)
            d=caught.exception.diagnostic;self.assertEqual(d.code,'duplicate_meaning');self.assertEqual(len(d.corrections),2)
            result=assist(source,language=lang);self.assertEqual(result['diagnostics'][0]['severity'],'error')
            for edit in d.corrections: compile_ir(source[:edit['start']]+edit['insert_text']+source[edit['end']:],lang)

    def test_duplicate_meaning_does_not_change_context_or_strings(self):
        for source in ['create a part named "create build"\ncreate a part named "Other"','remember x as 1\nset x to 2\nchange x to 3','create a part named box\nanchor box\nunanchor box','create a part named box\nset box property transparency to 0.5']:
            compile_ir(source)
        with self.assertRaises(NirvanaError) as caught: compile_ir('create destroy a part')
        self.assertNotEqual(caught.exception.diagnostic.code,'duplicate_meaning')

    def test_context_specific_guide_never_equates_opposites(self):
        for text,expected,excluded in [('anchor box','fix','unanchor'),('unanchor box','unfix','anchor')]:
            guide=assist('create a part named box\n'+text)['guide']
            self.assertIn(expected,guide['alternatives']);self.assertNotIn(excluded,guide['alternatives'])

    def test_partial_statements_offer_guidance_but_do_not_compile(self):
        for lang,text in [('en','create a'),('ro','creeaza o')]:
            with self.assertRaises(NirvanaError): compile_ir(text,lang)
            result=assist(text,language=lang)
            self.assertTrue(result['completions']);self.assertFalse(any(d['severity']=='error' for d in result['diagnostics']))
            self.assertIn('part' if lang=='en' else 'piesă',result['completions'][0]['insert_text'])

    def test_no_duplicate_synonym_entries_when_starting_statement(self):
        items=assist('')['completions'];ids=[c['guide']['semantic_id'] for c in items if c['guide']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertIn('create',[c['label'] for c in items])
        colors=[c for c in assist('col')['completions'] if c['guide'] and c['guide']['semantic_id']=='object.color']
        self.assertEqual(len(colors),1);self.assertEqual(colors[0]['label'],'color')
        self.assertIn('colour',[c['label'] for c in assist('colou')['completions']])

    def test_typed_synonym_completion_has_guide(self):
        result=assist('spa');item=next(c for c in result['completions'] if c['label']=='spawn')
        self.assertEqual(item['guide']['semantic_id'],'object.create');self.assertIn('build',item['guide']['alternatives'])

    def test_selected_expression_words_have_localized_definitions(self):
        for lang,source,word,meaning in [('en','remember n as 2 plus 3','plus','arithmetic.add'),('ro','retine flag ca adevarat','adevarat','value.true'),('en','if 2 is greater than 1\nend','is greater than','comparison.gt')]:
            start=source.index(word);guide=assist(source,start,lang,selection_end=start+len(word))['guide']
            self.assertEqual(guide['semantic_id'],meaning);self.assertTrue(guide['description'])

    def test_quoted_boolean_word_is_text_in_the_guide(self):
        source='show "false"';guide=assist(source,6,selection_end=11)['guide']
        self.assertEqual(guide['semantic_id'],'output.show')
        with self.assertRaises(NirvanaError): compile_ir('show 1..')

    def test_assistance_uses_the_selected_resource_configuration(self):
        source='repeat 12 times\ncreate 100 parts\nend'
        self.assertTrue(any(d['severity']=='error' for d in assist(source)['diagnostics']))
        self.assertFalse(any(d['severity']=='error' for d in assist(source,limits='advanced')['diagnostics']))

    def test_editor_port_cannot_be_shared_by_stale_instances(self):
        from nirvana.editor_server import create_server
        server=create_server(0)
        try:
            with self.assertRaises(OSError): create_server(server.server_port)
        finally: server.server_close()

    def test_unknown_word_range_and_correction(self):
        source='create a brick'
        result=assist(source);d=result['diagnostics'][0]
        self.assertEqual(source[d['start']:d['end']],'brick');self.assertIn('part',d['message'])
        self.assertTrue(any(c['insert_text']=='part' for c in d['corrections']))

    def test_unknown_synonym_and_unsupported_operation_rejected(self):
        for source in ['teleport a part named box','create a sound named music','add health by 5','increase a part named box','create build an unknown object']:
            with self.subTest(source=source),self.assertRaises(NirvanaError): compile_ir(source)

    def test_misspelling_of_new_verb_suggested(self):
        self.assertIn('spawn',[c['label'] for c in assist('spwan a part')['completions']])

    def test_ambiguous_registered_forms_rejected(self):
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['intelligence']['commands']['destroy']['forms'].append({'pattern':'build a part called {reference}','defaults':{}})
        pack=from_dict(data)
        with self.assertRaises(NirvanaError) as caught: compile_ir('build a part called box',pack=pack)
        self.assertEqual(caught.exception.diagnostic.code,'ambiguous_syntax')

    def test_invalid_definition_rejected(self):
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        for mutate in (lambda d:d['create'].update(semantic_id=d['destroy']['semantic_id']),lambda d:d['create']['forms'].append({'pattern':'invent {unsupported}','defaults':{}}),lambda d:d['create']['prefixes'].append({'from':'create','alternatives':['{name}']})):
            changed=copy.deepcopy(data);mutate(changed['intelligence']['commands'])
            with self.assertRaises(PackError): from_dict(changed)

    def test_position_literals_expressions_and_repeated_updates(self):
        p=compile_ir('store height as 2\ncreate a part named box\nset the position of box to -1.5, height + 2, (height * 3)\nposition box at height 2 -3.5')
        positions=[op for op in p.operations if isinstance(op,ir.DynamicProperty) and op.property=='Position']
        self.assertEqual(len(positions),2);self.assertIsInstance(positions[0].value[1],ir.Binary)
        code=compile_source('create a part named box\nposition box at -1.5, 2.25, 3')
        self.assertIn('Vector3.new(-1.5, 2.25, 3)',code)

    def test_invalid_position_expressions(self):
        for axes in ['1, 2','1, 2, 3, 4','1,,3','true, 2, 3','1, "two", 3','1000001, 2, 3','(1, 2), 3, 4']:
            with self.subTest(axes=axes),self.assertRaises(NirvanaError): compile_ir('create a part named box\nmove box to '+axes)

    def test_comma_coordinate_completions(self):
        source='remember height as 5\ncreate a part named box\nmove box to 0, hei'
        item=next(c for c in assist(source)['completions'] if c['label']=='height')
        self.assertEqual(source[item['start']:item['end']],'hei')

    def test_accentless_romanian_property_completion_uses_correct_type(self):
        source='retine number ca 0.5\nretine flag ca adevarat\ncreeaza o piesa numita box\nschimba box proprietatea transparenta la '
        labels=[c['label'] for c in assist(source,language='ro')['completions']]
        self.assertIn('number',labels);self.assertNotIn('flag',labels);self.assertNotIn('adevărat',labels)

    def test_literal_completions_respect_quantity_and_size_bounds(self):
        result=assist('remember quantity as 2\ncreate ')
        labels=[c['label'] for c in result['completions']]
        self.assertNotIn('0',labels);self.assertNotIn('quantity',labels);self.assertIn('1',labels)
        labels=[c['label'] for c in assist('create a part named box\nsize box to ')['completions']]
        self.assertNotIn('0',labels);self.assertIn('1',labels)

    def test_contextual_fixes_are_explicit_and_compile_bilingually(self):
        for lang,source in [('en','    create a part named box'),('ro','    creeaza o piesa numita box')]:
            result=assist(source,language=lang);self.assertEqual(source,source)
            advice=[d for d in result['diagnostics'] if d['severity'] in {'warning','suggestion'}]
            self.assertEqual({d['code'] for d in advice},{'part_position','part_anchor'})
            for d in advice:
                fix=d['corrections'][0];self.assertIn('\n    ',fix['insert_text'])
                compile_ir(source[:fix['start']]+fix['insert_text']+source[fix['end']:],lang)

    def test_context_does_not_duplicate_explicit_properties(self):
        for anchor in ('anchor','unanchor'):
            source=f'create a part named box\n{anchor} box\nmove box to 2 5 3'
            self.assertFalse(any(d.get('id') for d in assist(source)['diagnostics']))
        source='create a part named box\nif true\nmove box to 1 5 1\nanchor box\nend'
        self.assertFalse(any(d.get('id') for d in assist(source)['diagnostics']))

    def test_destroyed_and_loop_local_parts_not_falsely_reported(self):
        for source in ['create a part named box\ndestroy box','repeat 3 times\ncreate a part\nend']:
            self.assertFalse(any(d.get('id') for d in assist(source)['diagnostics']))

    def test_context_fingerprint_changes_only_with_relevant_code(self):
        source='create a part named box\nshow 1'
        one=next(d for d in assist(source)['diagnostics'] if d.get('id'))
        two=next(d for d in assist(source.replace('show 1','show 2'))['diagnostics'] if d.get('id'))
        three=next(d for d in assist(source+'\nsize box to 2 3 4')['diagnostics'] if d.get('id'))
        self.assertEqual(one['fingerprint'],two['fingerprint']);self.assertNotEqual(one['fingerprint'],three['fingerprint'])

    def test_tiny_touch_dimension_advice_is_optional(self):
        source='create a part named box\nsize box to 4 0.01 4\nwhen player touches box\nend'
        d=next(d for d in assist(source)['diagnostics'] if d['code']=='part_touch_size')
        self.assertEqual(d['severity'],'suggestion');self.assertEqual(d['corrections'],[])

    def test_resource_profiles_are_explicit_and_bounded(self):
        self.assertEqual(resource_limits().creations,1024);self.assertEqual(resource_limits('advanced').live_parts,16384)
        for value in [False,{'creations':0},{'creations':True},{'creations':HARD_MAXIMUMS['creations']+1},{'unknown':2},'unlimited']:
            with self.subTest(value=value),self.assertRaises(ValueError): resource_limits(value)
        for key,value in HARD_MAXIMUMS.items(): resource_limits({key:value})

    def test_static_limits_use_configuration(self):
        source='repeat 12 times\ncreate 100 parts\nend'
        with self.assertRaises(NirvanaError): compile_ir(source)
        compile_ir(source,limits='advanced')
        compile_ir('if false\n'+source+'\nend')
        with self.assertRaises(NirvanaError): compile_ir('create 3 parts',limits={'creations':2})

    def test_explicit_limits_apply_to_simple_programs(self):
        code=compile_source('create a part',limits={'live_parts':1})
        self.assertIn('live_parts = 1',code);self.assertIn('_nv_create',code)

    def test_cli_resource_profiles_and_json_overrides(self):
        with tempfile.TemporaryDirectory() as folder,redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            source=Path(folder)/'program.nir';source.write_text('repeat 12 times\ncreate 100 parts\nend',encoding='utf-8')
            self.assertEqual(main(['check',str(source),'--resource-profile','advanced']),0)
            config=Path(folder)/'limits.json';config.write_text('{"live_parts":2000}',encoding='utf-8')
            self.assertEqual(main(['build',str(source),'--resource-profile','advanced','--limits',str(config)]),0)
            self.assertIn('live_parts = 2000',source.with_suffix('.luau').read_text(encoding='utf-8'))
            before=source.with_suffix('.luau').read_bytes();config.write_text('{"creations":0}',encoding='utf-8')
            self.assertEqual(main(['build',str(source),'--limits',str(config)]),1)
            self.assertEqual(before,source.with_suffix('.luau').read_bytes())

    def test_metadata_contexts_cannot_offer_invalid_compiler_scopes(self):
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['intelligence']['commands']['action']['contexts']=[]
        with self.assertRaises(PackError): from_dict(data)

    def test_delivered_intelligence_examples_match_bilingually(self):
        en=(ROOT/'examples/language_intelligence.nir').read_text(encoding='utf-8')
        ro=(ROOT/'examples/language_intelligence-ro.nir').read_text(encoding='utf-8')
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))


@unittest.skipUnless((ROOT/'.tools/luau/luau.exe').is_file(),'Official Luau toolchain required')
class IntelligenceRuntimeTests(unittest.TestCase):
    def run_luau(self,source,assertions,language='en',limits=None):
        host=(ROOT/'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'test.luau';file.write_text(host+compile_source(source,language,limits=limits)+'\n'+assertions,encoding='utf-8')
            for tool,args in [('luau-compile.exe',['--null']),('luau.exe',[])]:
                result=subprocess.run([str(ROOT/'.tools/luau'/tool),*args,str(file)],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_synonyms_and_position_in_actions_and_loops(self):
        self.run_luau('store height as 2\nspawn a part named box\ndefine action rise with amount\nposition box at -1.5, height + amount, height * 3\nfinish\nloop 3 times\nrun rise with 4\nfinish','assert(objects[1].Position[1]==-1.5 and objects[1].Position[2]==6 and objects[1].Position[3]==6)')

    def test_romanian_synonyms_position_arithmetic(self):
        self.run_luau('memoreaza h ca 2\nconstruieste o piesa denumita box\nseteaza pozitia box la -1.5, h plus 3, h ori 4\nfixeaza box','assert(objects[1].Position[2]==5 and objects[1].Position[3]==8 and objects[1].Anchored)','ro')

    def test_custom_creation_budget_shared_by_nested_actions(self):
        source='create a part named trigger\nstore n as 3\naction produce\ncreate a part\nend\nwhen player touches trigger\nrepeat n times\ncall produce\nend\nend'
        self.run_luau(source,'local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#objects==3 and #warnings==1);assert(string.find(warnings[1],"maximum 2",1,true) and string.find(warnings[1],"creations",1,true))',limits={'creations':2})

    def test_custom_live_budget_and_destroy_release(self):
        source='create a part named trigger\nwhen player touches trigger\ncreate 2 parts\nend'
        self.run_luau(source,'local _,_,_,a=makePlayer();local _,_,_,b=makePlayer();objects[1].Touched:Fire(a);objects[1].Touched:Fire(b);assert(_nv_live_count==3 and #objects==3 and #warnings==1);objects[2]:Destroy();objects[3]:Destroy();advance(1);objects[1].Touched:Fire(a);assert(_nv_live_count==3 and #objects==5)',limits={'live_parts':3})

    def test_script_wide_rate_across_event_invocations(self):
        source='create a part named trigger\nwhen player touches trigger\ncreate 2 parts\nend'
        self.run_luau(source,'local _,_,_,a=makePlayer();local _,_,_,b=makePlayer();objects[1].Touched:Fire(a);objects[1].Touched:Fire(b);assert(#objects==3 and #warnings==1);advance(1);objects[1].Touched:Fire(b);assert(#objects==4 and #warnings==2);assert(string.find(warnings[2],"creation_rate",1,true))',limits={'creation_rate':1,'creation_burst':3})

    def test_custom_loop_and_action_budgets(self):
        self.run_luau('create a part named trigger\nwhen player touches trigger\nwhile true\ncontinue\nend\nend','local _,_,_,a=makePlayer();objects[1].Touched:Fire(a);assert(#warnings==1 and string.find(warnings[1],"maximum 2",1,true) and string.find(warnings[1],"loop_iterations",1,true))',limits={'loop_iterations':2})
        self.run_luau('create a part named trigger\naction work\nshow 1\nend\nwhen player touches trigger\nrepeat 3 times\ncall work\nend\nend','local _,_,_,a=makePlayer();objects[1].Touched:Fire(a);assert(#warnings==1 and string.find(warnings[1],"action_calls",1,true))',limits={'action_calls':2})

    def test_reusing_objects_does_not_spend_creation_budget(self):
        self.run_luau('create a part named trigger\nwhen player touches trigger\ncount i from 1 to 3\nposition trigger at 0, i + 2, 0\nend\nend','local _,_,_,a=makePlayer();local _,_,_,b=makePlayer();objects[1].Touched:Fire(a);objects[1].Touched:Fire(b);assert(#objects==1 and #warnings==0 and objects[1].Position[2]==5)',limits={'creations':1,'live_parts':1,'creation_burst':1})

    def test_failed_creation_does_not_charge_successful_usage(self):
        # Keep creation reachable in the generated function without allocating
        # before testing a failing Roblox constructor.
        self.run_luau('action make\ncreate a part\nend','local saved=Instance.new;Instance.new=function() error("failed") end;local ctx={};local tokens=_nv_tokens;local ok=pcall(function() _nv_create(ctx,"Part",1) end);assert(not ok and not ctx.created and _nv_tokens==tokens and _nv_live_count==0);Instance.new=saved')

    def test_advanced_profile_executes_more_than_beginner_allocation(self):
        self.run_luau('repeat 12 times\ncreate 100 parts\nend','assert(#objects==1200 and _nv_live_count==1200)',limits='advanced')

    def test_romanian_resource_error_reports_configuration(self):
        self.run_luau('creeaza o piesa numita trigger\nretine n ca 3\ncand jucatorul atinge trigger\nrepeta n ori\ncreeaza o piesa\nsfarsit\nsfarsit','local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"maxim 2",1,true) and string.find(warnings[1],"configurația",1,true))','ro',{'creations':2})

    def test_delivered_intelligence_examples_execute(self):
        for lang,name in [('en','language_intelligence'),('ro','language_intelligence-ro')]:
            source=(ROOT/f'examples/{name}.nir').read_text(encoding='utf-8')
            # This fixture explicitly supplies the whitelisted Neon enum.
            source_code='local Enum={Material={Neon="Neon"}}\n'
            host=(ROOT/'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8')
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'example.luau';path.write_text(host+source_code+compile_source(source,lang)+'\nassert(#objects==1 and objects[1].Position[2]==6 and objects[1].Anchored);local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==0)',encoding='utf-8')
                result=subprocess.run([str(ROOT/'.tools/luau/luau.exe'),str(path)],capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
