"""Check complete fenced Nirvana programs in the current M3/M4 guides."""
from pathlib import Path
import re,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nirvana.compiler import compile_source


count=0
for file in ['M3_LANGUAGE.md','M4_LANGUAGE.md']:
    text=(ROOT/'docs'/file).read_text(encoding='utf-8')
    for match in re.finditer(r'```nirvana\n(.*?)```',text,re.S):
        source=match[1]
        language='ro' if re.search(r'^(?:retine|functie|creeaza|daca)\b',source,re.M) else 'en'
        try:compile_source(source,language)
        except Exception as error:raise RuntimeError(f'{file}:{text[:match.start()].count(chr(10))+1}: {error}') from error
        count+=1
print(f'Documentation: {count} complete Nirvana programs compiled.')
