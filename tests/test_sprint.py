"""Continuation sprint: actual compiler and standalone Luau regression evidence."""
import json
import unittest
from nirvana.compiler import compile_ir,compile_source
from nirvana.language_pack import load_pack,from_dict
from nirvana.diagnostics import NirvanaError
from nirvana import ir
from test_m3 import LuauHostMixin,LUAU,COMPILER,ROOT


class SprintCompilerTests(unittest.TestCase):
    def test_player_dependent_action_through_collections_and_delays(self):
        prefix='create a leaderboard stat named Score starting at 0\naction award\nremember amounts as [1]\nfor each amount in amounts\nafter 0 seconds\nincrease player stat Score by amount\nend\nend\nend\n'
        self.error(prefix+'do award','player_scope')
        compile_ir(prefix+'create a part named pad\nwhen player touches pad\ndo award\nend')
        self.error('create a leaderboard stat named Score starting at 0\nfunction award with none returns number\nincrease player stat Score by 1\nreturn 1\nend','player_scope')
    def test_bundled_examples_catalog_and_interop_parity(self):
        from nirvana.editor_server import example
        from nirvana.backends.roblox_runtime import select_helpers
        from nirvana.backends.collection_runtime import HELPERS
        import re
        self.assertEqual(ir.trace(compile_ir(example('en','systems'))),ir.trace(compile_ir(example('ro','systems'),'ro')))
        en=(ROOT/'examples/interop_tour.nir').read_text(encoding='utf-8')
        ro=(ROOT/'examples/interop_tour-ro.nir').read_text(encoding='utf-8')
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        ordered=select_helpers(set(HELPERS))
        declared=set()
        for _,source in ordered:
            declared.update(re.findall(r'\b(?:local(?: function)?|function) (_nv_\w+)',source))
            declared.update(re.findall(r',\s*(_nv_\w+)\s*=',source))
        referenced=set(re.findall(r'\b_nv_\w+','\n'.join(source for _,source in ordered)))
        self.assertLessEqual(referenced,declared|{'_nv_limits','_nv_ro'})
    def test_interop_is_structured_typed_and_bilingual(self):
        en='create a part named "Score Button"\nremember ref as object("Score Button")\nremember result as method(ref,"IsA","BasePart")\nshow read_property(ref,"Color")\ninvoke method GetFullName on "Score Button" with none\nshow math_abs(-2) + string_length("abc")'
        ro='creeaza o piesa numita "Score Button"\nretine ref ca object("Score Button")\nretine result ca method(ref,"IsA","BasePart")\nafișează read_property(ref,"Color")\napeleaza metoda GetFullName pe "Score Button" cu nimic\nafișează math_abs(-2) + string_length("abc")'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        for source,code in [('show service("HttpService")','interop'),('create a part named Door\nshow method(object("Door"),"GetChildren")','interop'),('show method(service("Workspace"),"Destroy")','interop'),('create a part named Door\nshow read_property(object("Door"),"Source")','interop'),('show math_abs("2")','type_mismatch'),('show string_sub("abc",1)','function_arguments'),('show method(1,"Destroy")','interop'),('show loadstring("print(1)")','function_unknown')]:
            self.error(source,code)

    def test_interop_editor_values_and_optional_article_suggestions(self):
        from nirvana.assistance import assist
        choices=lambda s:[c['label'] for c in assist(s)['completions']]
        self.assertIn('math_abs(',choices('show math_a'))
        self.assertIn('distance',choices('remember distance as math_abs(-2)\nshow dist'))
        self.assertIn('Door',choices('create a part named Door\nanchor the '))
        self.assertIn('"Score Button"',choices('create a part named "Score Button"\nanchor the '))
        self.assertIn('tint',choices('create a part named pad\nremember tint as color of pad\ncolor pad ti'))
        self.assertIn('tint',choices('remember tint as rgb(1,2,3)\nshow ti'))
        self.assertNotIn('ref',choices('remember ref as object(1)\nshow '))

    def test_old_m3_language_pack_remains_loadable(self):
        from pathlib import Path
        from nirvana.expansion_pack import SCHEMAS,MESSAGES
        data=json.loads((ROOT/'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['rules']=[r for r in data['rules'] if r['op'] not in SCHEMAS]
        for op in SCHEMAS:data['intelligence']['commands'].pop(op,None);data['diagnostics'].pop('action_'+op,None)
        for message in MESSAGES:data['diagnostics'].pop(message,None)
        pack=from_dict(data)
        self.assertTrue(compile_source('create a part named Door\nanchor Door',pack=pack))
        data['logic']['syntax'].pop('nil',None)
        self.assertTrue(compile_source('remember nil as 1\nshow nil',pack=from_dict(data)))
        with self.assertRaises(NirvanaError) as caught:compile_ir('show unknown_function()',pack=from_dict(data))
        self.assertEqual(caught.exception.diagnostic.code,'expression')

    def test_natural_forms_articles_and_quoted_names(self):
        compile_ir('creeaza o piesa numita Door\nretine originalColor ca culoarea lui Door\ncoloreaza Door in originalColor','ro')
        rgb=compile_ir('creeaza o piesa numita Door\ncoloreaza Door rgb 1 2 3','ro')
        self.assertTrue(any(isinstance(o,ir.SetProperty) and o.property=='Color' and o.value==(1,2,3) for o in rgb.operations))
        expected=ir.trace(compile_ir('create a part named Door\ncolor Door red\nanchor Door\nmove Door to 0, 5, 0'))
        for create in ['create part Door','make a part called Door']:
            for color in ['color the Door red','make Door red','set Door color to red','change Door color to red']:
                source=create+'\n'+color+'\nanchor the Door\nmove the Door to 0, 5, 0'
                self.assertEqual(ir.trace(compile_ir(source)),expected)
        compile_ir('create a part named "Score Button"\ncolor the "Score Button" red\nanchor the "Score Button"\nattach a prompt to "Score Button"\nwhen player interacts with the "Score Button"\nshow "the Door"\nend')

    def test_diacritics_preserve_identifiers_and_quoted_text(self):
        source='creeaza o piesa numita "Ușă frumoasă"\ncoloreaza "Ușă frumoasă" rosu\nretine înălțime ca 5\nafișează înălțime\nafișează "asteapta și creează"'
        program=compile_ir(source,'ro')
        self.assertEqual(program.operations[1].value,'Ușă frumoasă')
        self.assertEqual([o for o in program.operations if isinstance(o,ir.Show)][-1].value.value,'asteapta și creează')
        with self.assertRaises(NirvanaError):compile_ir(source.replace('afișează înălțime','afișează inaltime'),'ro')

    def test_property_snapshots_are_visible_to_editor(self):
        from nirvana.assistance import assist
        result=assist('create a part named pad\nremember originalColor as color of pad\nshow orig')
        self.assertIn('originalColor',[c['label'] for c in result['completions']])
    def error(self,source,code):
        with self.assertRaises(NirvanaError) as caught:compile_ir(source)
        self.assertEqual(caught.exception.diagnostic.code,code)
        self.assertGreater(caught.exception.diagnostic.line,0)

    def test_nested_collections_and_indexed_assignment_ir_parity(self):
        en='remember data as {"Coins": 100, "Items": ["Zombie", [1, 2]]}\nincrease data["Coins"] by 25\nshow data["Items"][2][1]\nshow length of data'
        ro='reține data ca {"Coins": 100, "Items": ["Zombie", [1, 2]]}\nmărește data["Coins"] cu 25\nafișează data["Items"][2][1]\nafișează lungimea lui data'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))

    def test_collections_type_and_scope_errors(self):
        self.error('remember nil as 1','variable_name')
        for source,code in [('remember xs as [1]\nshow xs[0]','collection_index'),('remember xs as [1]\nshow xs["key"]','type_mismatch'),('remember n as 1\nshow n[1]','collection_type'),('remember xs as [nil]','collection_nil'),('create a list named xs\nfor each item in xs\nend\nshow item','unknown_variable')]:
            self.error(source,code)

    def test_function_types_returns_parameters_and_parity(self):
        en='function damage with number base, number multiplier returns number\nreturn base times multiplier\nend\nremember result as damage(25, 1.5)\nshow result'
        ro='funcție damage cu număr base, număr multiplier returnează număr\nreturnează base ori multiplier\nsfârșit\nreține result ca damage(25, 1.5)\nafișează result'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        self.error('return 1','return_scope')
        self.error('function f with none returns number\nshow 1\nend','return_missing')
        self.error('function f with number n returns number\nreturn "wrong"\nend','type_mismatch')
        self.error('function f with number n returns number\nreturn n\nend\nshow f()','function_arguments')
        self.error('function f with number n returns number\nreturn n\nend\nshow f("bad")','type_mismatch')
        self.error('function f with none returns number\nreturn 1\nshow 2\nend','unreachable')
        self.error('show missing(1)','function_unknown')

    def test_collection_function_return_paths_and_local_scope(self):
        compile_ir('function choose with list values, boolean enabled returns list\nif enabled\nreturn values\notherwise\nreturn []\nend\nend\nremember result as choose([1], true)')
        self.error('function f with number n returns number\nif n > 0\nreturn n\nend\nend','return_missing')
        self.error('function f with number n returns number\nremember localValue as 1\nreturn localValue\nend\nshow localValue','unknown_variable')

    def test_scheduling_parity_scope_and_duration(self):
        self.assertEqual(ir.trace(compile_ir('after 0.25 seconds\nshow 1\nend')),ir.trace(compile_ir('după 0.25 secunde\nafișează 1\nsfârșit','ro')))
        self.error('after -1 seconds\nshow 1\nend','wait_limit')
        self.error('function f with none returns number\nafter 1 seconds\nreturn 1\nend\nreturn 2\nend','return_scope')
        self.error('repeat 1 times\nafter 1 seconds\nbreak\nend\nend','loop_scope')
        self.error('action award\nremember xs as [1]\nfor each item in xs\nincrease player stat Score by 1\nend\nend','stat_unknown')

    def test_hold_events_cooldown_and_property_read_parity(self):
        en='create a part named "Score Button"\nattach a prompt to "Score Button"\nset interaction cooldown of "Score Button" to 0 seconds\nset interaction hold duration of "Score Button" to 1.5 seconds\nremember original as color of "Score Button"\ncolor "Score Button" original\nwhen player starts holding interaction on "Score Button"\nshow "Start"\nend'
        ro='creeaza o piesa numita "Score Button"\nataseaza un prompt la "Score Button"\nseteaza pauza interactiunii pentru "Score Button" la 0 secunde\nseteaza durata interactiunii pentru "Score Button" la 1.5 secunde\nretine original ca culoare lui "Score Button"\ncoloreaza "Score Button" in original\ncand jucatorul incepe sa tina interactiunea pentru "Score Button"\nafișează "Start"\nsfarsit'
        self.assertEqual(ir.trace(compile_ir(en)),ir.trace(compile_ir(ro,'ro')))
        self.error('create instance folder named f\nremember value as color of f','instance_property')
        self.error('create a part named pad\nchange pad property material to Studs','property_value')
        self.error('create a part named pad\nattach a prompt to pad\nset interaction cooldown of pad to -1 seconds','wait_limit')


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(),'Official Luau toolchain unavailable')
class SprintRuntimeTests(LuauHostMixin,unittest.TestCase):
    def test_generic_destroy_skips_implicit_parenting_on_all_exit_paths(self):
        self.run_luau('''function cleanup with none returns nil
create a part named effect
remember ref as object("effect")
return method(ref,"Destroy")
end
remember unused as cleanup()
repeat 1 times
create a part named loopObject
invoke method Destroy on loopObject with none
break
end
create a part named setupObject
invoke method Destroy on setupObject with none
''','assert(_nv_live_count==0 and #warnings==0 and objects[1].Parent==nil and objects[2].Parent==nil and objects[3].Parent==nil)')
    def test_script_collection_lifetime_and_pending_scheduler_limits(self):
        self.run_luau('remember empty as []\nafter 0 seconds\nshow 1\nend','''
advance(0)
for _=1,4095 do _nv_collection_new({steps=0},"list",{},99) end
assert(_nv_collection_total==4096)
assert(not pcall(function() _nv_collection_new({steps=0},"list",{},99) end))
for _=1,256 do _nv_delay({steps=0},1,function() end,99) end
assert(_nv_pending==256)
assert(not pcall(function() _nv_delay({steps=0},1,function() end,99) end))
advance(1);assert(_nv_pending==0)
''')

    def test_dynamic_collection_function_type_and_loop_exit_parenting(self):
        self.run_luau('''function first with list values returns number
for each item in values
create a part named effect
return item + 1
end
return 0
end
remember result as first([4])
create a part named pad
when player touches pad
show first(["wrong"])
end
''','''assert(_nv_v3==5 and objects[1].Parent==workspace)
local _,_,_,hit=makePlayer();objects[2].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"Nirvana line 4",1,true))
''')
    def test_combined_example_players_repeat_respawn_and_restoration(self):
        from nirvana.editor_server import example
        for language in ['en','ro']:
            with self.subTest(language=language):
                self.run_luau(example(language,'systems'),'''
local a=makePlayer();local b=makePlayer();local prompt=objects[2]
local function score(player) return player:FindFirstChild("leaderstats"):FindFirstChild("Score").Value end
prompt.PromptButtonHoldBegan:Fire(a);prompt.PromptButtonHoldEnded:Fire(a)
prompt.Triggered:Fire(a);prompt.Triggered:Fire(a);assert(score(a)==10 and score(b)==0)
advance(0.31);assert(objects[1].Color[1]==255 and objects[1].Material==Enum.Material.Plastic)
advance(0.69);prompt.Triggered:Fire(a);assert(score(a)==20)
advance(1);prompt.Triggered:Fire(b);assert(score(a)==20 and score(b)==10)
respawnPlayer(a);prompt.Triggered:Fire(a);assert(score(a)==30)
advance(1);leavePlayer(a);prompt.Triggered:Fire(a);assert(a:FindFirstChild("leaderstats")==nil)
assert(#warnings==0)
''',language=language)
    def test_interop_library_calls_and_typed_roblox_values(self):
        self.run_luau('''create a part named Door
remember answer as math_clamp(math_abs(-12), 0, 10)
remember text as string_upper(string_sub("hello", 2, 4))
remember pos as vector3(1, 2, 3)
change Door property position to pos
remember tint as rgb(20, 40, 60)
color Door tint
remember surface as material("Neon")
change Door material to surface
function moveValue with vector value returns vector
return value
end
remember copied as moveValue(pos)
''','assert(_nv_v1==10 and _nv_v2=="ELL" and objects[1].Position.X==1 and objects[1].Color[2]==40 and objects[1].Material==Enum.Material.Neon and _nv_v7==_nv_v3)')

    def test_interop_service_object_property_methods_and_destroy_accounting(self):
        self.run_luau('''create a part named Door
put Door inside workspace
remember ref as object("Door")
remember yes as method(ref,"IsA","BasePart")
remember name as method(ref,"GetFullName")
remember playersService as service("Players")
remember serviceName as read_property(playersService,"Name")
invoke method Destroy on Door with none
''','''assert(_nv_v2 and _nv_v3=="Workspace.Door" and _nv_v5=="Players" and _nv_live_count==0)
assert(not pcall(function() _nv_method(_nv_ctx,_nv_v1,"GetFullName",{},99) end))
assert(not pcall(function() _nv_method(_nv_ctx,_nv_v4,"Destroy",{},99) end))
''')

    def test_interop_runtime_ranges_and_call_budget(self):
        self.run_luau('''remember limits as [1.5, -1]
show rgb(1,2,3)
create a part named Door
remember dimensions as vector3(0,1,1)
when player touches Door
change Door property size to dimensions
end
''','''local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and objects[1].Size.X==4)
assert(not pcall(function() _nv_native(_nv_ctx,"rgb",{1.5,2,3},99) end))
assert(not pcall(function() _nv_native(_nv_ctx,"material",{"Studs"},99) end))
assert(not pcall(function() _nv_native(_nv_ctx,"math_clamp",{1,2,1},99) end))
assert(not pcall(function() _nv_native(_nv_ctx,"string_sub",{"abc",1.5,3},99) end))
assert(not pcall(function() _nv_native({calls=_nv_limits.action_calls},"math_abs",{1},99) end))
''')

    def test_property_read_key_and_scalar_types(self):
        self.run_luau('''create a part named pad
create instance ProximityPrompt named prompt
put prompt inside pad
remember position as position of pad
remember anchored as anchored of pad
remember promptName as name of pad
remember key as read_property(object("prompt"),"KeyboardKeyCode")
''','assert(typeof(_nv_v1)=="Vector3" and _nv_v2==false and _nv_v3=="pad" and _nv_v4==Enum.KeyCode.E)')

    def test_configurable_zero_and_positive_per_player_cooldowns_and_hold_events(self):
        self.run_luau('''create a part named pad
attach a prompt to pad
set interaction cooldown of pad to 0 seconds
set interaction hold duration of pad to 1.5 seconds
remember count as 0
remember starts as 0
remember stops as 0
when player starts holding interaction on pad
increase starts by 1
end
when player stops holding interaction on pad
increase stops by 1
end
when player interacts with pad
increase count by 1
end
''','''
local prompt=objects[2];local a=makePlayer();local b=makePlayer()
prompt.Triggered:Fire(a);prompt.Triggered:Fire(a);assert(_nv_v1==2)
prompt.PromptButtonHoldBegan:Fire(a);prompt.PromptButtonHoldEnded:Fire(a)
assert(_nv_v2==1 and _nv_v3==1 and prompt.HoldDuration==1.5)
_nv_set_cooldown(prompt,3,99)
prompt.Triggered:Fire(a);prompt.Triggered:Fire(a);prompt.Triggered:Fire(b);assert(_nv_v1==4)
advance(2.9);prompt.Triggered:Fire(a);assert(_nv_v1==4)
advance(0.1);prompt.Triggered:Fire(a);assert(_nv_v1==5)
objects[1]:Destroy();assert(prompt.Triggered:Count()==0 and prompt.PromptButtonHoldBegan:Count()==0)
''')

    def test_zero_cooldown_still_locks_during_yielding_handler(self):
        self.run_luau('create a part named pad\nattach a prompt to pad\nset interaction cooldown of pad to 0 seconds\nremember count as 0\nwhen player interacts with pad\nwait 0.5 seconds\nincrease count by 1\nend','local a=makePlayer();objects[2].Triggered:Fire(a);objects[2].Triggered:Fire(a);advance(0.5);assert(_nv_v1==1);objects[2].Triggered:Fire(a);advance(0.5);assert(_nv_v1==2)')

    def test_property_color_material_restore_and_read_destroyed_object(self):
        # Yielding top-level code needs the host scheduler, so restore inside an event.
        self.run_luau('''create a part named pad
color pad red
change pad property material to plastic
when player touches pad
remember originalColor as color of pad
remember originalMaterial as material of pad
color pad green
change pad property material to neon
wait 0.1 seconds
color pad originalColor
change pad property material to originalMaterial
end
''','''
local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit)
assert(objects[1].Color[2]==255 and objects[1].Material==Enum.Material.Neon)
advance(0.1);assert(objects[1].Color[1]==255 and objects[1].Color[2]==0 and objects[1].Material==Enum.Material.Plastic)
objects[1]:Destroy();assert(not pcall(function() _nv_read(objects[1],"Part","Color","color",99) end))
assert(not pcall(function() _nv_material("Studs",99) end))
''')
    def test_nested_conditions_and_short_circuit_skip_function_calls(self):
        self.run_luau('''remember calls as 0
function yes with none returns boolean
increase calls by 1
return true
end
if false and yes()
show 0
else if true or yes()
if not (2 < 1) and (3 >= 3)
increase calls by 2
else
increase calls by 100
end
else
increase calls by 1000
end
''','assert(_nv_v1==2)')

    def test_scheduling_from_function_is_async_and_nested(self):
        self.run_luau('''remember total as 0
function schedule with number amount returns number
after 0.5 seconds
increase total by amount
after 0.25 seconds
increase total by 1
end
end
return 7
end
remember result as schedule(10)
increase total by 2
''','assert(_nv_v1==2 and _nv_v3==7 and _nv_pending==1);advance(0.5);assert(_nv_v1==12);advance(0.25);assert(_nv_v1==13 and _nv_pending==0)')

    def test_scheduled_player_context_invalidates_after_respawn(self):
        self.run_luau('create a part named pad\nwhen player touches pad\nafter 0.5 seconds\ndamage player by 10\nend\nend','local player,_,old,hit=makePlayer();objects[1].Touched:Fire(hit);respawnPlayer(player);advance(0.5);assert(old.Health==100 and #warnings==0)')

    def test_scheduling_errors_release_pending_and_budgets_are_shared(self):
        self.run_luau('remember zero as 0\nafter 0 seconds\nshow 1/zero\nend', '''
advance(0);assert(#warnings==1 and _nv_pending==0)
assert(not pcall(function() for _=1,130 do _nv_delay(_nv_ctx,1,function() end,99) end end))
assert(_nv_pending==127)
''')
    def test_native_tables_nested_mutation_insert_remove_and_snapshots(self):
        self.run_luau('''remember data as {"Coins": 100, "Items": ["Zombie", [1, 2]]}
increase data["Coins"] by 25
set data["Items"][2][1] to 7
remember xs as [1, 3]
insert 2 at 2 in xs
append 4 to xs
remove item 1 from xs
remember total as 0
for each item in xs
increase total by item
append 5 to xs
end
remember length as length of data
''','''
assert(type(_nv_v1)=="table" and _nv_v1.Coins==125 and _nv_v1.Items[2][1]==7)
assert(_nv_v2[1]==2 and #_nv_v2==6 and _nv_v3==9 and _nv_v5==2)
''')

    def test_dictionary_iteration_aliases_and_missing_key_errors(self):
        self.run_luau('''remember data as {"A": 10, "B": 20}
remember alias as data
set alias["C"] to 30
remember total as 0
for every key key and value item in data
increase total by item
end
remove item "B" from data
show data["A"]
''','''
assert(_nv_v1==_nv_v2 and _nv_v3==60 and _nv_collections[_nv_v1].count==2)
assert(not pcall(function() _nv_index(_nv_ctx,_nv_v1,"missing",99) end))
assert(not pcall(function() _nv_collection_edit(_nv_ctx,"set",_nv_v1,"cycle",_nv_v1,99) end))
''')

    def test_functions_recursion_nested_calls_collection_arguments_and_returns(self):
        self.run_luau('''function factorial with number n returns number
if n <= 1
return 1
otherwise
return n * factorial(n - 1)
end
end
function build with number n returns list
return [n, factorial(n)]
end
function identity with list values returns list
remember localValue as values
return localValue
end
remember result as identity(build(5))
''','assert(_nv_v5[1]==5 and _nv_v5[2]==120 and _nv_ctx.depth==0)')

    def test_recursion_budget_and_recovery(self):
        self.run_luau('function f with number n returns number\nreturn f(n+1)\nend\ncreate a part named pad\nwhen player touches pad\nshow f(0)\nend','local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"32",1,true));advance(1);objects[1].Touched:Fire(hit);assert(#warnings==2)')

    def test_dynamic_type_indices_entry_and_allocation_budgets(self):
        self.run_luau('remember xs as ["text"]\nshow xs[1]', '''
assert(not pcall(function() _nv_index(_nv_ctx,_nv_v1,1.5,77) end))
assert(not pcall(function() _nv_index(_nv_ctx,_nv_v1,2,77) end))
assert(not pcall(function() _nv_check(_nv_index(_nv_ctx,_nv_v1,1,77),"number",77) end))
assert(not pcall(function() for _=1,130 do _nv_collection_new(_nv_ctx,"list",{},88) end end))
local ctx={steps=0};local full=_nv_collection_new(ctx,"list",table.create(256,1),99)
assert(not pcall(function() _nv_collection_edit(ctx,"append",full,nil,1,99) end))
''')

    def test_function_argument_evaluation_order_and_parenting_on_return(self):
        self.run_luau('''remember counter as 0
function nextValue with none returns number
increase counter by 1
return counter
end
function subtract with number a, number b returns number
create a part named effect
return a - b
end
remember result as subtract(nextValue(), nextValue())
''','assert(_nv_v1==2 and _nv_v4==-1 and objects[1].Parent==workspace)')
