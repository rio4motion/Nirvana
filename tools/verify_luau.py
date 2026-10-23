"""Official Luau syntax checks plus an explicitly simulated host scene check."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nirvana.compiler import compile_source
from nirvana.limits import MAX_PARTS

HOST = r'''
-- Test doubles only: this is not the Roblox engine.
local objects = {}
local writes = {}
local workspace = { existing = "untouched" }
local Instance = {}
local Color3 = {}
local Vector3 = {}
function Color3.fromRGB(r, g, b) return {r, g, b} end
function Vector3.new(x, y, z) return {x, y, z} end
function Instance.new(kind)
    assert(kind == "Part")
    local values = {Name = "Part"}
    local object = setmetatable({}, {
        __index = values,
        __newindex = function(_, key, value)
            values[key] = value
            table.insert(writes, key)
        end
    })
    table.insert(objects, object)
    return object
end
'''
ASSERTIONS = r'''
local expected = {
    {"house", {0,255,0}, {8,8,8}, {-16,4,-20}},
    {"tower", {0,0,255}, {6,14,6}, {0,7,-20}},
    {"stage", {255,165,0}, {10,4,8}, {16,2,-20}},
    {"Part", {255,0,0}, {4,4,4}, {-5,2,-6}},
    {"Part", {128,0,128}, {4,4,4}, {5,2,-6}},
}
assert(#objects == 5, "Expected five parts")
assert(workspace.existing == "untouched")
for i, object in ipairs(objects) do
    assert(object.Name == expected[i][1], "Incorrect displayed name")
    assert(object.Anchored == true and object.Parent == workspace)
    for axis = 1, 3 do
        assert(object.Color[axis] == expected[i][2][axis], "Incorrect color")
        assert(object.Size[axis] == expected[i][3][axis], "Incorrect size")
        assert(object.Position[axis] == expected[i][4][axis], "Incorrect position")
    end
end
for i = #writes - 4, #writes do
    assert(writes[i] == "Parent", "Explicit placement order changed")
end
print("HOST FIXTURE PASS: five parts, names, colors, sizes, positions, anchoring, placement")
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-dir', type=Path, default=ROOT / '.tools/luau')
    args = parser.parse_args()
    suffix = '.exe' if sys.platform == 'win32' else ''
    compiler = args.tool_dir / ('luau-compile' + suffix)
    runtime = args.tool_dir / ('luau' + suffix)
    if not compiler.is_file() or not runtime.is_file():
        parser.error('Install official Luau release binaries; see docs/VALIDATION.md.')
    examples = sorted((ROOT / 'examples').glob('*.luau'))
    if not examples:
        parser.error('Build the example programs first.')
    for name, language in (('hello', 'en'), ('demo', 'en'), ('demo-ro', 'ro'), ('casa', 'ro'), ('interactive_game', 'en'), ('interactive_game-ro', 'ro'), ('language_tour', 'en'), ('language_tour-ro', 'ro'), ('language_intelligence','en'), ('language_intelligence-ro','ro'), ('coordinate_expressions','en'), ('coordinate_expressions-ro','ro'), ('interactive_score_button','en'), ('interactive_score_button-ro','ro')):
        fresh = compile_source((ROOT / f'examples/{name}.nir').read_text(encoding='utf-8'), language)
        if fresh != (ROOT / f'examples/{name}.luau').read_text(encoding='utf-8'):
            parser.error(f'Generated example is stale: {name}.luau. Rebuild it first.')
    for name,language in [('systems_sprint','en'),('systems_sprint-ro','ro'),('interop_tour','en'),('interop_tour-ro','ro'),('natural_functions','en'),('natural_functions-ro','ro'),('natural_calls','en'),('natural_calls-ro','ro'),('natural_answers','en'),('natural_answers-ro','ro')]:
        fresh=compile_source((ROOT/f'examples/{name}.nir').read_text(encoding='utf-8'),language)
        if fresh!=(ROOT/f'examples/{name}.luau').read_text(encoding='utf-8'):parser.error(f'Generated example is stale: {name}.luau.')
    with tempfile.TemporaryDirectory(prefix='nirvana-luau-') as folder:
        folder = Path(folder)
        edge = folder / 'edge.luau'
        edge.write_text(compile_source('build a part called "casă \\"quoted\\""\nbuild a part called workspace\nbuild a part called end\npaint all parts rgb 1 2 3\nmove part number 1 to -1.25 3e2 0'), encoding='utf-8')
        boundary = folder / 'quantity-boundary.luau'
        boundary.write_text(compile_source(f'build {MAX_PARTS} parts\ncolor all parts blue\nsize all parts to 4 5 6\nmove all parts to -1 2 3\nanchor all parts'), encoding='utf-8')
        m2_boundary = folder / 'm2-boundary.luau'
        m2_boundary.write_text(compile_source(f'build {MAX_PARTS} parts\n' + '\n'.join(f'remember n{i} as 0' for i in range(32)) + '\nrepeat 2 times\nif n0 at least 0\ncolor all parts blue\nend\nend\nwhen player touches part number 1\ndamage player by 1\nwait 0 seconds\nheal player by 1\nend'), encoding='utf-8')
        nesting_boundary = folder / 'm2-nesting-boundary.luau'
        nesting_boundary.write_text(compile_source('\n'.join(f'remember n{i} as 0' for i in range(32)) + '\n' + 'repeat 1 times\n' * 16 + f'build {MAX_PARTS} parts\ncolor all parts red\n' + 'end\n' * 16), encoding='utf-8')
        result = subprocess.run([str(compiler), '--null', *map(str, examples), str(edge), str(boundary), str(m2_boundary), str(nesting_boundary)], capture_output=True, text=True)
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            return result.returncode
        print(f'Official Luau syntax: {len(examples) + 4} files passed, including M1/M2 quantity/nesting boundaries.')
        for name in ('demo', 'demo-ro'):
            harness = folder / (name + '-host.luau')
            harness.write_text(HOST + (ROOT / f'examples/{name}.luau').read_text(encoding='utf-8') + ASSERTIONS, encoding='utf-8')
            result = subprocess.run([str(runtime), str(harness)], check=True, capture_output=True, text=True)
            print(f'{name}: {result.stdout.strip()}')
    print('Host fixtures use simulated APIs. Roblox Studio execution is NOT verified by these checks.')


if __name__ == '__main__':
    raise SystemExit(main())
