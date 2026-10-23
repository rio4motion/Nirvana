"""0.4 regression cases; runtime fixtures are simulations, never Studio proof."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from nirvana.assistance import assist
from nirvana.backends.roblox_runtime import HELPERS, Helper, select_helpers
from nirvana.backends.luau import quote
from nirvana.compiler import compile_ir, compile_source
from nirvana.diagnostics import NirvanaError
from nirvana.language_pack import from_dict
from tools.measure_luau import measurements, reference_output
import test_m2
import test_expansion
import test_intelligence

ROOT = Path(__file__).resolve().parents[1]
FROZEN = (ROOT / 'tests/fixtures/runtime_v030.luau').read_text(encoding='utf-8')


def legacy_compile(source, language='en', target='luau', *, pack=None, limits=None):
    """Same emitted user body with the independent, frozen 0.3.0 runtime."""
    return reference_output(source, language, target=target, pack=pack, limits=limits)


class CoordinateDiagnosticsTests(unittest.TestCase):
    def diagnostic(self, source, language='en'):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir(source, language)
        return caught.exception.diagnostic

    def test_reported_program_and_correction(self):
        source = 'remember height as 10\ncreate a part\nmove part number 1 to 0 height plus 5 0\nanchor part number 1'
        d = self.diagnostic(source)
        self.assertEqual((d.code, d.line), ('coordinate_expressions', 3))
        self.assertEqual(d.source[d.start:d.end], '0 height plus 5 0')
        self.assertIn('commas', d.message)
        self.assertIn('0, height plus 5, 0', d.suggestion)
        self.assertEqual(len(d.corrections), 1)
        edit = d.corrections[0]
        corrected = d.source[:edit['start']] + edit['insert_text'] + d.source[edit['end']:]
        compile_ir(source.replace(d.source, corrected))

    def test_romanian_accented_and_accentless(self):
        for command in ['mută piesa numărul 1 la', 'muta piesa numarul 1 la', 'seteaza pozitia piesa numarul 1 la']:
            source = 'retine height ca 10\ncreeaza o piesa\n' + command + ' 0 height plus 5 0'
            d = self.diagnostic(source, 'ro')
            self.assertEqual(d.code, 'coordinate_expressions')
            self.assertIn('virgule', d.message)
            self.assertNotIn('commas', d.message)
            edit = d.corrections[0]
            compile_ir(source.replace(d.source, d.source[:edit['start']] + edit['insert_text'] + d.source[edit['end']:]), 'ro')

    def test_literal_variable_and_compact_axes_preserved(self):
        for axes in ['0 15 0', '-1.5 +2 3e2', '0 height 0', '0 height+5 0']:
            with self.subTest(axes=axes):
                compile_ir('remember height as 10\ncreate a part\nmove part number 1 to ' + axes)

    def test_size_rgb_synonyms_and_parentheses(self):
        prefix = 'remember height as 10\ncreate a part named box\n'
        for command in ['size box to 1 height plus 5 1', 'paint box rgb 0 height plus 5 0',
                        'position box at 0 (height * 2) 0', 'set the position of box to 0 height / 2 0']:
            d = self.diagnostic(prefix + command)
            self.assertEqual(d.code, 'coordinate_expressions')
            for edit in d.corrections:
                compile_ir(prefix + command[:edit['start']] + edit['insert_text'] + command[edit['end']:])

    def test_multiple_splits_remain_an_error_with_explicit_choices(self):
        source = 'create a part\nmove part number 1 to 0 - 1 - 2 0'
        d = self.diagnostic(source)
        self.assertEqual(d.code, 'coordinate_expressions')
        self.assertGreater(len(d.corrections), 1)
        for edit in d.corrections:
            compile_ir(source.replace(d.source, d.source[:edit['start']] + edit['insert_text'] + d.source[edit['end']:]))

    def test_edits_preserve_quoted_names_comments_terminators_and_indentation(self):
        command = '    move "number to 😀" to 0 height plus 5 0; # keep this'
        source = 'remember height as 10\ncreate a part named "number to 😀"\n' + command
        d = self.diagnostic(source)
        for edit in d.corrections:
            revised = command[:edit['start']] + edit['insert_text'] + command[edit['end']:]
            self.assertEqual(revised.replace(',', ''), command)
            self.assertTrue(revised.endswith('; # keep this'))
            compile_ir(source.replace(command, revised))

    def test_assistance_ranges_and_optional_corrections(self):
        source = 'remember height as 10\ncreate a part\nmove part number 1 to 0 height plus 5 0'
        result = assist(source)
        d = next(d for d in result['diagnostics'] if d['code'] == 'coordinate_expressions')
        self.assertEqual(d['severity'], 'error')
        self.assertEqual(source[d['start']:d['end']], '0 height plus 5 0')
        for edit in d['corrections']:
            compile_ir(source[:edit['start']] + edit['insert_text'] + source[edit['end']:])

    def test_malformed_or_injected_expression_is_not_repaired_into_code(self):
        for axes in ['0 height @ 5 0', '0 height plus 5; print(99) 0', '0, height plus, 0', '1,,3']:
            d = self.diagnostic('remember height as 10\ncreate a part\nmove part number 1 to ' + axes)
            self.assertNotEqual(d.code, 'coordinate_expressions')

    def test_older_pack_without_optional_diagnostic_still_loads(self):
        data = json.loads((ROOT / 'nirvana/packs/en.json').read_text(encoding='utf-8'))
        data['diagnostics'].pop('coordinate_expressions')
        from_dict(data)


class HelperSelectionTests(unittest.TestCase):
    def test_numeric_closure_is_small_and_preserves_checks(self):
        code = compile_source('remember height as 10\nshow height')
        for name in ['_nv_check', '_nv_number', '_nv_error']:
            self.assertIn('local function ' + name + '(', code)
        for name in ['_nv_create', '_nv_step', '_nv_calc', '_nv_damage', '_nv_heal']:
            self.assertNotIn('local function ' + name + '(', code)
        self.assertNotIn('os.clock()', code)
        self.assertNotIn('GetService', code)
        self.assertNotIn('_nv_limits', code)
        self.assertIn('-- Nirvana line 1', code)
        self.assertIn('-- Nirvana line 2', code)
        self.assertLess(len(code.splitlines()), 35)

    def test_literal_print_needs_no_helpers_even_if_text_names_them(self):
        code = compile_source('show "_nv_damage _nv_create <script>"')
        self.assertEqual(len(code.splitlines()), 3)
        self.assertNotIn('local function', code)

    def test_creation_keeps_every_resource_guard(self):
        code = compile_source('remember n as 1\ncreate a part\nanchor part number 1')
        for name in ['_nv_create', '_nv_budget_error', '_nv_release', '_nv_write']:
            self.assertIn('local function ' + name + '(', code)
        for text in ['_nv_limits.creations', '_nv_limits.live_parts', '_nv_limits.creation_rate',
                     '_nv_limits.creation_burst', 'object.Destroying:Connect', 'pcall(function() object[property] = value end)']:
            self.assertIn(text, code)
        self.assertNotIn('local function _nv_step(', code)

    def test_touch_without_damage_and_damage_without_heal(self):
        source = 'create a part named pad\nwhen player touches pad\n{}\nend'
        hello = compile_source(source.format('show "Hello"'))
        self.assertIn('local function _nv_player_from_hit(', hello)
        self.assertNotIn('local function _nv_live(', hello)
        damage = compile_source(source.format('damage player by 5'))
        self.assertIn('local function _nv_damage(', damage)
        self.assertIn('local function _nv_live(', damage)
        self.assertNotIn('local function _nv_heal(', damage)
        for text in ['GetPlayerFromCharacter', 'xpcall(function()', 'task.delay(1,', 'ctx.player.Character == ctx.character', 'TakeDamage(amount)']:
            self.assertIn(text, damage)

    def test_dependencies_are_ordered_deduplicated_and_deterministic(self):
        selected = select_helpers({'_nv_damage', '_nv_heal'})
        names = [name for name, source in selected]
        self.assertEqual(len(names), len(set(names)))
        self.assertLess(names.index('_nv_number'), names.index('_nv_damage'))
        self.assertLess(names.index('_nv_live'), names.index('_nv_heal'))
        self.assertEqual(selected, select_helpers(['_nv_heal', '_nv_damage', '_nv_damage']))
        self.assertNotIn('_nv_create', names)

    def test_missing_or_cyclic_dependency_fails_closed(self):
        for graph, root in [({}, 'missing'), ({'a': Helper('', ('missing',))}, 'a'),
                            ({'a': Helper('', ('b',)), 'b': Helper('', ('a',))}, 'a')]:
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                select_helpers([root], helpers=graph)

    def test_helper_bodies_equal_frozen_runtime_and_dependencies_are_complete(self):
        aliases = {'_nv_tokens': '_nv_rate', '_nv_clock': '_nv_rate'}
        globals_ = set(HELPERS) | {'_nv_ro', '_nv_limits'} | set(aliases)
        for name, helper in HELPERS.items():
            with self.subTest(helper=name):
                self.assertIn(helper.source, FROZEN)
                closure = dict(select_helpers([name]))
                symbols = set(re.findall(r'\b_nv_\w+\b', helper.source)) & globals_
                for symbol in symbols:
                    self.assertIn(aliases.get(symbol, symbol), closure)

    def test_loop_action_vector_and_nested_expression_dependencies(self):
        cases = [('count i from 1 to 2\nshow i\nend', ['_nv_integer', '_nv_stop', '_nv_step']),
                 ('action add with n\nshow n + 2\nend\ndo add with 1', ['_nv_number', '_nv_call', '_nv_calc']),
                 ('remember x as 2\ncreate a part\npaint part number 1 rgb x 0 255', ['_nv_integer', '_nv_property']),
                 ('remember x as 2\nshow -x', ['_nv_number']),
                 ('while false\ncontinue\nend', ['_nv_step'])]
        for source, names in cases:
            code = compile_source(source)
            for name in names:
                self.assertIn('local function ' + name + '(', code)

    def test_unused_action_body_keeps_its_guards_without_global_context(self):
        code = compile_source('action make\ncreate a part\nend')
        self.assertIn('local function _nv_create(', code)
        self.assertNotIn('local _nv_ctx =', code)
        self.assertNotIn('local _nv_objects =', code)

    def test_representative_sizes_match_original_baseline_and_comments_survive(self):
        expected = {'numeric': (133, 7799), 'coordinate': (139, 8186), 'touch_only': (189, 10277),
                    'hello': (5, 196), 'interactive_game': (224, 11517), 'language_tour': (309, 14797)}
        for name, sizes in measurements().items():
            with self.subTest(program=name):
                self.assertEqual((sizes['before']['lines'], sizes['before']['bytes']), expected[name])
                self.assertLessEqual(sizes['after']['bytes'], sizes['before']['bytes'])
        for path in (ROOT / 'examples').glob('*.nir'):
            if path.stem == 'reverse-input': continue
            source = path.read_text(encoding='utf-8')
            language = 'ro' if path.stem.endswith('-ro') or path.stem == 'casa' else 'en'
            markers = lambda code: re.findall(r'^\s*-- Nirvana line \d+$', code, re.M)
            self.assertEqual(markers(compile_source(source, language)), markers(reference_output(source, language)))


# Replay the existing optimized runtime assertions with the independent old
# runtime. This covers object creation, property safety, loops, actions, damage,
# healing, per-player locks, respawns, ForceFields and every resource budget.
class LegacyM2RuntimeTests(test_m2.LuauM2Tests):
    def run_luau(self, *args, **kwargs):
        with patch.object(test_m2, 'compile_source', legacy_compile):
            return super().run_luau(*args, **kwargs)


class LegacyExpansionRuntimeTests(test_expansion.ExpansionRuntimeTests):
    def run_luau(self, *args, **kwargs):
        with patch.object(test_expansion, 'compile_source', legacy_compile):
            return super().run_luau(*args, **kwargs)


class LegacyIntelligenceRuntimeTests(test_intelligence.IntelligenceRuntimeTests):
    def run_luau(self, *args, **kwargs):
        with patch.object(test_intelligence, 'compile_source', legacy_compile):
            return super().run_luau(*args, **kwargs)


@unittest.skipUnless(test_m2.LUAU.is_file() and test_m2.COMPILER.is_file(), 'Official Luau toolchain required')
class StabilizationRuntimeTests(unittest.TestCase):
    def run_both(self, source, assertions, language='en'):
        host = (ROOT / 'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8')
        results = []
        for compiler in [compile_source, legacy_compile]:
            with tempfile.TemporaryDirectory() as folder:
                file = Path(folder) / 'parity.luau'
                file.write_text(host + compiler(source, language) + '\n' + assertions, encoding='utf-8')
                syntax = subprocess.run([str(test_m2.COMPILER), '--null', str(file)], capture_output=True, text=True, encoding='utf-8', timeout=15)
                self.assertEqual(syntax.returncode, 0, syntax.stderr)
                run = subprocess.run([str(test_m2.LUAU), str(file)], capture_output=True, text=True, encoding='utf-8', timeout=15)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                results.append(run.stdout)
        self.assertEqual(*results)

    def test_reported_corrected_coordinates_execute(self):
        self.run_both('remember height as 10\ncreate a part\nmove part number 1 to 0, height plus 5, 0\nanchor part number 1',
                      'assert(#objects==1 and objects[1].Position[2]==15 and objects[1].Anchored and objects[1].Parent==workspace)')

    def test_adversarial_strings_stay_data_and_roundtrip_bytes(self):
        value = '\"; error("injected") -- \\ 😀\n\t\x00 _nv_damage </pre><script>bad()</script>'
        literal = json.dumps(value, ensure_ascii=False)
        self.run_both('remember text as ' + literal + '\nshow text',
                      'assert(_nv_v1 == ' + quote(value) + ')')

    def test_dynamic_division_and_text_length_checks_survive(self):
        for source, assertion in [
            ('remember zero as 0\ncreate a part named pad\nwhen player touches pad\nshow 1 / zero\nend', 'assert(string.find(warnings[1],"divide by zero",1,true))'),
            ('remember text as "' + 'a' * 200 + '"\ncreate a part named pad\nwhen player touches pad\nrepeat 6 times\nset text to text .. text\nend\nend', 'assert(string.find(warnings[1],"4096",1,true))')]:
            self.run_both(source, 'local _,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1);' + assertion)

    def test_numeric_guards_reject_nonfinite_types_and_fractional_counts(self):
        self.run_both('remember n as 1\ncount i from 1 to 1\nshow i\nend', '''
for _,value in ipairs({math.huge,-math.huge,0/0,"1",false}) do
    local ok,message=pcall(function() _nv_number(value,7,0,10) end)
    assert(not ok and string.find(message,"Nirvana line 7",1,true))
end
local ok,message=pcall(function() _nv_integer(1.5,8,0,10) end)
assert(not ok and string.find(message,"whole number",1,true))
''')


if __name__ == '__main__':
    unittest.main()
