"""Check every printed record, reference, annotation and bookmark against the source data."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import fitz
from book import Book, PDF, ROOT, get_data, date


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
    uris=Counter()
    for pg in doc:
        n=pg.number+1
        text=pg.get_text()
        chunks[n]=flatten(text)
        assert len(chunks[n])>90 and '�' not in text,(n,'invalid text')
        assert not re.search(r'[\x00-\x08]',text)
        # Inspect the actual destination page references, also for /FitH and /Fit.
        targets[n]=[]
        for link in pg.get_links():
            assert pg.rect.contains(link['from']),(n,link)
            if 'uri' in link:
                assert link['uri'].startswith('https://'),link
                uris[link['uri']]+=1
                targets[n].append(link['uri'])
            else:
                raw=doc.xref_object(link['xref'])
                dest=re.search(r'/Dest\s*\[\s*(\d+)\s+0\s+R\s+/Fit',raw)
                assert dest,(n,raw)
                targets[n].append(page_of[int(dest[1])])
        if n>1:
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
    for key,e in b.by_id.items():
        page=b.pages['node-'+key]
        for field in ('title','question','story','example','limit'):
            assert flatten(e[field]) in chunks[page],(key,field,page)
        assert b.site+'#node/'+key in targets[page],key
        assert page in targets[b.pages['topic-'+b.chapter[key]['id']]],key
        for ref in e['refs']:
            refpage=b.pages['ref-'+ref]
            assert refpage in targets[page] and page in targets[refpage],(key,ref)
            assert '['+b.refs[ref]['no']+']' in chunks[page]
    for key,s in b.refs.items():
        page=b.pages['ref-'+key]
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
    print(f'PDF OK · {len(doc)} pages, {len(plan)} bookmarks, {sum(map(len,targets.values()))} links')
    print(f'{len(b.events)} articles, {len(b.refs)} original sources, {len(db["cases"])} cases checked')


if __name__=='__main__':
    main()
