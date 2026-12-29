"""Derive the static reader, text, mind maps and offline package from one edition."""
from collections import defaultdict
from hashlib import sha256
from html import escape as h
from io import BytesIO

import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

TITLE = '软件供应链安全演进史'
PDF = 'output/pdf/supply-chain-atlas.pdf'
ARCHIVE = 'downloads/supply-chain-atlas.zip'
SCOPE = ('年份取自所引版本、公告、披露或论文。日期按史料能支持的精度记录。同年排列不表示因果。'
         '1955 年的协作、早期数据仓库和访问控制原则属于技术前史。示例与教学情境由编者设计，'
         '平台披露按当时的调查范围转述。原始资料可能更新，请按所读版本核对。')


def span(p):
    return str(p['first']) if p['first'] == p['last'] else f"{p['first']}–{p['last']}"


def date(e):
    return e['date'].replace('-', '.')


class Atlas:
    def __init__(self, db):
        self.db = db
        self.site = db['url']
        self.books = db['books']
        self.topics = [t for b in self.books for t in b['topics']]
        self.shelf = {t['id']: b for b in self.books for t in b['topics']}
        self.chapter = {e['id']: t for t in self.topics for e in t['events']}
        self.by_id = {e['id']: e for t in self.topics for e in t['events']}
        self.events = sorted(self.by_id.values(), key=lambda e: e['date'])
        self.refs = {s['id']: {**s, 'no': f'{n:03}'} for n, s in enumerate(db['sources'], 1)}
        self.cited = defaultdict(list)
        for e in self.by_id.values():
            for key in e['refs']:
                self.cited[key].append(e)
        self.incidents = {i['node']: i for i in db['incidents']}

    def in_period(self, p):
        return [e for e in self.events if p['first'] <= int(e['date'][:4]) <= p['last']]

    def manual(self, key):
        return f"{self.chapter[key]['id']}.html#node-{key}"

    def intro(self):
        return (f"从 {self.db['periods'][0]['first']} 年到 {self.db['periods'][-1]['last']} 年，"
                f"沿 {len(self.topics)} 条脉络读 {len(self.events)} 个历史节点。"
                f"从源码磁带、软件包和构建记录，一路读到模型权重、工具权限与操作回执。")

    def adjacent(self, key):
        items = []
        for group, path, label in [('tours', 'tour', '路线'), ('comparisons', 'compare', '对照'), ('cases', 'case', '案例')]:
            for item in self.db[group]:
                ids = item.get('nodes', [x['node'] for x in item.get('rows', item.get('steps', []))])
                if key in ids:
                    items.append((path+'/'+item['id'], label, item['tag']))
        return items

    def contents(self):
        yield '<header class="reading-title"><div class="crumb">Chain Atlas　 /　 研读手册</div>'
        yield f'<h1>{TITLE}</h1><p>{self.intro()}</p>'
        yield '<a class="begin" href="share.html">从第一章读起　→</a></header>'
        for i, b in enumerate(self.books, 1):
            yield f'<section class="shelf" data-book="{b["id"]}"><div>'
            yield f'<span>{i:02}　/　{b["name"]}</span><h2>{b["title"]}</h2><p>{b["lead"]}</p></div><ol>'
            for t in b['topics']:
                n = self.topics.index(t)+1
                yield (f'<li><a href="{t["id"]}.html"><i>{n:02}</i><div><h3>{t["title"]}</h3>'
                       f'<p>{t["question"]}</p></div><span>{len(t["events"])} 篇　→</span></a></li>')
            yield '</ol></section>'
        yield '<section class="reading-note"><h2>读这本手册</h2>'
        yield f'<p>{SCOPE}</p>'
        yield ('<p>各章都可在关闭脚本时阅读和打印。每一节给出史实、例子、证据边界与原文链接。'
               '资料编号与图谱、图册相同。使用离线资料包时，先解压再打开手册。访问原站需要联网。</p></section>')

    def article(self, t):
        n = self.topics.index(t)
        b = self.shelf[t['id']]
        yield f'<div class="reading" data-book="{b["id"]}">'
        yield '<aside aria-label="章内索引"><a href="index.html">←　手册目录</a>'
        yield f'<h2>{n+1:02}　{t["title"]}</h2><ol>'
        for e in t['events']:
            yield f'<li><a href="#node-{e["id"]}"><time>{e["date"][:4]}</time>{h(e["title"])}</a></li>'
        yield '</ol></aside><article>'
        yield f'<header class="reading-title"><div class="crumb">研读手册　 /　 {b["name"]}　 /　 第 {n+1:02} 章</div>'
        yield f'<h1>{h(t["title"])}</h1><p>{h(t["question"])}</p></header>'
        yield f'<p>{h(t["intro"])}</p>'
        yield f'<details class="in-page"><summary>本章目录 · {len(t["events"])} 篇</summary><ol>'
        for e in t['events']:
            yield f'<li><a href="#node-{e["id"]}"><time>{date(e)}</time>{h(e["title"])}</a></li>'
        yield '</ol></details>'
        for e in t['events']:
            key = e['id']
            yield f'<section class="passage" id="node-{key}" tabindex="-1">'
            yield (f'<div class="passage-top"><time datetime="{e["date"]}">{date(e)}</time>{e["kind"]}'
                   f'<a href="#node-{key}" aria-label="定位到{h(e["title"])}">本节链接</a></div>')
            yield f'<h2>{h(e["title"])}</h2><p class="asking">{h(e["question"])}</p><p>{h(e["story"])}</p>'
            yield f'<h3>举个例子</h3><p>{h(e["example"])}</p>'
            yield f'<div class="note-box"><b>证据边界</b><p>{h(e["limit"])}</p></div>'
            inc = self.incidents.get(key)
            if inc:
                other = inc['other']
                yield (f'<div class="paired"><b>事件对读</b><p>{h(inc["relation"])}</p>'
                       f'<a class="arrow-link" href="{self.manual(other)}">{h(self.by_id[other]["title"])}　→</a></div>')
            yield '<h3 class="refs-title">公开资料</h3><ol class="passage-refs">'
            for ref in e['refs']:
                s = self.refs[ref]
                yield (f'<li><span>[{s["no"]}]</span><a href="{h(s["url"])}" target="_blank" rel="noopener noreferrer">'
                       f'{h(s["org"])} · {h(s["title"])} ↗</a></li>')
            yield '</ol><div class="row-links">'
            yield f'<a href="../index.html#node/{key}">在图谱中打开 ↗</a>'
            for path, label, tag in self.adjacent(key):
                yield f'<a href="../index.html#{path}">{label} · {tag} ↗</a>'
            yield '<a href="#top">章首 ↑</a></div>'
            for companion in self.db['companions']:
                for item in companion['links']:
                    if key == item['node']:
                        yield (f'<div class="row-links"><a href="{companion["url"]}#node/{item["target"]}">'
                               f'{h(companion["title"])} · {h(item["name"])} ↗</a></div>')
            yield '</section>'
        yield f'<section class="afterword"><h2>读完这一章</h2><p>{h(t["takeaway"])}</p></section>'
        yield '<nav class="next-page" aria-label="换章">'
        if n:
            prev = self.topics[n-1]
            yield f'<a class="arrow-link" href="{prev["id"]}.html">←　{prev["title"]}</a>'
        else:
            yield '<a class="arrow-link" href="index.html">←　手册目录</a>'
        if n+1 < len(self.topics):
            after = self.topics[n+1]
            yield f'<a class="arrow-link" href="{after["id"]}.html">{after["title"]}　→</a>'
        else:
            yield '<a class="arrow-link" href="index.html">手册目录　→</a>'
        yield '</nav></article></div>'

    def markdown(self):
        def entry(key):
            return f'[{self.by_id[key]["title"]}](#node-{key})'

        yield f'# {TITLE}'
        yield f'[交互图谱]({self.site})　·　[研读手册]({self.site}read/)　·　选材截至 {self.db["date"]}'
        yield self.intro()
        yield SCOPE
        yield '## 目录'
        for b in self.books:
            links = '　·　'.join(f'[{t["title"]}](#topic-{t["id"]})' for t in b['topics'])
            yield f'**{b["name"]}**　{links}'
        yield '[年代导读](#periods)　·　[事件档案](#incidents)　·　[阅读路线](#tours)　·　[概念对照](#compare)　·　[教学案例](#cases)　·　[资料索引](#sources)'
        yield '<a id="periods"></a>\n## 年代导读'
        for p in self.db['periods']:
            yield f'### {span(p)}　{p["name"]}'
            yield f'**{p["question"]}**'
            yield p['intro']
            yield p['read']
            yield '　·　'.join(entry(k) for k in p['featured'])
        for i, b in enumerate(self.books, 1):
            yield f'## {i:02}　{b["name"]} · {b["title"]}'
            yield b['lead']
            for t in b['topics']:
                yield f'<a id="topic-{t["id"]}"></a>\n### {self.topics.index(t)+1:02}　{t["title"]}'
                yield f'**{t["question"]}**'
                yield t['intro']
                for e in t['events']:
                    key = e['id']
                    yield f'<a id="node-{key}"></a>\n#### {date(e)}　{e["title"]}'
                    yield f'**{e["question"]}**'
                    yield e['story']
                    yield f'**举个例子**　{e["example"]}'
                    yield f'**证据边界**　{e["limit"]}'
                    refs = '　·　'.join(f'[{self.refs[k]["no"]} {self.refs[k]["org"]}](#ref-{k})' for k in e['refs'])
                    yield f'[{e["kind"]}原页]({self.site}#node/{key})　·　{refs}'
                yield f'**读完这一章**　{t["takeaway"]}'
        yield '<a id="incidents"></a>\n## 事件档案'
        for inc in self.incidents.values():
            yield f'### {entry(inc["node"])} · {inc["subject"]}'
            yield inc['question']
            yield f'**核实材料**　{inc["evidence"]}'
            yield f'**与{entry(inc["other"])}对读**　{inc["relation"]}'
        yield '<a id="tours"></a>\n## 阅读路线'
        for tour in self.db['tours']:
            yield f'### [{tour["title"]}]({self.site}#tour/{tour["id"]})'
            yield tour['intro']
            yield '\n'.join(f'{i}. **{s["title"]}**　{s["text"]} 见{entry(s["node"])}。' for i, s in enumerate(tour['steps'], 1))
        yield '<a id="compare"></a>\n## 概念对照'
        for table in self.db['comparisons']:
            yield f'### {table["title"]}'
            yield table['intro']
            rows = [table['cols'], ['---']*len(table['cols'])]
            rows.extend([[f'[{r["cells"][0]}](#node-{r["node"]})', *r['cells'][1:]] for r in table['rows']])
            yield '\n'.join('| '+' | '.join(row)+' |' for row in rows)
            yield table['lesson']
        yield '<a id="cases"></a>\n## 教学案例'
        yield '以下均为虚构情境。三项都满足才通过。任一项冲突即暂停采纳，其余情况保留待核。'
        for c in self.db['cases']:
            yield f'### [{c["title"]}]({self.site}#case/{c["id"]})'
            yield c['context']
            yield f'**约定**　{c["rule"]}'
            for i, check in enumerate(c['checks']):
                yield f'#### {i+1}　{check["name"]} · {c["flow"][i]}'
                yield '\n'.join(f'- **{mark}**　{opt["label"]}。{opt["reason"]}' for mark, opt in zip(['满足', '待核', '冲突'], check['options']))
            initial = '、'.join(row['options'][int(j)]['label'] for row, j in zip(c['checks'], c['initial']))
            yield f'**初始条件**　{initial}。结论为“{c["labels"][int(max(c["initial"]))]}”。'
            yield c['lesson']
            yield '　·　'.join(entry(k) for k in c['nodes'])
        yield '## 跨册对读'
        for book in self.db['companions']:
            yield f'### {book["title"]}'
            yield '\n'.join(f'- {entry(it["node"])} → [{it["name"]}]({book["url"]}#node/{it["target"]})'
                            for it in book['links'])
        yield '<a id="sources"></a>\n## 资料索引'
        for s in self.refs.values():
            related = '、'.join(entry(e['id']) for e in self.cited[s['id']])
            title = re.sub(r'([\[\]])', r'\\\1', s['title'])
            yield (f'<a id="ref-{s["id"]}"></a>\n**{s["no"]}　{s["org"]}**　'
                   f'[{title}](<{s["url"]}>)　·　{related}')

    def opml(self, chronological):
        root = ET.Element('opml', version='2.0')
        head = ET.SubElement(root, 'head')
        ET.SubElement(head, 'title').text = TITLE+' · '+('年代' if chronological else '专题')
        body = ET.SubElement(root, 'body')

        def event(parent, e):
            refs = [self.refs[k] for k in e['refs']]
            lines = [e['question'], e['story'], '举例　'+e['example'], '证据边界　'+e['limit']]
            lines.extend(f'[{s["no"]}] {s["org"]} · {s["title"]}　{s["url"]}' for s in refs)
            ET.SubElement(parent, 'outline', text=date(e)+'　'+e['title'], type='link',
                          url=self.site+'#node/'+e['id'], _note='\n\n'.join(lines))

        if chronological:
            for p in self.db['periods']:
                period = ET.SubElement(body, 'outline', text=span(p)+'　'+p['name'],
                                       _note='\n'.join((p['question'], p['intro'], p['read'])))
                for e in self.in_period(p):
                    event(period, e)
        else:
            for b in self.books:
                domain = ET.SubElement(body, 'outline', text=b['name'], _note=b['lead'])
                for t in b['topics']:
                    topic = ET.SubElement(domain, 'outline', text=t['title'],
                                          _note='\n'.join((t['question'], t['intro'], t['takeaway'])))
                    for e in t['events']:
                        event(topic, e)
        ET.indent(root, space='  ')
        return ET.tostring(root, encoding='utf-8', xml_declaration=True)+b'\n'


def editions(db, read, render, write, repo):
    atlas = Atlas(db)
    template = read('scripts/templates/read.html')
    rev = sha256(read('assets/site.css').encode()).hexdigest()[:10]
    for t in [None, *atlas.topics]:
        path = 'read/'+(t['id'] if t else 'index')+'.html'
        body = atlas.article(t) if t else atlas.contents()
        html = render(template, title=h(t['title'] if t else '研读手册'),
                      description=h(t['question']+' '+t['intro'] if t else atlas.intro()),
                      rev=rev, url=db['url']+path, site=db['url'], repo=repo, date=date(db),
                      back='#topic/'+t['id'] if t else '', content='\n'.join(body))
        write(path, html)
    write('downloads/atlas.md', '\n\n'.join(atlas.markdown())+'\n')
    write('downloads/topics.opml', atlas.opml(False))
    write('downloads/timeline.opml', atlas.opml(True))


def archive(db, root, write, embed_fonts):
    # Whitelist the public files. Avoid local projects, research caches and nested archives.
    files = ['index.html', 'data/atlas.json', PDF, 'downloads/atlas.html', 'downloads/atlas.md',
             'downloads/timeline.opml', 'downloads/topics.opml', 'read/index.html']
    files += ['read/'+t['id']+'.html' for t in Atlas(db).topics]
    files += ['assets/'+name for name in ('site.css', 'app.js', 'plate.svg', 'mark.svg', 'cover.png')]
    files += [str(p.relative_to(root)) for p in (root/'assets/fonts').glob('*') if p.suffix == '.txt']
    output = BytesIO()
    intro = (f'{TITLE}　·　{date(db)}\n\n解压整个目录后，双击 index.html。\n'
             '图谱、搜索、案例、研读手册与 PDF 都可离线使用。原始文献和跨册链接需要联网。\n'
             'downloads/atlas.html 可单独携带，其中的手册和下载入口指向在线版本。\n'
             '字体许可见 assets/fonts 内的 OFL 文件。\n\n在线版　'+db['url']+'\n')
    with ZipFile(output, 'w') as z:
        def add(path, content):
            info = ZipInfo('supply-chain-atlas/'+path, (*map(int, db['date'].split('-')), 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
        add('README.txt', intro)
        for name in sorted(files):
            raw = (root/name).read_bytes()
            # Local fonts loaded via file:// can fail the browser's CORS checks.
            if name == 'assets/site.css':
                raw = embed_fonts(raw.decode('utf8')).encode('utf8')
            elif name == 'index.html' or name.startswith('read/'):
                raw = re.sub(rb'<link rel="preload"[^>]+as="font"[^>]*>', b'', raw)
            if name == 'index.html':
                raw = raw.replace(f'href="{ARCHIVE}"'.encode(), f'href="{db["url"]}{ARCHIVE}"'.encode())
            add(name, raw)
    write(ARCHIVE, output.getvalue())
