import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys

from nirvana import ir
from nirvana.compiler import compile_ir, compile_source, translate_luau
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import from_dict, load_pack, MESSAGES, SCHEMAS
from nirvana.catalog import load_catalog, explain

ROOT = Path(__file__).resolve().parents[1]
LUAU = ROOT / '.tools/luau/luau.exe'
COMPILER = ROOT / '.tools/luau/luau-compile.exe'


class M2Tests(unittest.TestCase):
    def error(self, source, code, line=None, language='en'):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir(source, language)
        diagnostic = caught.exception.diagnostic
        self.assertEqual(diagnostic.code, code, diagnostic.format())
        if line is not None:
            self.assertEqual(diagnostic.line, line)
        return diagnostic

    def test_demo_languages_equivalent(self):
        en = (ROOT / 'examples/interactive_game.nir').read_text(encoding='utf-8')
        ro = (ROOT / 'examples/interactive_game-ro.nir').read_text(encoding='utf-8')
        self.assertEqual(ir.trace(compile_ir(en)), ir.trace(compile_ir(ro, 'ro')))
        self.assertEqual(compile_source(en).count('Touched:Connect'), 1)

    def test_all_comparisons_and_precedence(self):
        for phrase, op in load_pack().logic['comparisons'].items():
            with self.subTest(phrase=phrase):
                result = compile_ir(f'remember score as 2\nif score {phrase} 1\nend').operations[1]
                self.assertEqual(result.condition.op, op)
        condition = compile_ir('remember score as 1\nif score above 0 or score below 5 and not score equal to 3\nend').operations[1].condition
        self.assertEqual(condition.op, 'or')
        self.assertEqual(condition.right.op, 'and')
        self.assertEqual(condition.right.right.op, 'not')

    def test_romanian_conditions(self):
        for phrase, op in load_pack('ro').logic['comparisons'].items():
            with self.subTest(phrase=phrase):
                result = compile_ir(f'reține scor ca 2\ndacă scor {phrase} 1\nsfârșit', 'ro').operations[1]
                self.assertEqual(result.condition.op, op)

    def test_nested_blocks_events_actions(self):
        source = 'build a part called danger\nremember score as 0\naction hit with amount\nrepeat 2 times\nif amount above 0\ndamage player by amount\notherwise\nheal player by 1\nend\nend\nend\nwhen player touches danger\nrepeat 3 times\nif not score above 5\ndo hit with 2\nincrease score by 1\nwait 0 seconds\nend\nend\nend'
        program = compile_ir(source)
        action = next(op for op in program.operations if isinstance(op, ir.Action))
        self.assertTrue(action.requires_player)
        self.assertIn('_nv_actions.a1(_nv_ctx, 2)', compile_source(source))

    def test_variable_scope_and_shadowing(self):
        source = 'remember score as 1\nif score above 0\nremember score as 10\nincrease score by 2\nend\nincrease score by 1'
        program = compile_ir(source)
        self.assertEqual(program.operations[-1].variable.id, program.operations[0].variable.id)
        self.error('if 1 equal to 1\nremember hidden as 1\nend\nincrease hidden by 1', 'unknown_variable', 4)
        self.error('remember score as 0\nremember score as 1', 'duplicate_variable', 2)

    def test_missing_end_and_incorrect_nesting(self):
        diagnostic = self.error('repeat 3 times\nif 1 above 0\nwait 1 seconds', 'unfinished', 2)
        self.assertIn('line 2', diagnostic.message)
        for source in ('otherwise', 'end', 'repeat 2 times\notherwise\nend', 'if 1 above 0\notherwise\notherwise\nend'):
            with self.subTest(source=source):
                self.error(source, 'nesting')

    def test_unknown_variables_and_invalid_conditions(self):
        self.error('increase missing by 10', 'unknown_variable', 1)
        for condition in ('score', 'score 10', 'score above', 'score above 0 and', 'score above 0 nonsense'):
            with self.subTest(condition=condition):
                self.error('remember score as 0\nif ' + condition + '\nend', 'condition', 2)

    def test_invalid_limits(self):
        for source, code in [('repeat -1 times\nend','repeat_limit'), ('repeat 1001 times\nend','repeat_limit'),
                             ('wait -1 seconds','wait_limit'), ('wait 3601 seconds','wait_limit'),
                             ('when player touches danger\ndamage player by -1\nend','amount_limit')]:
            with self.subTest(source=source):
                self.error('build a part called danger\n' + source, code)

    def test_event_and_player_scope_errors(self):
        diagnostic = self.error('when player clicks danger\nend', 'unsupported_event', 1)
        self.assertIn('when player touches', diagnostic.message)
        self.error('damage player by 10', 'player_scope', 1)
        self.error('repeat 2 times\nwhen player touches danger\nend\nend', 'scope', 2)
        self.error('action hit\ndamage player by 10\nend\ndo hit', 'player_scope', 4)

    def test_action_validation_and_transitive_player_context(self):
        self.error('do missing', 'unknown_action', 1)
        self.error('action recurse\ndo recurse\nend', 'unknown_action', 2)
        self.error('action award with amount\nend\ndo award', 'arguments', 3)
        self.error('action award\nend\ndo award with 1', 'arguments', 3)
        self.error('action healSomeone\nheal player by 1\nend\naction indirect\ndo healSomeone\nend\ndo indirect', 'player_scope', 7)

    def test_objects_inside_blocks_are_local(self):
        self.error('if 1 equal to 1\nbuild a part called temporary\nend\ncolor temporary red', 'unknown_reference', 4)
        result = compile_source('repeat 2 times\nbuild a part called temporary\ncolor temporary red\ndestroy temporary\nend')
        self.assertIn('= nil', result)

    def test_conditional_parenting_keeps_default(self):
        program = compile_ir('build a part called danger\nif 0 above 1\nplace danger in workspace\nend')
        self.assertIsInstance(program.operations[-1], ir.SetProperty)
        self.assertEqual(program.operations[-1].property, 'Parent')

    def test_nested_sources_preserved(self):
        program = compile_ir('remember score as 0\nrepeat 2 times\nif score below 2\nincrease score by 1\nend\nend')
        self.assertEqual(program.operations[1].body[0].body[0].line, 4)

    def test_legacy_pack_without_logic_still_works(self):
        data = json.loads((ROOT / 'nirvana/packs/en.json').read_text(encoding='utf-8'))
        del data['logic']
        data['rules'] = [rule for rule in data['rules'] if rule['op'] in SCHEMAS]
        data['diagnostics'] = {key:value for key,value in data['diagnostics'].items() if key in MESSAGES}
        self.assertEqual(compile_source('build a part', pack=from_dict(data)), compile_source('build a part'))
        pack=from_dict(data)
        compile_source('build a part\nmove the part to 0, 5, 0',pack=pack)
        with self.assertRaises(NirvanaError): compile_source('build a part\nmove the part to 0, 2 + 3, 0',pack=pack)
        with self.assertRaises(NirvanaError) as caught: compile_source('build 2 parts',pack=pack,limits={'creations':1})
        self.assertEqual(caught.exception.diagnostic.code,'resource_limit')

    def test_bad_logic_pack_rejected(self):
        data = json.loads((ROOT / 'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['logic']['operators']['and'] = []
        with self.assertRaises(ValueError):
            from_dict(data)

    def test_pack_cannot_omit_block_end(self):
        data = json.loads((ROOT / 'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['rules'] = [rule for rule in data['rules'] if rule['op'] != 'end']
        with self.assertRaisesRegex(ValueError, 'end rule'):
            from_dict(data)

    def test_m2_reverse_is_explicitly_unsupported(self):
        with self.assertRaises(NirvanaError):
            translate_luau(compile_source('remember score as 0'))

    def test_catalog_covers_all_rules_and_examples_compile(self):
        catalog = load_catalog()['instructions']
        en_patterns = {entry['canonical'] for entry in catalog}
        ro_patterns = {entry['romanian'] for entry in catalog}
        self.assertTrue({rule.pattern for rule in load_pack().rules} <= en_patterns)
        self.assertTrue({rule.pattern for rule in load_pack('ro').rules} <= ro_patterns)
        for entry in catalog:
            with self.subTest(entry=entry['id']):
                self.assertEqual(ir.trace(compile_ir(entry['example'])), ir.trace(compile_ir(entry['romanian_example'], 'ro')))
                self.assertTrue(entry['explanation'] and entry['luau_concept'] and entry['common_mistakes'])

    def test_catalog_stays_synchronized(self):
        result = subprocess.run([sys.executable, '-X', 'utf8', 'tools/build_catalog.py', '--check'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_explain_cli_and_invalid_input(self):
        for instruction, language in [('when player touches danger', 'en'), ('dacă score este peste 0', 'ro'), ('comparisons', 'en')]:
            result = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'nirvana', 'explain', instruction, '--language', language], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Exemplu:' if language=='ro' else 'Common mistakes:', result.stdout)
        with self.assertRaises(NirvanaError):
            explain('fly house', load_pack())
        with self.assertRaises(NirvanaError):
            explain('if score', load_pack())


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(), 'Official Luau binaries unavailable; host/syntax checks skipped.')
class LuauM2Tests(unittest.TestCase):
    def run_luau(self, source, assertions, prefix=None):
        host = (ROOT / 'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8') if prefix is None else prefix
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'test.luau'
            file.write_text(host + '\n' + compile_source(source) + '\n' + assertions, encoding='utf-8')
            syntax = subprocess.run([str(COMPILER), '--null', str(file)], capture_output=True, text=True)
            self.assertEqual(syntax.returncode, 0, syntax.stderr)
            run = subprocess.run([str(LUAU), str(file)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def demo(self):
        return (ROOT / 'examples/interactive_game.nir').read_text(encoding='utf-8')

    def test_actual_luau_numeric_control_flow(self):
        source = 'remember score as 0\naction award with amount\nincrease score by amount\nend\nrepeat 5 times\ndo award with 2\nend\nif score equal to 10 and not score below 0 or score above 100\ndecrease score by 5\notherwise\nincrease score by 100\nend'
        self.run_luau(source, 'assert(_nv_v1 == 5)')

    def test_touch_debounce_per_player_and_timing(self):
        self.run_luau(self.demo(), '''
assert(_nv_v1 == 5)
local danger = objects[1]
assert(danger.Name == "danger" and danger.Anchored and danger.Parent == workspace)
assert(danger.Color[1] == 255 and danger.Color[2] == 0 and danger.Position[3] == -14)
local a, ca, ha, hitA = makePlayer()
local b, cb, hb, hitB = makePlayer()
danger.Touched:Fire(hitA)
for _ = 1, 20 do danger.Touched:Fire(hitA) end
danger.Touched:Fire(hitB)
assert(ha.Health == 80 and hb.Health == 80, "Debounce must be per player")
advance(1.99)
assert(ha.Health == 80 and hb.Health == 80, "Healing happened early")
advance(0.01)
assert(ha.Health == 90 and hb.Health == 90, "Heal both correct players after two seconds")
danger.Touched:Fire(hitA)
assert(ha.Health == 90, "Body completion must still have a cooldown")
advance(1)
danger.Touched:Fire(hitA)
assert(ha.Health == 70 and hb.Health == 90)
assert(#warnings == 0)
''')

    def test_nonplayers_accessories_missing_and_dead_humanoids(self):
        self.run_luau(self.demo(), '''
local danger = objects[1]
danger.Touched:Fire({})
local _, _, npcHum, npcHit = makePlayer(false)
danger.Touched:Fire(npcHit)
assert(npcHum.Health == 100)
local _, character, humanoid, hit = makePlayer()
humanoid.Parent = nil
danger.Touched:Fire(hit)
assert(humanoid.Health == 100)
humanoid.Parent = character
humanoid.Health = 0
danger.Touched:Fire(hit)
assert(humanoid.Health == 0)
humanoid.Health = 100
local accessory = newInstance("Accessory"); accessory.Parent = character
local nested = newInstance("Model"); nested.Parent = accessory
hit.Parent = nested
danger.Touched:Fire(hit)
assert(humanoid.Health == 80, "Ancestor traversal must find a player through nested models/accessories")
assert(#warnings == 0)
''')

    def test_respawn_destroy_leave_and_no_revival(self):
        self.run_luau(self.demo(), '''
local danger = objects[1]
local player, character, humanoid, hit = makePlayer()
danger.Touched:Fire(hit)
local _, replacement, replacementHumanoid = makePlayer()
player.Character = replacement
advance(2)
assert(humanoid.Health == 80 and replacementHumanoid.Health == 100, "Do not heal old/new characters after respawn")
local leaving, _, leavingHumanoid, leavingHit = makePlayer()
danger.Touched:Fire(leavingHit)
leaving.Parent = nil
local _, _, deadHumanoid, deadHit = makePlayer()
danger.Touched:Fire(deadHit); deadHumanoid.Health = 0
local _, _, removedHumanoid, removedHit = makePlayer()
danger.Touched:Fire(removedHit); removedHumanoid.Parent = nil
danger:Destroy()
advance(2)
assert(leavingHumanoid.Health == 80 and deadHumanoid.Health == 0 and removedHumanoid.Health == 80)
danger.Touched:Fire(replacementHumanoid)
assert(#warnings == 0)
''')

    def test_heal_clamps_and_forcefield_respected(self):
        self.run_luau('build a part called danger\nwhen player touches danger\ndamage player by 20\nwait 0 seconds\nheal player by 100\nend', '''
local _, character, humanoid, hit = makePlayer()
character.shield = true
objects[1].Touched:Fire(hit)
assert(humanoid.Health == 100, "TakeDamage should respect the simulated ForceField")
advance(0)
assert(humanoid.Health == 100, "Healing must not exceed MaxHealth")
''')

    def test_handler_failure_releases_debounce(self):
        self.run_luau('build a part called danger\nremember amount as 0\ndecrease amount by 1\nwhen player touches danger\ndamage player by amount\nend', '''
local _, _, humanoid, hit = makePlayer()
objects[1].Touched:Fire(hit)
assert(#warnings == 1 and humanoid.Health == 100)
objects[1].Touched:Fire(hit); assert(#warnings == 1)
advance(1)
objects[1].Touched:Fire(hit); assert(#warnings == 2, "Debounce stayed locked after an error")
''')

    def test_destroy_and_late_object_writes(self):
        self.run_luau('build a part called danger\ndestroy danger\ncolor danger blue\nplace danger in workspace', 'assert(objects[1].destroyed and objects[1].Parent == nil); assert(#warnings == 0)')

    def test_nested_event_loops_and_player_action_parameters(self):
        self.run_luau('build a part called danger\naction hit with amount\nif amount at least 1\ndamage player by amount\nend\nend\nwhen player touches danger\nrepeat 2 times\ndo hit with 5\nwait 0 seconds\nend\nheal player by 2\nend', '''
local _, _, humanoid, hit = makePlayer()
objects[1].Touched:Fire(hit); assert(humanoid.Health == 95)
advance(0); assert(humanoid.Health == 92)
assert(#warnings == 0)
''')

    def test_runtime_loop_budget(self):
        self.run_luau('build a part called danger\nwhen player touches danger\nrepeat 101 times\nrepeat 100 times\nend\nend\nend', '''
local _, _, _, hit = makePlayer()
objects[1].Touched:Fire(hit)
assert(#warnings == 1 and string.find(warnings[1], "10000", 1, true))
advance(1); objects[1].Touched:Fire(hit); assert(#warnings == 2)
''')

    def test_all_comparisons_execute_with_expected_results(self):
        conditions = [('2 is equal to 2', True), ('2 is not equal to 3', True), ('2 is above 3', False),
                      ('2 is below 3', True), ('2 is at least 2', True), ('2 is at most 1', False),
                      ('1 equal to 1 or 1 equal to 2 and 1 equal to 3', True), ('not 1 equal to 1 or 2 equal to 3', False)]
        source = ['remember score as 0']
        expected = 0
        for expression, truth in conditions:
            source += ['if ' + expression, 'increase score by 1', 'otherwise', 'increase score by 10', 'end']
            expected += 1 if truth else 10
        self.run_luau('\n'.join(source), f'assert(_nv_v1 == {expected})')

    def test_block_local_creation_and_shadowing_at_runtime(self):
        self.run_luau('remember score as 1\nrepeat 2 times\nbuild a part called box\ncolor box green\nremember score as 10\nincrease score by 1\nend\nincrease score by 1', '''
assert(_nv_v1 == 2 and #objects == 2)
assert(objects[1] ~= objects[2] and objects[1].Parent == workspace and objects[2].Parent == workspace)
''')

    def test_nested_object_scopes_keep_outer_identity(self):
        self.run_luau('repeat 2 times\nbuild a part called outer\nrepeat 2 times\nbuild a part called inner\ncolor outer red\ncolor inner blue\nend\nend', '''
assert(#objects == 6)
assert(objects[1].Color[1] == 255 and objects[4].Color[1] == 255)
for _, i in ipairs({2,3,5,6}) do assert(objects[i].Color[3] == 255) end
''')

    def test_concurrent_event_creations_are_invocation_local(self):
        self.run_luau('build a part called danger\nwhen player touches danger\nbuild a part called effect\ncolor effect red\nplace effect in workspace\nwait 2 seconds\ncolor effect blue\nend', '''
local _, _, _, hitA = makePlayer()
local _, _, _, hitB = makePlayer()
objects[1].Touched:Fire(hitA)
advance(1)
objects[1].Touched:Fire(hitB)
assert(#objects == 3 and objects[2].Color[1] == 255 and objects[3].Color[1] == 255)
advance(1)
assert(objects[2].Color[3] == 255 and objects[3].Color[1] == 255, "One player's local effect leaked into another callback")
advance(1); assert(objects[3].Color[3] == 255)
''')


if __name__ == '__main__':
    unittest.main()
