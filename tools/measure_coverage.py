"""Compile the fixed checklist in an explicitly selected checkout; emit JSON."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def measure(checkout):
    checklist=json.loads((ROOT/'tools/coverage_checklist.json').read_text(encoding='utf-8'))
    code='''import json,sys
from nirvana.compiler import compile_source
from nirvana.diagnostics import NirvanaError
results=[]
for source in json.load(sys.stdin):
 try: compile_source(source);results.append(True)
 except (NirvanaError,ValueError,KeyError):results.append(False)
json.dump(results,sys.stdout)
'''
    probes=[source for row in checklist['categories'] for source in row['probes']]
    result=subprocess.run([sys.executable,'-X','utf8','-c',code],input=json.dumps(probes),cwd=checkout,capture_output=True,text=True,encoding='utf-8',check=True)
    accepted=iter(json.loads(result.stdout));rows=[]
    for row in checklist['categories']:
        flags=[next(accepted) for _ in row['probes']]
        rows.append(dict(id=row['id'],criterion=row['criterion'],accepted=flags,score=sum(flags)/len(flags)))
    score=sum(row['score'] for row in rows)
    return dict(checkout=str(checkout),categories=len(rows),score=score,percentage=round(score/len(rows)*100,2),rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--checkout',type=Path,default=ROOT);parser.add_argument('--out',type=Path)
    args=parser.parse_args();result=measure(args.checkout.resolve());text=json.dumps(result,indent=2)+'\n'
    if args.out:args.out.write_text(text,encoding='utf-8',newline='\n')
    print(text)
