"""Bundle browser examples from the reviewed .nir files; check their parity."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nirvana.compiler import compile_ir
from nirvana.ir import trace


def build():
    result={language:(ROOT/'examples'/f'systems_sprint{suffix}.nir').read_text(encoding='utf-8') for language,suffix in [('en',''),('ro','-ro')]}
    # The English article adds no semantic meaning; all values/lines are equal.
    assert trace(compile_ir(result['en']))==trace(compile_ir(result['ro'],'ro'))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
    target=ROOT/'nirvana/data/sprint_examples.json';result=build()
    if args.check:
        if json.loads(target.read_text(encoding='utf-8'))!=result:p.error('Browser examples are stale. Run tools/build_sprint_examples.py.')
        print('Bundled sprint examples match source; English/Romanian IR parity passed.')
    else:
        target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
        print('Bundled bilingual systems examples.')
