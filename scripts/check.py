"""Fail fast on inconsistent data, stale HTML, broken navigation or incomplete downloads."""
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile
import json
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

from build import ROOT, SITE, DOWNLOADS, get_data, read
from editions import Atlas, ARCHIVE, PDF


def ids(objects, field='id'):
    values=[v[field] for v in objects]
    assert len(set(values))==len(values),[x for x,n in Counter(values).items() if n>1]
    if field=='id':
        assert all(re.fullmatch(r'[a-z0-9-]+',item) for item in values)
    return set(values)


def selection(keys, available):
    """Selected entries must be distinct, nonempty and in the intended group."""
    assert keys and len(keys)==len(set(keys)) and set(keys)<=available,keys


def check_data(a):
    db=a.db
    start=db['periods'][0]['first']
    limit=date.fromisoformat(db['date'])
    books, topics, refs=ids(a.books),ids(a.topics),ids(db['sources'])
    raw_events=[e for t in a.topics for e in t['events']]
    nodes=ids(raw_events)
    ids(raw_events,'title')
    ids(db['sources'],'url')
    ids(db['periods'])
    for t in a.topics:
        dates=[e['date'] for e in t['events']]
        assert dates==sorted(dates) and dates,t['id']
        assert all(t[k] for k in ['title','intro','takeaway','question'])
    for b in a.books:
        selection(b['featured'],{e['id'] for t in b['topics'] for e in t['events']})
    for p in db['periods']:
        assert p['first']==start<=p['last'],p
        start=p['last']+1
        selection(p['featured'],{e['id'] for e in a.in_period(p)})
    assert start==limit.year+1
    for e in raw_events:
        assert re.fullmatch(r'\d{4}(-\d{2}(-\d{2})?)?',e['date']),e['id']
        parts=list(map(int,e['date'].split('-')))
        assert date(*(parts+[1]*(3-len(parts))))<=limit
        assert sum(int(e['date'][:4]) in range(p['first'],p['last']+1) for p in db['periods'])==1
        selection(e['refs'],refs)
        codes={term for term in e['terms'] if re.fullmatch(r'CVE-\d{4}-\d{4,}',term,re.I)}
        code=a.records.get(e['id'],{}).get('cve')
        assert codes==({code} if code else set()),(e['id'],codes,code)
        assert all(e[k] for k in ['title','kind','terms','question','story','example','limit'])
        assert e['kind'] in ('规范','政策','事件','论文','实践','发布','报告')
    assert set(a.cited)==refs,refs-set(a.cited)
    for r in a.refs.values():
        parts=urlsplit(r['url'])
        assert parts.scheme=='https' and parts.hostname and not parts.username and not parts.password
        assert r['title'] and r['org'] and not re.search(r'\s',r['url'])
    # Reviewed narrative fields are plain text. Disallow HTML in future data edits.
    for key in db:
        if key not in ('sources','companions'):
            assert not re.search('[<>]',json.dumps(db[key],ensure_ascii=False)),key
    cases=ids(db['cases'])
    for c in db['cases']:
        assert c['book'] in books
        selection(c['nodes'],nodes)
        assert re.fullmatch('[012]{3}', c['initial'])
        assert all(len(c[field])==3 for field in ('flow','labels','checks'))
        for row in c['checks']:
            assert len(row['options'])==3 and all(o['reason'] and o['label'] for o in row['options'])
            ids(row['options'],'label')
    events=ids(db['incidents'],'node')
    assert events=={e['id'] for e in raw_events if e['kind']=='事件'}
    for inc in db['incidents']:
        assert inc['other'] in events-{inc['node']} and inc['case'] in cases
    for r in db['tours']:
        assert r['case'] in cases and ids(r['steps'],'node')<=nodes
    for table in db['comparisons']:
        assert table['book'] in books and len(table['cols'])==4
        assert ids(table['rows'],'node')<=nodes
        assert all(len(row['cells'])==4 for row in table['rows'])
    check_risks(a, events, nodes, cases)
    check_coverage(a)
    for book in db['companions']:
        assert book['url'].startswith('https://binary-1024.github.io/agent-evolution/')
        assert ids(book['links'],'node')<=nodes
        assert all(re.fullmatch('[a-z0-9-]+',r['target']) and r['name'] for r in book['links'])
    routes={group+'/'+key for group,keys in [('node',nodes),('book',books),('topic',topics),
        ('case',cases),('tour',ids(db['tours'])),('compare',ids(db['comparisons'])),('sources',refs)] for key in keys}
    print(f'Data OK · {len(books)} domains, {len(topics)} topics, {len(nodes)} nodes, {len(refs)} sources')
    routes.update('risk/'+k for k in a.tracks)
    return routes|set('home view history time time/all topics parallel incidents risk signals tour compare case sources about companions'.split())


def check_coverage(a):
    """Check editorial selection and specific historical distinctions, without filling gaps by quota."""
    domain = {key:a.shelf[topic['id']]['id'] for key,topic in a.chapter.items()}
    for p in a.db['periods']:
        represented = {domain[e['id']] for e in a.in_period(p)}
        selected = {domain[key] for key in p['featured']}
        assert selected == represented, (p['id'], 'missing from guide', represented-selected)
    # Preserve the different date conventions behind the 2018–19 Agent reading.
    period = next(p for p in a.db['periods'] if p['id']=='inventory')
    keys = {e['id'] for e in a.in_period(period) if domain[e['id']]=='agents'}
    anchors = {
        'webdriver': ('2018-06-05', 'web-driver'),
        'skill-squatting': ('2018-08', 'skill-usenix'),
        'wizard': ('2018-11-03', 'wizard'),
        'dangerous-skills': ('2019-05', 'skill-ieee'),
        'device-grant': ('2019-08', 'device-grant'),
        'schema-dialogue': ('2019-09-12', 'sgd')
    }
    for key,(stamp,ref) in anchors.items():
        assert key in keys and a.by_id[key]['date']==stamp and ref in a.by_id[key]['refs'],key
    voice = next(t for t in a.db['tours'] if t['id']=='voice')
    for key in ('skill-squatting','dangerous-skills','alexa-review'):
        record = a.records[key]
        assert record['evidence']=='study' and 'agent' in record['tracks'],key
        assert key in {s['node'] for s in voice['steps']} and key not in a.incidents,key
    print('Coverage OK ·', len(keys), 'Agent nodes in 2018–19, voice studies distinct from incidents')


def check_risks(a, events, nodes, cases):
    risk = a.risk
    eras = ids(risk['eras'])
    tracks, proofs = ids(risk['tracks']), ids(risk['evidence'])
    assert not {'all','cve'} & tracks and 'all' not in proofs|eras
    assert all(k['name'] and k['note'] for k in a.proofs.values())
    keys = ids(risk['records'], 'node')
    assert events <= keys <= nodes
    assert ids(risk['signals'], 'node') <= nodes
    assert all(s['window'] and s['figure'] and s['unit'] and s['text'] for s in risk['signals'])
    dates = [a.by_id[k]['date'] for k in a.records]
    assert dates==sorted(dates)
    year = int(dates[0][:4])
    for era in risk['eras']:
        assert era['first']==year<=era['last'] and era['label'] and era['title'] and era['text']
        year=era['last']+1
        selection(era['nodes'],keys & {e['id'] for e in a.in_period(era)})
    assert year-1==int(a.db['date'][:4])
    for key,r in a.records.items():
        selection(r['tracks'],tracks)
        assert re.fullmatch(r'\S+',r['dateLabel']),key
        assert r['change'] and r['evidence'] in proofs
        assert (key in events)==(r['evidence']!='study'),key
        if 'cve' in r:
            assert re.fullmatch(r'CVE-\d{4}-\d{4,}', r['cve'])
    for key,t in a.tracks.items():
        assert t['book'] in ids(a.books) and t['practice'] in cases
        assert t['compare'] in ids(a.db['comparisons'])
        selection(t['controls'],nodes)
        assert all(t[k] for k in ('name','intro','question','verify','terms','short','controls'))
        expected_eras={era['id'] for era in risk['eras'] if any(
            key in a.records.get(e['id'],{}).get('tracks',[]) for e in a.in_period(era))}
        assert t['turns'] and set(t['turns'])==expected_eras,key
        grouped=[]
        for _,turn,rows in a.risk_sections(t):
            assert turn['title'] and turn['text'] and rows, (key,turn)
            grouped.extend(r['node'] for r in rows)
        assert grouped==[k for k,r in a.records.items() if key in r['tracks']],key
    print('Risk history OK ·', len(keys), 'unique records,',len(tracks),'tracks,',len(a.cves),'CVE IDs')


class Document(HTMLParser):
    def __init__(self,path):
        super().__init__()
        self.links=[]
        self.anchors=set()
        self.data=''
        self.in_db=False
        self.has_js=False
        self.feed(path.read_text('utf8'))
        self.close()

    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if 'id' in fields:
            assert fields['id'] not in self.anchors,fields['id']
            self.anchors.add(fields['id'])
        if tag=='script':
            self.has_js=True
            self.in_db=fields.get('id')=='db'
        for attr in ('href','src'):
            if attr in fields:
                self.links.append((tag,fields[attr]))

    def handle_endtag(self,tag):
        if tag=='script':
            self.in_db=False

    def handle_data(self,text):
        if self.in_db:
            self.data+=text


def check_pages(a,routes):
    handbooks=list((ROOT/'read').glob('*.html'))
    assert {p.stem for p in handbooks}=={'index','risks',*ids(a.topics)}
    docs={p:Document(p) for p in [ROOT/'index.html',ROOT/'downloads/atlas.html',*handbooks]}
    for path,doc in docs.items():
        if path in handbooks:
            assert not doc.has_js,path
        else:
            assert json.loads(doc.data)==a.db
        for tag,target in doc.links:
            url=urlsplit(target)
            if url.scheme:
                assert url.scheme in ('https','data') and not url.username,(path,target[:90])
                if url.scheme=='https' and path.name=='atlas.html':
                    assert tag in ('a','link'),(path,tag,target)
                continue
            assert not url.netloc and not url.path.startswith('/')
            dest=(path.parent/url.path).resolve() if url.path else path
            assert dest.is_relative_to(ROOT) and dest.is_file(),(path,target)
            if url.fragment:
                assert dest in docs and (url.fragment in docs[dest].anchors or
                    (dest not in handbooks and url.fragment in routes)),(path,target)
    for key,t in a.chapter.items():
        assert 'node-'+key in docs[ROOT/'read'/(t['id']+'.html')].anchors
    risk_doc=docs[ROOT/'read/risks.html']
    assert set(a.tracks)|{k.lower() for k in a.cves} <= risk_doc.anchors
    assert {a.manual(k) for k in a.records} <= {link for _,link in risk_doc.links}
    print('HTML OK ·',len(docs),'pages,',sum(len(d.links) for d in docs.values()),'links and resources')


def check_outline(a,name):
    root=ET.parse(ROOT/f'downloads/{name}.opml')
    links=root.findall('.//outline[@type="link"]')
    if name=='risks':
        groups=root.findall('./body/outline')
        assert [g.get('text') for g in groups]==[t['name'] for t in a.tracks.values()]
        for group,track in zip(groups,a.tracks):
            want=[SITE+'#node/'+k for k,r in a.records.items() if track in r['tracks']]
            assert [e.get('url') for e in group.findall('.//outline[@type="link"]')]==want,track
    else:
        order=a.by_id if name=='topics' else (e['id'] for e in a.events)
        assert [e.get('url') for e in links]==[SITE+'#node/'+k for k in order],name
    for link in links:
        key=link.get('url').split('#node/')[1]
        event=a.by_id[key]
        assert link.get('text')==event['date'].replace('-','.')+'　'+event['title'],(name,key)
        note=link.attrib['_note']
        assert all(event[f] in note for f in ('question','story','example','limit')),(name,key)
        assert all(a.refs[k]['url'] in note and f'[{a.refs[k]["no"]}]' in note for k in event['refs']),(name,key)
        if key in a.records:
            r=a.records[key]
            assert a.risk_label(r) in note and r['change'] in note,(name,key)


def check_files(a):
    for name,*_ in DOWNLOADS:
        assert (ROOT/name).stat().st_size>1000,name
    assert (ROOT/PDF).read_bytes().startswith(b'%PDF')
    assert struct.unpack('>II',(ROOT/'assets/cover.png').read_bytes()[16:24])==(1200,630)
    for name in ('topics','timeline','risks'):
        check_outline(a,name)
    md=read('downloads/atlas.md')
    anchors=re.findall(r'<a id="([a-z0-9-]+)">',md)
    declared=set(anchors)
    assert len(declared)==len(anchors)
    assert set(re.findall(r'\]\(#([a-z0-9-]+)\)',md))<=declared
    assert all('node-'+key in declared for key in a.by_id)
    assert all('risk-'+key in declared for key in a.tracks)
    assert all(r['change'] in md and a.risk_label(r) in md for r in a.records.values())
    assert all('ref-'+key in declared and ref['url'] in md for key,ref in a.refs.items())
    with ZipFile(ROOT/ARCHIVE) as z:
        assert z.testzip() is None
        names=z.namelist()
        assert all(n.startswith('supply-chain-atlas/') and '..' not in n and '/.' not in n for n in names)
        assert not any(n.endswith('.zip') for n in names)
        assert len(set(names))==len(names)
        assert 'supply-chain-atlas/index.html' in names
        assert 'supply-chain-atlas/read/risks.html' in names
        for path,*_ in DOWNLOADS[1:]:
            assert z.read('supply-chain-atlas/'+path)==(ROOT/path).read_bytes()
    print('Downloads OK · HTML, PDF, Markdown, OPML, JSON, ZIP')


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to enable assertions')
    a=Atlas(get_data())
    routes=check_data(a)
    subprocess.run([sys.executable,str(ROOT/'scripts/build.py'),'--check'],check=True)
    check_pages(a,routes)
    check_files(a)


if __name__=='__main__':
    main()
