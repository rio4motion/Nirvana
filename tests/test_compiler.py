import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from nirvana.compiler import compile_ir, compile_source, translate_luau
from nirvana.diagnostics import NirvanaError
from nirvana.ir import Create, SetProperty, trace
from nirvana.language_pack import PackError, from_dict, load_pack
from nirvana.luau_reader import read_luau
from nirvana.limits import MAX_PARTS

ROOT = Path(__file__).resolve().parents[1]


class CompilerTests(unittest.TestCase):
    def test_requested_example(self):
        luau = compile_source("build a part called house\ncolor house green\nplace house in workspace")
        self.assertEqual(luau.splitlines()[1:], [
            'local house = Instance.new("Part")', 'house.Name = "house"',
            'house.Color = Color3.fromRGB(0, 255, 0)', 'house.Parent = workspace'])

    def test_romanian_equivalence(self):
        en = compile_ir('build a part called casă\ncolor casă green\nplace casă in workspace')
        ro = compile_ir('creează o piesă numită casă\ncolorează casa în verde\npune casa în workspace', 'ro')
        self.assertEqual(trace(en), trace(ro))
        self.assertIn('Name = "casă"', compile_source('creează o piesă numită casă', 'ro'))

    def test_romanian_all_commands(self):
        source = 'creează 2 piese\ncolorează toate piesele în albastru\nancorează toate piesele\ndimensionează piesa numărul 1 la 4 5 6\nmută piesa numărul 2 la -4 5 6\ndezancorează piesa numărul 2\npune toate piesele în workspace'
        self.assertEqual(len([op for op in compile_ir(source, 'ro').operations if isinstance(op, Create)]), 2)
        self.round_trip(source, 'ro')

    def test_unnamed_default_names_and_unique_ids(self):
        result = compile_source('build 5 parts')
        self.assertEqual(result.count('Instance.new("Part")'), 5)
        self.assertEqual(result.count('.Parent = workspace'), 5)
        self.assertNotIn('.Name', result)
        self.assertIn('local part_5 =', result)

    def test_all_parts_is_source_order_snapshot(self):
        program = compile_ir('build 2 parts\ncolor all parts blue\nbuild a part')
        colors = [op for op in program.operations if isinstance(op, SetProperty) and op.property == 'Color']
        self.assertEqual(colors[0].ids, ('obj1', 'obj2'))
        self.assertEqual(colors[0].value, (0, 0, 255))

    def test_properties_and_rename(self):
        self.round_trip('build a part\nname the part as tower\nsize tower to 4 6 8\nmove tower to -10 4 2.5\nanchor tower\nunanchor tower\npaint tower rgb 12 34 56')

    def test_names_preserved_and_safe_variables(self):
        source = 'build a part called "My house"\nbuild a part called workspace\nbuild a part called part_1\ncolor "My house" green\ncolor workspace blue\ncolor part_1 red'
        luau = compile_source(source)
        self.assertIn('Name = "My house"', luau)
        self.assertNotIn('local workspace =', luau)
        declarations = [line.split()[1] for line in luau.splitlines() if line.startswith('local ')]
        self.assertEqual(len(declarations), len(set(declarations)))
        self.round_trip(source)

    def test_quoted_selector_name(self):
        source = 'build a part called "all parts"\nbuild a part\ncolor "all parts" green\ncolor all parts blue'
        colors = [op for op in compile_ir(source).operations if isinstance(op, SetProperty) and op.property == 'Color']
        self.assertEqual(colors[0].ids, ('obj1',))
        self.assertEqual(colors[1].ids, ('obj1', 'obj2'))

    def test_normalization_and_comments(self):
        self.assertIn('Color3', compile_source('BUILD a PART called House # comment\ncolor house green'))
        self.assertIn('Color3', compile_source('creează o piesă numită casă\ncolorează casa în verde', 'ro'))

    def test_order_and_explicit_parenting(self):
        code = compile_source('build a part\nplace the part in workspace\ncolor the part green')
        self.assertLess(code.index('.Parent'), code.index('.Color'))
        self.assertEqual(code.count('.Parent'), 1)

    def test_unknown_reference(self):
        self.error('build a part\ncolor house green', 'unknown_reference', 2)
        self.error('color all parts blue\nbuild a part', 'empty_selection', 1)
        self.error('build a part\ncolor part number 2 red', 'unknown_reference', 2)

    def test_ambiguous_reference(self):
        self.error('build 2 parts\ncolor the part green', 'ambiguous_reference', 2)
        self.error('build a part called house\nbuild a part called house\ncolor house green', 'ambiguous_reference', 3)
        self.error('creează o piesă numită casă\ncreează o piesă numită casa\ncolorează casa în verde', 'ambiguous_reference', 3, 'ro')

    def test_rename_changes_resolution(self):
        self.error('build a part called old\nname old as new\ncolor old red', 'unknown_reference', 3)

    def test_invalid_quantities(self):
        for n in (0, -1, MAX_PARTS + 1):
            with self.subTest(n=n):
                self.error(f'build {n} parts', 'quantity', 1)
        self.error(f'build {MAX_PARTS} parts\nbuild a part', 'quantity', 2)

    def test_maximum_quantity_round_trip(self):
        self.round_trip(f'build {MAX_PARTS} parts\ncolor all parts blue\nanchor all parts\nsize all parts to 4 5 6\nmove all parts to -1 2 3')

    def test_invalid_properties(self):
        for command, code in [('size the part to 0 1 1', 'size'), ('size the part to 2049 1 1', 'size'),
                              ('move the part to 1e999 0 0', 'number'), ('paint the part rgb 0 1.5 0', 'rgb'),
                              ('paint the part rgb 256 0 0', 'rgb')]:
            with self.subTest(command=command):
                self.error('build a part\n' + command, code, 2)
        self.error('build a part called ""', 'name', 1)
        self.error('build a part called "bad\\nname"', 'name', 1)

    def test_friendly_syntax_error(self):
        try:
            compile_source('colur hous green')
        except NirvanaError as exc:
            self.assertIn("color house green", exc.diagnostic.suggestion)
            self.assertIn('1 | colur hous green', exc.diagnostic.format())
        else:
            self.fail('Expected a diagnostic')
        self.error('fly house', 'syntax', 1)
        self.error('build a part called "broken', 'syntax', 1)

    def test_unparented_part(self):
        source = 'build a part without a parent\ncolor the part green'
        self.assertNotIn('.Parent', compile_source(source))
        self.round_trip(source)

    def test_numbered_identity_with_duplicates(self):
        self.round_trip('build a part called same\nbuild a part called same\ncolor part number 1 red\ncolor part number 2 blue')

    def test_round_trip_languages(self):
        source = 'build 3 parts\ncolor all parts blue\nmove part number 2 to 1 3 8\nanchor all parts'
        original = compile_ir(source)
        for language in ('en', 'ro'):
            output = translate_luau(compile_source(source), language)
            self.assertEqual(trace(original), trace(compile_ir(output, language)))

    def test_reverse_requested_example(self):
        output = translate_luau('local newPart = Instance.new("Part")\nnewPart.Parent = workspace')
        self.assertEqual(output, 'build a part\nplace the part in workspace\n')

    def test_reverse_without_parent_remains_unparented(self):
        code = 'local p = Instance.new("Part")'
        output = translate_luau(code)
        self.assertIn('without a parent', output)
        self.assertEqual(trace(read_luau(code)), trace(compile_ir(output)))

    def test_reverse_structural_whitespace_comments_strings(self):
        code = '--[=[ comment\n ]=]\nlocal p=Instance . new (\'Part\', game.Workspace); p.Name="casă--\\\"test"; p.Position=Vector3.new(-1,2.5,3e1); -- tail\np.Anchored=true'
        original = read_luau(code)
        self.assertEqual(trace(original), trace(compile_ir(translate_luau(code))))

    def test_reverse_rejects_unsupported_and_malformed(self):
        snippets = [
            'print("hello")', 'local p = Instance.new("Folder")',
            'local p = Instance.new("Part")\np.Transparency = 0.5',
            'local p = Instance.new("Part")\np.Parent = nil',
            'local p = Instance.new("Part")\np.Color = Color3.new(1, 0, 0)',
            'local p = Instance.new("Part")\nif true then p.Anchored=true end',
            'local p = Instance.new("Part")\nlocal p = Instance.new("Part")',
            'local workspace = Instance.new("Part")',
            'local p = Instance.new("Part")\np.Name="\\ztest"',
            'local p = Instance.new("Part")\np.Name="broken',
            '--[[ unterminated', 'local p = Instance.new("Part")\np.Size = Vector3.new(0,1,1)',
            'local p = Instance.new("Part")\np.Name = "a" .. "b"',
            'local p = Instance.new("Part")\nreturn p',
        ]
        for source in snippets:
            with self.subTest(source=source), self.assertRaises(NirvanaError):
                translate_luau(source)

    def error(self, source, code, line, language='en'):
        with self.assertRaises(NirvanaError) as caught:
            compile_ir(source, language)
        self.assertEqual(caught.exception.diagnostic.code, code)
        self.assertEqual(caught.exception.diagnostic.line, line)

    def round_trip(self, source, language='en'):
        original = compile_ir(source, language)
        luau = compile_source(source, language)
        self.assertEqual(trace(original), trace(read_luau(luau)))
        self.assertEqual(trace(original), trace(compile_ir(translate_luau(luau, language), language)))


class PackTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'nirvana/packs/en.json').read_text(encoding='utf-8'))

    def test_different_word_order(self):
        self.data['rules'][5]['pattern'] = 'tint {color} onto {reference}'
        self.data['render']['color'] = 'tint {color} onto {reference}'
        pack = from_dict(self.data)
        self.assertEqual(trace(compile_ir('build a part\ntint blue onto the part', pack=pack)), trace(compile_ir('build a part\ncolor the part blue')))

    def test_malformed_pack(self):
        mutations = [
            lambda p: p.update(schema_version=2), lambda p: p.update(extra=True),
            lambda p: p['rules'][0].update(op='execute'),
            lambda p: p['rules'][0].update(defaults={'count': True}),
            lambda p: p['rules'][1].update(pattern='build {name.__class__}'),
            lambda p: p['render'].update(create_named='{name.__class__}'),
            lambda p: p['vocabulary']['colors'].update(bad=[True, 0, 0]),
            lambda p: p['vocabulary']['containers'].update(server='ServerStorage'),
            lambda p: p['diagnostics'].update(syntax='{text!r}'),
        ]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                data = copy.deepcopy(self.data)
                mutate(data)
                with self.assertRaises(PackError):
                    from_dict(data)

    def test_conflicting_rules(self):
        self.data['rules'].append(copy.deepcopy(self.data['rules'][0]))
        with self.assertRaisesRegex(PackError, 'Conflicting rules'):
            from_dict(self.data)

    def test_intersecting_nonidentical_rules(self):
        self.data['rules'].append({'op':'anchor', 'pattern':'color all parts green', 'defaults':{'value':True}})
        # Missing reference is itself malformed; use a complete intersecting rule.
        self.data['rules'][-1] = {'op':'anchor', 'pattern':'color {reference} green', 'defaults':{'value':True}}
        with self.assertRaisesRegex(PackError, 'Conflicting rules'):
            from_dict(self.data)

    def test_duplicate_json_keys_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'pack.json'
            path.write_text('{"id":"en","id":"ro"}', encoding='utf-8')
            with self.assertRaises(PackError):
                load_pack(path=path)
        with self.assertRaises(PackError):
            load_pack('../en')

    def test_intersecting_reference_forms(self):
        self.data['references']['single'].append('part number 1')
        with self.assertRaisesRegex(PackError, 'Conflicting reference'):
            from_dict(self.data)

    def test_bad_reverse_templates(self):
        self.data['render']['anchor'] = 'unanchor {reference}'
        with self.assertRaisesRegex(PackError, 'anchoring semantics'):
            from_dict(self.data)

    def test_swapped_render_values_rejected(self):
        self.data['render']['size'] = 'size {reference} to {z} {y} {x}'
        with self.assertRaisesRegex(PackError, 'changes the x value'):
            from_dict(self.data)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, '-X', 'utf8', '-m', 'nirvana', *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')

    def test_build_check_translate_custom_output(self):
        with tempfile.TemporaryDirectory() as folder:
            nir = Path(folder) / 'example.nir'
            nir.write_text('creează o piesă numită casă\ncolorează casa în verde', encoding='utf-8-sig')
            luau = Path(folder) / 'game.luau'
            for args in [('check', nir, '--language', 'ro'), ('build', nir, '--language', 'ro', '--target', 'luau', '--out', luau),
                         ('translate', luau, '--to', 'nirvana', '--language', 'ro', '--out', Path(folder) / 'back.nir')]:
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('casă', luau.read_text(encoding='utf-8'))

    def test_failure_leaves_output_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            nir = Path(folder) / 'bad.nir'
            out = Path(folder) / 'existing.luau'
            nir.write_text('unknown command', encoding='utf-8')
            out.write_text('keep me', encoding='utf-8')
            result = self.run_cli('build', nir, '--out', out)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(out.read_text(), 'keep me')

    def test_input_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            nir = Path(folder) / 'test.nir'
            nir.write_text('build a part', encoding='utf-8')
            self.assertEqual(self.run_cli('build', nir, '--out', nir).returncode, 1)
            self.assertEqual(nir.read_text(), 'build a part')

    def test_unsupported_reverse_leaves_output_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'input.luau'
            out = Path(folder) / 'keep.nir'
            source.write_text('local p = Instance.new("Part")\nprint(p)', encoding='utf-8')
            out.write_text('keep this program', encoding='utf-8')
            result = self.run_cli('translate', source, '--to', 'nirvana', '--out', out)
            self.assertEqual(result.returncode, 1)
            self.assertIn('No code was discarded', result.stderr)
            self.assertEqual(out.read_text(), 'keep this program')

    def test_unknown_pack_and_missing_file(self):
        self.assertEqual(self.run_cli('check', 'missing.nir').returncode, 1)
        result = self.run_cli('check', 'missing.nir', '--language', 'unknown')
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
