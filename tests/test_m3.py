"""M3 compiler and standalone Luau simulations. No Studio execution claim."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import re
import unicodedata
from nirvana import ir
from nirvana.compiler import compile_ir, compile_source
from nirvana.diagnostics import NirvanaError

ROOT = Path(__file__).resolve().parents[1]
LUAU = ROOT / '.tools/luau/luau.exe'
COMPILER = ROOT / '.tools/luau/luau-compile.exe'


class DiagnosticMixin:
    def error(self, source, code):
        with self.assertRaises(NirvanaError) as caught: compile_ir(source)
        self.assertEqual(caught.exception.diagnostic.code,code)


class InstanceTests(DiagnosticMixin,unittest.TestCase):
    def test_every_supported_class_uses_registry_and_stable_ids(self):
        from nirvana.instances import CLASSES
        for class_ in CLASSES:
            p=compile_ir(f'create instance {class_} named object')
            self.assertEqual((p.operations[0].id,p.operations[0].kind),('obj1',class_))

    def test_name_property_preserves_identity_and_strings_are_not_replaced(self):
        p=compile_ir('create instance string value named data\nchange data property value to "create a folder named adaugă"\nchange data property name to "new data"\nput "new data" inside workspace')
        self.assertEqual(p.operations[2].value.value,'create a folder named adaugă')
        self.assertEqual(p.operations[4].ids,('obj1',))

    def test_bilingual_instances_and_parenting(self):
        en = 'create instance folder named GameData\ncreate instance int value named Score\nchange Score property value to 0\nput Score inside GameData'
        ro = 'creează obiect folder numit GameData\ncreează obiect valoare întreagă numit Score\nschimbă Score proprietatea valoare la 0\ninclude Score în GameData'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        self.assertEqual(ir.trace(compile_ir(ro,'ro')),ir.trace(compile_ir(ro.replace('ă','a').replace('î','i'),'ro')))

    def test_part_ordinals_ignore_other_instances(self):
        p = compile_ir('create instance folder named data\ncreate a part named pad\nanchor part number 1\ncolor all parts red')
        anchor = next(o for o in p.operations if isinstance(o,ir.SetProperty) and o.property=='Anchored')
        self.assertEqual(anchor.ids,('obj2',))

    def test_unsafe_or_incompatible_properties_rejected(self):
        for suffix,code in [('anchor data','instance_property'),('change data property value to 1','instance_property'),('change data property source to "x"','property_name')]:
            self.error('create instance folder named data\n'+suffix,code)
        self.error('create instance Script named s','instance_class')
        self.error('create instance int value named n\nchange n property value to 1.5','property_value')
        self.error('create instance bool value named n\nchange n property value to 1','type_mismatch')
        self.error('create instance string value named n\nchange n property value to false','type_mismatch')

    def test_parent_validation_and_scope(self):
        self.error('create instance folder named f\nput f inside f','instance_parent')
        self.error('create instance int value named n\ncreate instance folder named f\nput f inside n','instance_parent')
        self.error('if true\ncreate instance folder named f\nend\nput f inside workspace','unknown_reference')

    def test_all_instances_consume_static_budget(self):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir('repeat 3 times\ncreate instance folder named f\nend',limits={'creations':2})
        self.assertEqual(caught.exception.diagnostic.code,'resource_limit')

    def test_find_ir_and_alias(self):
        p = compile_ir('find folder named GameData in serverstorage as data\nname data as renamed')
        self.assertEqual((p.operations[0].kind,p.operations[0].container),('Folder','serverstorage'))
        self.assertEqual(p.operations[1].ids,('obj1',))


class LuauHostMixin:
    def run_luau(self, source, assertions, setup='', limits=None, language='en'):
        host=(ROOT/'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.luau'
            path.write_text(host+'\n'+setup+'\n'+compile_source(source,language,limits=limits)+'\n'+assertions,encoding='utf-8')
            syntax=subprocess.run([str(COMPILER),'--null',str(path)],capture_output=True,text=True,timeout=20)
            self.assertEqual(syntax.returncode,0,syntax.stderr)
            run=subprocess.run([str(LUAU),str(path)],capture_output=True,text=True,timeout=20)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class InstanceRuntimeTests(LuauHostMixin,unittest.TestCase):

    def test_typed_values_parenting_and_recursive_destruction(self):
        self.run_luau('create instance folder named f\ncreate instance int value named n\nchange n property value to 7\nput n inside f\nput f inside serverstorage', '''
assert(objects[1].Parent == serverStorage and objects[2].Parent == objects[1] and objects[2].Value == 7)
objects[1]:Destroy(); assert(_nv_live_count == 0 and objects[2].destroyed)
''')

    def test_find_existing_without_creation_or_default_reparent(self):
        self.run_luau('find folder named existing in replicatedstorage as data\ncreate instance bool value named flag\nchange flag property value to true\nput flag inside data', '''
assert(#objects == 1 and objects[1].Parent == found and objects[1].Value == true)
assert(found.Parent == replicatedStorage and _nv_ctx.created == 1)
''',setup='local found = newInstance("Folder"); found.Name = "existing"; found.Parent = replicatedStorage')

    def test_missing_wrong_and_duplicate_lookup_errors(self):
        # Test helper errors without masking generated initialization failures.
        self.run_luau('create instance folder named f\nfind folder named f in workspace as data', '''
local ok, message = pcall(function() _nv_find(workspace,"missing","Folder",99) end)
assert(not ok and string.find(message,"not found",1,true))
local duplicate = newInstance("Folder"); duplicate.Name = "f"; duplicate.Parent = workspace
assert(not pcall(function() _nv_find(workspace,"f","Folder",99) end))
assert(not pcall(function() _nv_find(workspace,"f","Part",99) end))
''', setup='local original = newInstance("Folder"); original.Name = "f"; original.Parent = workspace')

    def test_runtime_integer_and_cycle_guards(self):
        self.run_luau('create instance folder named f\ncreate instance folder named g\ncreate instance int value named n\nchange n property value to 1\nput g inside f', '''
assert(not pcall(function() _nv_parent(objects[1],objects[2],88) end))
assert(not pcall(function() _nv_typed_property(objects[3],"IntValue","Value",1.5,"number",-1000000,1000000,true,89) end))
objects[1]:Destroy(); assert(not pcall(function() _nv_parent(objects[3],objects[1],90) end))
''')


PROMPT_EN = '''create a part named pad
move pad to 0 0 0
anchor pad
attach an interaction prompt to pad
set interaction key of pad to E
configure prompt on pad property actiontext to "Press"
configure prompt on pad property objecttext to "Score button"
configure prompt on pad property holdduration to 0.2
configure prompt on pad property maxactivationdistance to 12
remember presses as 0
when player interacts with pad
increase presses by 1
end'''
PROMPT_RO = '''creează o piesă numită pad
mută pad la 0 0 0
ancorează pad
atașează o interacțiune la pad
setează tasta interacțiunii pentru pad la E
configurează interacțiunea pentru pad proprietatea textacțiune la "Press"
configurează interacțiunea pentru pad proprietatea textobiect la "Score button"
configurează interacțiunea pentru pad proprietatea durată la 0.2
configurează interacțiunea pentru pad proprietatea distanță la 12
reține presses ca 0
când jucătorul interacționează cu pad
mărește presses cu 1
sfârșit'''


class PromptTests(DiagnosticMixin,unittest.TestCase):
    def test_invalid_line_diagnostic_survives_new_grammar_fields(self):
        self.error('fly house','syntax')
    def test_prompt_language_parity(self):
        self.assertEqual(ir.trace(compile_ir(PROMPT_EN)),ir.trace(compile_ir(PROMPT_RO,'ro')))

    def test_prompt_parents_and_duplicates(self):
        self.error('create instance folder named f\nattach an interaction prompt to f','prompt_target')
        self.error('create a part named pad\nwhen player interacts with pad\nend','prompt_target')
        self.error('create a part named pad\nattach an interaction prompt to pad\nattach a prompt to pad','prompt_duplicate')
        self.error(PROMPT_EN+'\nwhen player interacts with pad\nend','event_duplicate')
        self.error('create instance proximity prompt named p\nplace p in workspace','instance_parent')

    def test_prompt_property_limits(self):
        prefix='create a part named pad\nattach a prompt to pad\n'
        for instruction,code in [('set interaction key of pad to F12','prompt_key_value'),('configure prompt on pad property holdduration to -1','property_value'),('configure prompt on pad property maxactivationdistance to 101','property_value'),('configure prompt on pad property actiontext to 5','type_mismatch')]:
            self.error(prefix+instruction,code)
        self.error(prefix+'create instance proximity prompt named p\nchange p property keyboardkeycode to ß','prompt_key_value')

    def test_prompt_emit_only_required_helpers(self):
        code=compile_source(PROMPT_EN)
        self.assertIn('"Triggered"',code)
        self.assertIn('Enum.KeyCode.E',code)
        self.assertNotIn('local function _nv_damage',code)
        self.assertNotIn('local function _nv_player_from_hit',code)


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class PromptRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_prompt_invocation_creation_loop_and_call_budgets(self):
        prefix='create a part named pad\nmove pad to 0 0 0\nattach a prompt to pad\nremember count as 3\n'
        self.run_luau(prefix+'action allocate\ncreate instance folder named effect\nend\nwhen player interacts with pad\nrepeat count times\ndo allocate\nend\nend', '''
local a=makePlayer();objects[2].Triggered:Fire(a)
assert(#objects==4 and #warnings==1 and string.find(warnings[1],"creations",1,true))
local b=makePlayer();objects[2].Triggered:Fire(b)
assert(#objects==6 and #warnings==2)
''',limits={'creations':2})
        for setting,body in [('loop_iterations','show 1'),('action_calls','do work')]:
            with self.subTest(setting=setting):
                self.run_luau(prefix+'action work\nend\nwhen player interacts with pad\nrepeat count times\n'+body+'\nend\nend',f'local a=makePlayer();objects[2].Triggered:Fire(a);assert(#warnings==1 and string.find(warnings[1],"{setting}",1,true))',limits={setting:2})

    def test_prompt_configuration_and_repeated_player_events(self):
        self.run_luau(PROMPT_EN, '''
local prompt=objects[2]
assert(prompt.Parent==objects[1] and prompt.KeyboardKeyCode==Enum.KeyCode.E)
assert(prompt.ActionText=="Press" and prompt.ObjectText=="Score button" and prompt.HoldDuration==0.2 and prompt.MaxActivationDistance==12)
local a=makePlayer(); local b=makePlayer()
prompt.Triggered:Fire(a); prompt.Triggered:Fire(a); prompt.Triggered:Fire(b)
assert(_nv_v1==2); advance(1); prompt.Triggered:Fire(a); assert(_nv_v1==3)
assert(#warnings==0)
''')

    def test_invalid_player_disabled_distant_and_destroyed_sources(self):
        self.run_luau(PROMPT_EN, '''
local prompt=objects[2]
prompt.Triggered:Fire({}); local npc=makePlayer(false); npc.Parent=nil; prompt.Triggered:Fire(npc)
local a,c,h,root=makePlayer(); h.Health=0; prompt.Triggered:Fire(a); h.Health=100
root.Position=Vector3.new(100,0,0); prompt.Triggered:Fire(a); root.Position=Vector3.new(0,0,0)
prompt.Enabled=false; prompt.Triggered:Fire(a); prompt.Enabled=true
assert(_nv_v1==0); objects[1]:Destroy(); prompt.Triggered:Fire(a)
assert(_nv_v1==0 and _nv_connection_count==0 and prompt.Triggered:Count()==0)
''')

    def test_callback_failure_releases_per_player_lock(self):
        self.run_luau(PROMPT_EN.replace('increase presses by 1','show 1 / presses'), '''
local a=makePlayer(); objects[2].Triggered:Fire(a); assert(#warnings==1)
objects[2].Triggered:Fire(a); assert(#warnings==1); advance(1)
objects[2].Triggered:Fire(a); assert(#warnings==2)
''')

    def test_connections_are_deduplicated_and_bounded(self):
        self.run_luau(PROMPT_EN, '''
local prompt=objects[2]; local n=_nv_connection_count
assert(not pcall(function() _nv_connect(prompt,"Triggered",function() error("duplicate") end,99) end))
assert(_nv_connection_count==n and prompt.Triggered:Count()==1)
local ok,message=pcall(function()
 for _=1,260 do _nv_watch(newInstance("Folder"),77) end
end)
assert(not ok and string.find(message,"256",1,true))
''')


def score_source(language='en'):
    return (ROOT/'examples'/('interactive_score_button'+('-ro' if language=='ro' else '')+'.nir')).read_text(encoding='utf-8')


class LeaderstatTests(DiagnosticMixin,unittest.TestCase):
    def test_all_m3_romanian_commands_accept_no_diacritics_and_synonyms(self):
        from nirvana.language_pack import load_pack
        from nirvana.m3_pack import SCHEMAS
        from nirvana.parser import recognized, words
        for language in ('en','ro'):
            pack=load_pack(language)
            for op in SCHEMAS:
                definition=pack.commands[op]
                source=definition.examples[0]
                expected=ir.trace(compile_ir(source,language))
                if language=='ro':
                    ascii_source=''.join(c for c in unicodedata.normalize('NFD',source) if not unicodedata.combining(c))
                    self.assertEqual(ir.trace(compile_ir(ascii_source,language)),expected)
                for line in source.splitlines():
                    matched=recognized(words(line),pack)
                    if len(matched)!=1 or matched[0][0].op!=op: continue
                    values=matched[0][1]
                    formatted={k:' '.join(('"'+w.text+'"') if w.quoted else w.text for w in v) if isinstance(v,tuple) else '"'+v+'"' if isinstance(v,str) and (' ' in v or k in {'name','alias'}) else v for k,v in values.items()}
                    for form in definition.forms:
                        # Different signature shapes need their own programs:
                        # a no-input/no-result header cannot replace a typed
                        # result header while keeping its body and calls.
                        if form.defaults!=matched[0][0].defaults or {t for t in form.tokens if t.startswith('{')}!={t for t in matched[0][0].tokens if t.startswith('{')}:
                            continue
                        with self.subTest(language=language,operation=op,form=form.pattern):
                            self.assertEqual(ir.trace(compile_ir(source.replace(line,form.pattern.format(**formatted),1),language)),expected)

    def test_m3_helper_dependency_closure(self):
        from nirvana.backends.roblox_runtime import HELPERS, select_helpers
        from nirvana.backends.m3_runtime import HELPERS as M3
        aliases={'_nv_stats_started':'_nv_stats','_nv_connection_count':'_nv_connections'}
        globals_=set(HELPERS)|set(M3)|set(aliases)|{'_nv_ro','_nv_limits'}
        for name,helper in M3.items():
            closure=dict(select_helpers([name]))
            for symbol in set(re.findall(r'\b_nv_\w+\b',helper.source))&globals_:
                self.assertIn(aliases.get(symbol,symbol),closure)

    def test_integrated_score_button_ir_parity(self):
        self.assertEqual(ir.trace(compile_ir(score_source())),ir.trace(compile_ir(score_source('ro'),'ro')))

    def test_player_scope_types_and_definitions(self):
        self.error('create a leaderboard stat named Score starting at 0\nincrease player stat Score by 10','player_scope')
        self.error('create a part named pad\nwhen player touches pad\nincrease player stat Missing by 1\nend','stat_unknown')
        for source in ['create a leaderboard stat named Score starting at 0.5','repeat 1 times\ncreate a leaderboard stat named Score starting at 0\nend','create a leaderboard stat named Score starting at 0\ncreate a leaderboard stat named Score starting at 1']:
            self.error(source,'stat_definition')
        self.error('create a leaderboard stat named Score starting at 0\naction award\nincrease player stat Score by 1\nend\ndo award','player_scope')
        self.error(score_source().replace('by 10','by 0.5'),'stat_definition')

    def test_stat_read_action_has_player_requirement(self):
        self.error('create a leaderboard stat named Score starting at 0\naction read\nread player\'s Score into n\nshow n\nend\ndo read','player_scope')


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class LeaderstatRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_delayed_prompt_damage_checks_source_and_character(self):
        source=score_source().replace('increase player stat Score by 10','wait 2 seconds\n    damage player by 10')
        self.run_luau(source, '''
local a,_,humanoid=makePlayer();objects[2].Triggered:Fire(a);objects[2].Enabled=false;advance(2)
assert(humanoid.Health==100 and #warnings==0)
''')

    def test_conflicting_leaderstats_and_adopted_existing_value(self):
        self.run_luau('create a leaderboard stat named Score starting at 0', '''
assert(score.Value==25 and #folder:GetChildren()==1)
local wrong=makePlayer();local f=newInstance("StringValue");f.Name="leaderstats";f.Parent=wrong
assert(not pcall(function() _nv_stat_init(wrong,{steps=0},77) end))
''',setup='local existing=makePlayer();local folder=newInstance("Folder");folder.Name="leaderstats";folder.Parent=existing;local score=newInstance("IntValue");score.Name="Score";score.Value=25;score.Parent=folder')
    def test_existing_joining_players_and_multiplayer_accumulation(self):
        self.run_luau(score_source(), '''
local prompt=objects[2]
local function score(player) return player:FindFirstChild("leaderstats"):FindFirstChild("Score").Value end
assert(score(existing)==0)
local a=makePlayer();local b=makePlayer()
assert(score(a)==0 and score(b)==0)
prompt.Triggered:Fire(a);prompt.Triggered:Fire(b);assert(score(a)==10 and score(b)==10 and score(existing)==0)
for _=1,3 do advance(1);prompt.Triggered:Fire(a) end
assert(score(a)==40 and score(b)==10)
assert(#a:GetChildren()==1 and #a:FindFirstChild("leaderstats"):GetChildren()==1)
assert(players.PlayerAdded:Count()==1 and players.PlayerRemoving:Count()==1 and #warnings==0)
''',setup='local existing=makePlayer()')

    def test_respawn_departure_rejoin_and_live_capacity(self):
        self.run_luau(score_source(), '''
local prompt=objects[2];local a=makePlayer()
local function score(player) return player:FindFirstChild("leaderstats"):FindFirstChild("Score").Value end
prompt.Triggered:Fire(a);assert(score(a)==10)
respawnPlayer(a);advance(1);prompt.Triggered:Fire(a);assert(score(a)==20)
local before=_nv_live_count;leavePlayer(a);assert(_nv_live_count==before-2)
prompt.Triggered:Fire(a);assert(a:FindFirstChild("leaderstats")==nil)
local rejoined=makePlayer();assert(score(rejoined)==0)
assert(#warnings==0)
''')

    def test_delayed_old_context_and_destroyed_prompt_cannot_award(self):
        self.run_luau(score_source().replace('increase player stat Score by 10','wait 2 seconds\n    increase player stat Score by 10'), '''
local prompt=objects[2];local a=makePlayer();local b=makePlayer();local c=makePlayer()
prompt.Triggered:Fire(a);prompt.Triggered:Fire(b);prompt.Triggered:Fire(c)
respawnPlayer(a);leavePlayer(b);prompt:Destroy();advance(2)
assert(a:FindFirstChild("leaderstats"):FindFirstChild("Score").Value==0)
assert(c:FindFirstChild("leaderstats"):FindFirstChild("Score").Value==0)
assert(#warnings==0)
''')

    def test_read_set_increase_decrease_reset_and_numeric_stats(self):
        source='''create a numeric leaderboard stat named Time starting at 0.5
create a leaderboard stat named Score starting at 2
create a part named pad
when player touches pad
set player stat Score to 7
increase player stat Score by 4
decrease player stat Score by 1
read player's Score into result
show result * 2
reset player stat Score
increase player stat Time by 0.25
end'''
        self.run_luau(source, '''
local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit)
local folder=a:FindFirstChild("leaderstats")
assert(folder:FindFirstChild("Score").Value==2 and folder:FindFirstChild("Time").Value==0.75)
_nv_stat_init(a,{steps=0},99);assert(folder:FindFirstChild("Time").Value==0.75)
assert(#folder:GetChildren()==2 and #warnings==0)
''')

    def test_stat_initialization_obeys_creation_budget(self):
        self.run_luau('create a leaderboard stat named Score starting at 0', '''
local a=makePlayer();assert(#warnings==1 and string.find(warnings[1],"creations",1,true))
assert(a:FindFirstChild("leaderstats") and not a:FindFirstChild("leaderstats"):FindFirstChild("Score"))
''',limits={'creations':1})

    def test_fractional_and_overflow_modifications_are_rejected(self):
        source=score_source().replace('increase player stat Score by 10','remember amount as 0.5\n    increase player stat Score by amount')
        self.run_luau(source, '''
local a=makePlayer();objects[2].Triggered:Fire(a)
local stat=a:FindFirstChild("leaderstats"):FindFirstChild("Score")
assert(stat.Value==0 and #warnings==1)
stat.Value=1000000;advance(1);objects[2].Triggered:Fire(a);assert(stat.Value==1000000)
''')


class M3EditorTests(unittest.TestCase):
    def test_typed_and_bilingual_completion(self):
        from nirvana.assistance import assist
        for source,language,label in [('create instance f','en','folder'),('creează obiect valoare î','ro','întreagă')]:
            self.assertIn(label,[c['label'] for c in assist(source,language=language)['completions']])
        result=assist('create instance folder named data\nchange data property ')
        self.assertEqual([c['label'] for c in result['completions']],['name'])
        result=assist('create instance int value named n\nremember text as "hello"\nchange n property value to ')
        labels=[c['label'] for c in result['completions']]
        self.assertIn('0',labels);self.assertNotIn('false',labels);self.assertNotIn('text',labels)

    def test_class_correction_and_property_error_ranges(self):
        from nirvana.assistance import assist
        source='create instance foledr named data';result=assist(source)
        correction=next(c for c in result['completions'] if c['kind']=='correction' and c['label']=='folder')
        self.assertEqual(source[correction['start']:correction['end']],'foledr')
        compile_ir(source[:correction['start']]+correction['insert_text']+source[correction['end']:])
        source='create instance folder named data\nchange data property transparency to 1'
        d=next(d for d in assist(source)['diagnostics'] if d['severity']=='error')
        self.assertEqual(source[d['start']:d['end']],'transparency')

    def test_stats_are_offered_only_in_player_context(self):
        from nirvana.assistance import assist
        prefix='create a leaderboard stat named Score starting at 0\n'
        result=assist(prefix+"increase player stat S")
        self.assertFalse(result['completions'])
        result=assist(prefix+'create a part named pad\nwhen player touches pad\nincrease player stat S')
        self.assertIn('Score',[c['label'] for c in result['completions']])

    def test_browser_score_examples_are_equivalent(self):
        from nirvana.editor_server import example
        self.assertEqual(ir.trace(compile_ir(example('en','score'))),ir.trace(compile_ir(example('ro','score'),'ro')))
        for language in ('en','ro'):
            self.assertIn('_nv_stat_define',compile_source(example(language,'score'),language))

    def test_folders_receive_no_part_position_or_anchor_advice(self):
        from nirvana.assistance import assist
        self.assertFalse(assist('create instance folder named data')['diagnostics'])
