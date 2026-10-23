"""Syntax-check and execute accepted checklist probes in the simulated host.

Behavior assertions live in the focused regression tests. This smoke check
proves syntax/execution without host warnings, not full Luau or Studio support.
"""
import json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nirvana.compiler import compile_source
from nirvana.diagnostics import NirvanaError


def main():
    tool=ROOT/'.tools/luau';compiler=tool/'luau-compile.exe';runtime=tool/'luau.exe'
    if not compiler.is_file() or not runtime.is_file():raise SystemExit('Official Luau toolchain unavailable; see docs/VALIDATION.md.')
    checklist=json.loads((ROOT/'tools/coverage_checklist.json').read_text(encoding='utf-8'))
    host=(ROOT/'tests/fixtures/roblox_m2_host.luau').read_text(encoding='utf-8');passed=0;rejected=0
    with tempfile.TemporaryDirectory(prefix='nirvana-coverage-') as directory:
        for row in checklist['categories']:
            for n,source in enumerate(row['probes']):
                try:code=compile_source(source)
                except NirvanaError:rejected+=1;continue
                file=Path(directory)/f'{row["id"]}-{n}.luau'
                file.write_text(host+'\nschedule(coroutine.create(function()\n'+code+'\nend))\nadvance(10)\nassert(#warnings==0, table.concat(warnings,"\\n"))\n',encoding='utf-8',newline='\n')
                for command in [[str(compiler),'--null',str(file)],[str(runtime),str(file)]]:
                    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=20)
                    if result.returncode:raise RuntimeError(f'{row["id"]}-{n}: {result.stdout}{result.stderr}')
                passed+=1
    print(f'Coverage probes: {passed} accepted, syntax-checked and executed without simulated host warnings; {rejected} rejected. Not Studio execution.')


if __name__=='__main__':main()
