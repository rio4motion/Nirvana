"""Small loopback-only editor demonstration. No dependencies and no code execution."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
from .assistance import assist, _pack
from .compiler import compile_source
from .diagnostics import NirvanaError


def example(language, kind='basics'):
    if kind=='systems':
        return json.loads(files('nirvana').joinpath('data','sprint_examples.json').read_text(encoding='utf-8'))[language]
    pack=_pack(language)
    def line(op,**values):
        rule=next(r for r in pack.rules if r.op==op and {t[1:-1] for t in r.tokens if t.startswith('{')}==set(values))
        return rule.pattern.format(**values)
    if kind=='score':
        return '\n'.join((line('create',name='ScoreButton'),line('size',reference='ScoreButton',x=6,y=1,z=6),
                         line('position',reference='ScoreButton',x=0,y=3,z=-8),line('anchor',reference='ScoreButton'),
                         line('prompt',reference='ScoreButton'),line('prompt_key',reference='ScoreButton',key='E'),
                         line('stat',name='Score',value=0),line('interact',reference='ScoreButton'),
                         '    '+line('stat_increase',name='Score',amount=10),line('end')))+'\n'
    return '\n'.join((line('remember',name='health',value=100),line('remember',name='enabled',value=next(k for k,v in pack.logic['booleans'].items() if v)),
                     line('create',name='platform'),line('size',reference='platform',x=12,y=1,z=12),line('anchor',reference='platform'),
                     line('count',name='step',start=1,stop=3),line('increase',name='health',amount='step * 2'),line('end'),line('show',value='health')))+'\n'


def browser_offsets(result,source):
    def offset(n): return len(source[:n].encode('utf-16-le'))//2
    result['cursor']=offset(result['cursor'])
    for completion in result['completions']:
        completion['start']=offset(completion['start']); completion['end']=offset(completion['end'])
    for diagnostic in result['diagnostics']:
        diagnostic['start']=offset(diagnostic['start']); diagnostic['end']=offset(diagnostic['end'])
        for correction in diagnostic['corrections']:
            correction['start']=offset(correction['start']); correction['end']=offset(correction['end'])
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def reply(self,data,status=200,content_type='application/json; charset=utf-8'):
        body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        path=self.path.split('?',1)[0]
        assets={'/':('index.html','text/html'),'/editor.js':('editor.js','text/javascript'),'/editor.css':('editor.css','text/css')}
        if path in assets:
            name,mime=assets[path]
            return self.reply(files('nirvana').joinpath('editor',name).read_bytes(),content_type=mime+'; charset=utf-8')
        if path=='/api/example':
            from urllib.parse import urlsplit, parse_qs
            query=parse_qs(urlsplit(self.path).query)
            language=query.get('language',['en'])[0]
            kind=query.get('kind',['basics'])[0]
            if language not in {'en','ro'} or kind not in {'basics','score','systems'}: return self.reply(dict(error='Unknown example or language.'),400)
            return self.reply(dict(source=example(language,kind)))
        self.reply(dict(error='Not found'),404)

    def do_POST(self):
        origin=self.headers.get('Origin')
        if origin and origin not in {f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}:
            return self.reply(dict(error='Use this editor from its local address.'),403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=2_097_152: raise ValueError('Request is too large or empty.')
            data=json.loads(self.rfile.read(size)); source=data['source']; language=data.get('language','en')
            if not isinstance(source,str) or language not in {'en','ro'}: raise ValueError('Invalid source or language.')
            if len(source)>1_048_576: raise ValueError('Source exceeds 1 MiB.')
            if self.path=='/api/assist':
                cursor=data.get('cursor',len(source.encode('utf-16-le'))//2)
                if type(cursor) is not int or not 0<=cursor<=len(source.encode('utf-16-le'))//2: raise ValueError('Invalid cursor.')
                position=len(source.encode('utf-16-le')[:cursor*2].decode('utf-16-le',errors='ignore'))
                end=data.get('selectionEnd',cursor)
                if type(end) is not int or not cursor<=end<=len(source.encode('utf-16-le'))//2: raise ValueError('Invalid selection.')
                selection_end=len(source.encode('utf-16-le')[:end*2].decode('utf-16-le',errors='ignore'))
                return self.reply(browser_offsets(assist(source,position,language,selection_end=selection_end,limits=data.get('limits')),source))
            if self.path=='/api/compile': return self.reply(dict(luau=compile_source(source,language,limits=data.get('limits'))))
            self.reply(dict(error='Not found'),404)
        except NirvanaError as error:
            self.reply(dict(error=error.diagnostic.format()),422)
        except (ValueError,KeyError,TypeError,UnicodeError) as error:
            self.reply(dict(error=str(error)),400)


def create_server(port=8765):
    class EditorServer(ThreadingHTTPServer):
        # Windows SO_REUSEADDR can let two old/new editors share one port.
        # Fail clearly instead of serving a mixture of cached compiler versions.
        allow_reuse_address=False
    return EditorServer(('127.0.0.1',port),Handler)


def serve(port=8765):
    server=create_server(port)
    print(f'Nirvana editor: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
    return 0
