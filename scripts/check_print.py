"""Check every printed record, reference, annotation and bookmark against the source data."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import fitz
from book import Book, PDF, ROOT, get_data, date
from build import LIBRARY


def flatten(text):
    return re.sub(r'\s+','',text)


def main():
    db=get_data()
    b=Book(db)
    doc=fitz.open(ROOT/PDF)
    assert len(doc)==len(b.sheets)
    assert doc.metadata['keywords'].endswith(sha256(json.dumps(db,sort_keys=True).encode()).hexdigest())
    pdf_toc=doc.get_toc()
    plan=[[level+1,name,n] for n,entries in b.outlines.items() for _,name,level in entries]
    assert pdf_toc==plan,'PDF outlines differ from the contents'
    page_of={page.xref:page.number+1 for page in doc}
    chunks={}
    targets={}
    # Multiple nodes, records and references can share a page. Check the
    # vertical destination as well as the page and keep click areas disjoint.
    anchors={key:(n,round(y,1)) for n,items in b.targets.items() for key,y in items}
    destinations={}
    uris=Counter()
    for pg in doc:
        n=pg.number+1
        text=pg.get_text()
        chunks[n]=flatten(text)
        assert len(chunks[n])>90 and '�' not in text,(n,'invalid text')
        assert not re.search(r'[\x00-\x08]',text)
        # Inspect the actual destination page references, also for /FitH and /Fit.
        targets[n]=[]
        destinations[n]=set()
        boxes=[]
        for link in pg.get_links():
            box=link['from']
            assert not box.is_empty and pg.rect.contains(box),(n,link)
            for previous in boxes:
                assert (box & previous).is_empty,(n,'overlapping links',box,previous)
            boxes.append(box)
            if 'uri' in link:
                assert link['uri'].startswith('https://'),link
                uris[link['uri']]+=1
                targets[n].append(link['uri'])
            else:
                raw=doc.xref_object(link['xref'])
                dest=re.search(r'/Dest\s*\[\s*(\d+)\s+0\s+R\s+/Fit(?:H\s+([\d.]+))?\s*\]',raw)
                assert dest,(n,raw)
                page=page_of[int(dest[1])]
                offset=pg.rect.height-float(dest[2]) if dest[2] else 0
                assert any(abs(y-offset)<.01 for _,y in b.targets[page]),(n,page,offset)
                targets[n].append(page)
                destinations[n].add((page,round(offset,1)))
        if n>1:
            assert LIBRARY in targets[n],(n,'missing library link')
            assert b.pages['contents'] in targets[n]
            assert b.pages['timeline'] in targets[n]
        row_bounds=[]
        for block in pg.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
            for line in block.get('lines',[]):
                for item in line['spans']:
                    x0,y0,x1,y1=item['bbox']
                    assert min(x0,y0)>9 and max(x1-pg.rect.width,y1-pg.rect.height)<-9,(n,item)
                    assert 'Chain' in item['font'],(n,item)
                    for x,y,last_x,txt in row_bounds:
                        if abs(y-item['origin'][1])<3 and min(x1,last_x)>max(x0,x)+2:
                            raise ValueError(f'page {n} overlap: {txt} / {item["text"]}')
                    row_bounds.append((x0,item['origin'][1],x1,item['text']))
        # Force the PDF engine to decode and render each page, including font subsets.
        assert pg.get_pixmap(matrix=fitz.Matrix(.45,.45)).width>250
    def first_per_page(keys):
        expected={}
        for key in keys:
            page,offset=anchors['node-'+key]
            expected[page]=min(offset,expected.get(page,offset))
        return set(expected.items())

    for key,e in b.by_id.items():
        page=b.pages['node-'+key]
        for field in ('title','question','story','example','limit'):
            assert flatten(e[field]) in chunks[page],(key,field,page)
        assert b.site+'#node/'+key in targets[page],key
        assert anchors['node-'+key] in destinations[b.pages['topic-'+b.chapter[key]['id']]],key
        for ref in e['refs']:
            refpage=b.pages['ref-'+ref]
            assert anchors['ref-'+ref] in destinations[page],(key,ref)
            assert '['+b.refs[ref]['no']+']' in chunks[page]
    for key,s in b.refs.items():
        page=b.pages['ref-'+key]
        assert first_per_page(e['id'] for e in b.cited[key]) <= destinations[page],key
        assert flatten(s['title']) in chunks[page],(page,key,s['title'])
        assert s['url'] in targets[page] and uris[s['url']]==1,(s['url'],uris[s['url']])
    for c in db['cases']:
        page=b.pages['case-'+c['id']]
        for check in c['checks']:
            for opt in check['options']:
                assert flatten(opt['reason']) in chunks[page] and flatten(opt['label']) in chunks[page]
    for t in db['comparisons']:
        for row in t['rows']:
            assert all(flatten(v) in chunks[b.pages['compare-'+t['id']]] for v in row['cells'])
    for key,t in b.tracks.items():
        page=b.pages['risk-'+key]
        assert page in targets[b.pages['risks']] and b.pages['risks'] in targets[page]
        for field in ('name','question','intro','verify'):
            assert flatten(t[field]) in chunks[page],(key,field)
        for _,turn,rows in b.risk_sections(t):
            assert all(flatten(v) in chunks[page] for v in turn.values()),turn
            assert first_per_page(r['node'] for r in rows) <= destinations[page],key
        for target in t['controls']:
            assert anchors['node-'+target] in destinations[page]
        if len(t['turns'])<4:
            assert '再判断能否交付' in chunks[page]
    for key,r in b.records.items():
        page=b.pages['risk-row-'+key]
        body=b.pages['node-'+key]
        assert anchors['risk-row-'+key] in destinations[body] and anchors['node-'+key] in destinations[page],key
        assert r['dateLabel'] in chunks[body] and r['dateLabel'] in chunks[page],key
        assert flatten(r['change']) in chunks[page],key
        assert b.proofs[r['evidence']]['name'] in chunks[body],key
        if 'cve' in r:
            assert r['cve'] in chunks[body] and r['cve'] in chunks[b.pages['risk-cve']]
            assert anchors['node-'+key] in destinations[b.pages['risk-cve']],key
            assert r['dateLabel'] in chunks[b.pages['risk-cve']],key
    for s in b.risk['signals']:
        page=b.pages['risk-signals']
        assert all(flatten(s[k]) in chunks[page] for k in ('window','figure','unit','text')),s
        assert b.pages['node-'+s['node']] in targets[page]
    for key,inc in b.incidents.items():
        page=b.pages['report-'+key]
        assert anchors['node-'+key] in destinations[page]
        assert anchors['report-'+key] in destinations[b.pages['node-'+key]],key
        assert b.records[key]['dateLabel'] in chunks[page],key
        assert all(flatten(inc[k]) in chunks[page] for k in ('subject','question','evidence','relation')),key
    print(f'PDF OK · {len(doc)} pages, {len(plan)} bookmarks, {sum(map(len,targets.values()))} links')
    print(f'{len(b.events)} articles, {len(b.refs)} original sources, {len(db["cases"])} cases checked')


if __name__=='__main__':
    main()
