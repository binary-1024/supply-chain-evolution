#!/usr/bin/env python3
"""Build the site and offline edition from reviewed JSON. Python standard library only."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import json, re, sys
from editions import editions, archive
from coverage_report import report

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/binary-1024/supply-chain-evolution'
SITE = 'https://binary-1024.github.io/supply-chain-evolution/'
LIBRARY = 'https://binary-1024.github.io/library/'
DATE = '2026-12-29'
CHECK = '--check' in sys.argv
DOWNLOADS = [
 ('downloads/supply-chain-atlas.zip','全套离线资料包','解压后打开 index.html，含图谱、手册、图册和数据','ZIP'),
 ('downloads/atlas.html','单文件交互图谱','保存到本地，断网也能搜索、对照和做案例','HTML'),
 ('output/pdf/supply-chain-atlas.pdf','研读图册','按主题阅读，带书签、目录与参考资料链接','PDF'),
 ('downloads/atlas.md','全书文字版','节点、史实、案例与出处，适合全文检索','MD'),
 ('downloads/timeline.opml','年代大纲','按时期展开全部历史节点','OPML'),
 ('downloads/topics.opml','专题大纲','按四个领域与十六条脉络组织','OPML'),
 ('downloads/risks.opml','风险大纲','沿风险类型读漏洞、攻击、投毒研究与中断复盘','OPML'),
 ('data/atlas.json','结构化数据','原始条目、资料、年表和案例规则','JSON')
]

def read(path):
    return (ROOT/path).read_text('utf8')

def load(name):
    return json.loads(read(f'data/{name}.json'))

def get_data():
    db = dict(date=DATE,url=SITE,**load('guide'))
    for book in db['books']:
        book['topics']=load(book['id'])
    for key in ('tours','cases','incidents','risks','comparisons','sources','companions'):
        db[key]=load(key)
    return db

def render(template,**kw):
    kw['library'] = LIBRARY
    kw['home'] = ('<a class="library-home" href="'+LIBRARY+'" aria-label="返回书房，人工智能书房" title="返回人工智能书房">'
                  '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M3.5 10.5 12 3l8.5 7.5V21H15v-7H9v7H3.5Z"/></svg>返回书房</a>')
    return re.sub(r'@@([a-z]+)@@',lambda m:str(kw[m[1]]),template)

def write(path,data):
    target=ROOT/path
    output=data.encode('utf8') if isinstance(data,str) else data
    if target.exists() and target.read_bytes()==output:
        return
    if CHECK:
        raise ValueError(f'Out of date: {path}. Run python3 scripts/build.py.')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(output)
    print(path,len(output))

def data_uri(path,mime):
    return 'data:'+mime+';base64,'+b64encode((ROOT/path).read_bytes()).decode('ascii')

def embed_fonts(css):
    return re.sub(r'url\(["\']?(fonts/[A-Za-z0-9.-]+)["\']?\)',lambda m:'url('+data_uri('assets/'+m[1],'font/woff2')+')',css)

def page(db,offline=False):
    topics=[topic for book in db['books'] for topic in book['topics']]
    events=[e for topic in topics for e in topic['events']]
    packed=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    root=SITE if offline else ''
    mark='assets/mark.svg'
    # Keep fragment navigation from re-requesting the tab icon on every route.
    favicon=data_uri(mark,'image/svg+xml')
    css=read('assets/site.css')
    js=read('assets/app.js')
    rev=sha256((css+js).encode()).hexdigest()[:10]
    if offline:
        mark=favicon
        style='<style>'+embed_fonts(css)+'</style>'
        script='<script>'+js+'</script>'
    else:
        style='<link rel="preload" href="assets/fonts/reader.woff2" as="font" type="font/woff2" crossorigin>\n  <link rel="preload" href="assets/fonts/song.woff2" as="font" type="font/woff2" crossorigin>\n  <link href="assets/site.css?v='+rev+'" rel="stylesheet">'
        script='<script src="assets/app.js?v='+rev+'"></script>'
    downloads=''.join(f'<a href="{root}{path}"'+('' if offline or kind=='PDF' else ' download')+
                      f'><b>{kind}</b><span>{name}<small>{text}</small></span><svg class="icon" aria-hidden="true"><use href="#download"/></svg></a>'
                      for path,name,text,kind in DOWNLOADS)
    if offline:
        downloads='<p>这是单文件版。以下下载、原始资料与独立研读手册需要联网。</p>'+downloads
    description=f'从 1955 年的用户协作到 2026 年的智能体委托。沿 {len(events)} 个节点，追溯开源软件、构建交付、开放模型与 Agent 供应链的历史。对读组件漏洞、真实攻击、开源包与大模型投毒研究，附 {len(db["sources"])} 份资料。'
    return render(read('scripts/templates/index.html'),plate=read('assets/plate.svg'),data=packed,
                  periods=len(db['periods']),topics=len(topics),events=len(events),sources=len(db['sources']),
                  description=description,repo=REPO,site=SITE,date=DATE.replace('-','.'),mark=mark,favicon=favicon,
                  downloads=downloads,style=style,script=script,root=root)

def main():
    db=get_data()
    write('COVERAGE.md',report(db))
    write('data/atlas.json',json.dumps(db,ensure_ascii=False,indent=2)+'\n')
    write('index.html',page(db))
    write('downloads/atlas.html',page(db,True))
    editions(db,read,render,write,REPO)
    if '--no-zip' not in sys.argv:
        archive(db,ROOT,write,embed_fonts)

if __name__=='__main__':
    main()
