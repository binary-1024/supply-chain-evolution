"""Produce the complete, internally linked print edition. See README for font sources."""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import re
import string

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as DrawFont
from reportlab.pdfgen.canvas import Canvas

from build import get_data, ROOT, write
from editions import Atlas, SCOPE, TITLE, PDF, span, date

WORK = ROOT/'.cache/print'
FONTS = Path(os.getenv('ATLAS_FONTS', ROOT/'.cache/fonts'))
W, H = A4
L = 44
R = W-L
CW = R-L
TOP = 67
END = H-65
INK, GREEN, LIGHT = '#173232', '#164f4e', '#f9f8f2'
MUTED, RULE, SOFT, ORANGE = '#425857', '#b8c9c2', '#eaf1eb', '#a44124'
COLORS = {'origins':'#1e664f', 'delivery':'#9e4629', 'models':'#365d86', 'agents':'#73527c'}
STATES = ['#1e664f', '#875409', ORANGE]
BODY, BOLD, HEAD = 'Body', 'Strong', 'Heading'
FONT_CHARS = {}


def register_fonts(db):
    text = json.dumps(db, ensure_ascii=False)+SCOPE+TITLE+Path(__file__).read_text('utf8')
    glyphs = set(text+string.printable+'–—↑↓→←·／“”（）《》　')-set('\n\t\r\v\f')
    for family, name, weight in [(BODY, 'NotoSansSC', 400), (BOLD, 'NotoSansSC', 600), (HEAD, 'NotoSerifSC', 640)]:
        file = FONTS/(name+'.ttf')
        signature = sha256(file.read_bytes()+''.join(sorted(glyphs)).encode()).hexdigest()[:16]
        path = WORK/f'{name}-{weight}-{signature}.ttf'
        if not path.exists():
            font = TTFont(file, recalcTimestamp=False)
            options = subset.Options()
            options.name_IDs += [0, 13, 14]
            options.layout_features = []
            options.hinting = False
            cut = subset.Subsetter(options)
            cut.populate(text=''.join(sorted(glyphs)))
            cut.subset(font)
            instantiateVariableFont(font, {'wght': weight}, inplace=True)
            # Give the static weights distinct internal names for ReportLab's font registry.
            for record in font['name'].names:
                if record.nameID in (1, 3, 4, 6):
                    record.string = f'Chain{family}{weight}'.encode(record.getEncoding())
            font.save(path)
        FONT_CHARS[family] = set(map(chr, TTFont(path).getBestCmap()))
        pdfmetrics.registerFont(DrawFont(family, str(path)))


@lru_cache(maxsize=30000)
def width(text, face, size):
    return pdfmetrics.stringWidth(text, face, size)


def lines(text, max_width, face, size):
    """Prefer breaks between CJK characters and between complete Latin words."""
    parts = re.findall(r"[a-zA-Z0-9][a-zA-Z0-9_./+#’'%-]*|.", text)
    row, result = '', []
    for unit in parts:
        if not row and unit.isspace():
            continue
        if width(row+unit, face, size) > max_width:
            carry = ''
            if row.endswith(('（', '《', '“', '「', '(', '[')) or unit in '，。！？、：；》）”」,.])':
                carry = row[-1:]
                row = row[:-1]
            if row.strip():
                result.append(row.rstrip())
            row = carry
        row = (row+unit).lstrip()
    if row:
        result.append(row.rstrip())
    return result


def chunks(seq, count):
    for start in range(0, len(seq), count):
        yield seq[start:start+count]


@dataclass
class Sheet:
    kind: str
    key: str
    args: tuple
    section: str
    tone: str


class Book(Atlas):
    def __init__(self, db):
        super().__init__(db)
        self.sheets, self.pages = [], {}
        self.targets = defaultdict(list)
        self.outlines = defaultdict(list)
        self.audit = defaultdict(list)
        self.topic_no = {t['id']: f'{i:02}' for i,t in enumerate(self.topics, 1)}
        self.plan()

    def add(self, kind, key, *args, section='', tone=GREEN):
        self.sheets.append(Sheet(kind, key, args, section, tone))
        self.anchor(key)

    def anchor(self, key, y=0, title='', level=0):
        page = len(self.sheets)
        if key in self.pages:
            assert self.pages[key] == page, key
        else:
            self.pages[key] = page
            self.targets[page].append((key, y))
        if title:
            self.outlines[page].append((key, title, level))

    def plan(self):
        self.add('cover','cover')
        self.anchor('cover',title=TITLE)
        self.add('guide','guide',section='研读图册')
        self.anchor('guide',title='阅读说明')
        self.add('contents','contents',section='研读图册')
        self.anchor('contents',title='目录')
        self.add('timeline','timeline',section='演进年表')
        self.anchor('timeline',title='演进年表')
        for part in chunks(self.db['periods'], 2):
            self.add('periods','era-'+part[0]['id'],part,section='年代导读')
            for i,p in enumerate(part):
                self.anchor('era-'+p['id'],i*360,span(p)+' · '+p['name'],1)
        for n,b in enumerate(self.books,1):
            for i,t in enumerate(b['topics']):
                no, tone = self.topic_no[t['id']], COLORS[b['id']]
                self.add('chapter','topic-'+t['id'],b,t,section=b['name'],tone=tone)
                if not i:
                    self.anchor('book-'+b['id'],title=f'{n:02}　{b["name"]}')
                self.anchor('topic-'+t['id'],0,no+'　'+t['title'],1)
                for part in chunks(t['events'],2):
                    self.add('entries','entry-'+part[0]['id'],t,part,
                             section=b['name']+'　/　'+no+'　'+t['title'],tone=tone)
                    for j,e in enumerate(part):
                        self.anchor('node-'+e['id'],j*360,date(e)+'　'+e['title'],2)
        self.add('risk_guide','risks',section='风险演进')
        self.anchor('risks',title='风险演进')
        for mode,label in [('eras','六段历史'),('signals','四组报告数据'),('cve','CVE 编号索引')]:
            self.add('risk_'+mode,'risk-'+mode,section='风险演进　/　'+label)
            self.anchor('risk-'+mode,title=label,level=1)
        for slug,t in self.tracks.items():
            self.add('risk_track','risk-'+slug,t,section='风险演进　/　'+t['name'],tone=COLORS[t['book']])
            self.anchor('risk-'+slug,title=t['name'],level=1)
        for slug,k in self.proofs.items():
            rows=[r for r in self.records.values() if r['evidence']==slug]
            pages=(len(rows)+9)//10
            for i,part in enumerate(chunks(rows,(len(rows)+pages-1)//pages)):
                self.add('evidence',f'proof-{slug}-{i}',k,part,i+1,pages,section='风险演进　/　'+k['name'])
                if not i:
                    self.anchor('proof-'+slug,title='按证据读　·　'+k['name'],level=1)
                for j,r in enumerate(part):
                    self.anchor('risk-row-'+r['node'],130+j*60)
        incidents=sorted(self.incidents.values(),key=lambda i:self.by_id[i['node']]['date'])
        for n,part in enumerate(chunks(incidents,2)):
            self.add('incidents',f'reports-{n}',part,section='事件档案',tone=ORANGE)
            if not n:
                self.anchor('incidents',title='事件档案')
            for j,item in enumerate(part):
                self.anchor('report-'+item['node'],j*360,self.by_id[item['node']]['title'],1)
        for i,t in enumerate(self.db['tours'],1):
            self.add('tour','tour-'+t['id'],i,t,section='阅读路线')
            if i==1:
                self.anchor('tours',title='阅读路线')
            self.anchor('tour-'+t['id'],0,t['title'],1)
        for i,pair in enumerate(chunks(self.db['comparisons'],2)):
            self.add('tables',f'tables-{i}',pair,section='概念对照')
            if not i:
                self.anchor('comparisons',title='概念对照')
            for j,t in enumerate(pair):
                self.anchor('compare-'+t['id'],j*360,t['title'],1)
        for i,c in enumerate(self.db['cases'],1):
            self.add('case','case-'+c['id'],i,c,section='教学案例',tone=COLORS[c['book']])
            if i==1:
                self.anchor('cases',title='教学案例')
            self.anchor('case-'+c['id'],0,c['title'],1)
        # Balance the final source folios instead of leaving a short last page.
        folios = (len(self.refs)+13)//14
        count, extra = divmod(len(self.refs), folios)
        entries = iter(self.refs.values())
        for i in range(folios):
            part = [next(entries) for _ in range(count+(i<extra))]
            self.add('sources',f'refs-{i}',part,section='资料索引')
            if not i:
                self.anchor('sources',title='资料索引')
            self.anchor(f'refs-{i}',0,part[0]['no']+' – '+part[-1]['no'],1)
            for j,ref in enumerate(part):
                self.anchor('ref-'+ref['id'],max(0,115+((658/len(part))*j)-42))

    def link(self,x,y,w,height,dest):
        box=(x,H-y-height,x+w,H-y)
        if dest.startswith('https://'):
            self.c.linkURL(dest,box,relative=0,thickness=0)
        else:
            assert dest in self.pages, dest
            self.c.linkRect('',dest,box,relative=0,thickness=0)
        self.audit[self.n].append(dest)

    def text(self,x,y,label,size=11,face=BODY,color=INK,align='left',limit=0,link=None):
        label=str(label)
        missing=set(label)-FONT_CHARS[face]
        assert not missing,(missing,self.n,label)
        w=width(label,face,size)
        if limit and w>limit:
            size*=limit/w
            assert size>=8,(size,self.n,label)
            w=limit
        x-=w*{'left':0,'center':.5,'right':1}[align]
        assert x>13 and x+w<W-13 and 10<=y<=H-14,(self.n,x,y,w,label)
        self.c.setFillColor(HexColor(color))
        self.c.setFont(face,size)
        self.c.drawString(x,H-y,label)
        if link:
            self.link(x-1,y-size-2,w+2,size*1.4+2,link)
        return w

    def para(self,x,y,text,max_width=CW,size=11,lead=18,face=BODY,color=INK):
        for line in lines(text,max_width,face,size):
            assert width(line,face,size)<=max_width+.5,(self.n,max_width,line)
            self.text(x,y,line,size,face,color)
            y+=lead
        return y

    def box(self,x,top,w,height,color=SOFT):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x,H-top-height,w,height,stroke=0,fill=1)

    def rule(self,y,x=L,right=R,color=RULE,thick=.48):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(thick)
        self.c.line(x,H-y,right,H-y)

    def jump(self,key,x,y,title=None,limit=CW,sz=11,face=BOLD,color=None):
        color=color or self.sheet.tone
        self.text(x,y,title or self.by_id[key[5:]]['title'],sz,face,color,limit=limit-40)
        self.text(x+limit,y,str(self.pages[key]),sz,BOLD,color,'right')
        # The densest chapter lists have a baseline spacing of about 17 points.
        self.link(x,y-sz-2,limit,sz+5,key)

    def frame(self):
        color=self.sheet.tone
        self.text(L,36,'Chain Atlas',13,HEAD,color,link='cover')
        self.text(L+91,36,TITLE,9.2,BODY,MUTED,link='contents')
        self.text(R,36,self.sheet.section,10,BOLD,color,'right')
        self.rule(46,color=color,thick=.9)
        self.rule(H-48)
        self.text(L,H-28,'回目录',9,BOLD,color,link='contents')
        self.text(L+55,H-28,'年表',9,BOLD,color,link='timeline')
        self.text(L+94,H-28,'资料索引',9,BOLD,color,link='sources')
        self.text(W/2,H-28,'人工智能书房　 /　 第四册',8.5,BODY,MUTED,'center',link='https://binary-1024.github.io/')
        self.text(R,H-28,f'{self.n:03}   /   {len(self.sheets)}',10,HEAD,color,'right')

    def render(self):
        output=BytesIO()
        self.c=Canvas(output,pagesize=A4,invariant=1,pageCompression=1,lang='zh-CN',initialFontName=BODY)
        self.c.setTitle(TITLE+' · Chain Atlas')
        self.c.setAuthor('binary-1024')
        self.c.setSubject(self.intro())
        self.c.setKeywords('Chain Atlas '+self.db['date']+' '+sha256(json.dumps(self.db,sort_keys=True).encode()).hexdigest())
        self.c.showOutline()
        for self.n,self.sheet in enumerate(self.sheets,1):
            for key,y in self.targets[self.n]:
                if y:
                    self.c.bookmarkPage(key,fit='FitH',top=H-y)
                else:
                    self.c.bookmarkPage(key)
            for key,label,level in self.outlines[self.n]:
                self.c.addOutlineEntry(label,key,level,closed=level>0)
            if self.n>1:
                self.frame()
            getattr(self,'draw_'+self.sheet.kind)(*self.sheet.args)
            self.c.showPage()
        self.c.save()
        print(len(self.sheets),'pages,',len(self.pages),'destinations,',sum(map(len,self.audit.values())),'links')
        write(PDF,output.getvalue())

    def draw_cover(self):
        self.box(0,0,W,H,LIGHT)
        self.rule(45,color=GREEN,thick=1.4)
        self.text(L,78,'Chain Atlas',22,HEAD,GREEN)
        self.text(R,77,'人工智能书房　 /　 第四册',12,HEAD,GREEN,'right')
        self.text(L,164,'1955   —   2026',15,BOLD,ORANGE)
        self.text(L,234,TITLE,43,HEAD,GREEN)
        self.text(L,277,'从一卷源码磁带，到会调用工具的 Agent',17,HEAD,MUTED)
        # Let ReportLab name the image by its pixels, independent of the checkout path.
        plate=ImageReader(BytesIO((WORK/'plate.png').read_bytes()))
        self.c.drawImage(plate,L-8,H-587,width=CW+16,height=(CW+16)*350/790,mask='auto')
        self.rule(638)
        for i,(value,label,key) in enumerate([(len(self.db['periods']),'个时期','timeline'),(len(self.topics),'条脉络','contents'),
                                               (len(self.events),'个节点','book-origins'),(len(self.refs),'份资料','sources')]):
            x=L+CW*i/4
            num_width=self.text(x,676,value,23,HEAD,GREEN)
            self.text(x+num_width+7,676,label,11,BODY,MUTED)
            self.link(x,654,108,29,key)
        self.rule(698)
        self.text(L,753,'binary-1024　 /　 研读图册',11,BOLD,GREEN,link=self.site)
        self.text(R,753,'选材截至　'+date(self.db),10,BODY,MUTED,'right')
        self.text(L,780,'点击打开目录　→',11,BOLD,ORANGE,link='contents')
        self.rule(797,color=GREEN,thick=1.4)

    def draw_guide(self):
        self.text(L,97,'一次交付，四个问题',28,HEAD,GREEN)
        self.para(L,136,'假设你要接手一个能查账的助手。它依赖第三方软件，装入了微调过的模型，还能联系财务系统。到底收到了什么，凭什么信任每一次交接？',size=12.5,lead=22)
        for j,(b,q,p) in enumerate(zip(self.books,[
            '谁有权把这一版交给我？','手上的程序从哪里来？','模型从谁那里学到了什么？','谁能让这个助手行动？'],[
            '把来源、许可、维护者和解析出的版本放在同一份记录里。再查上游停止维护后，谁接手修订。',
            '从下载件反查发布身份、构建材料和成分，再到运行环境核实真正载入的副本。',
            '底座、训练样本、适配器、加载代码可能由不同团队提供。沿每一条线追查修订与使用条件。',
            '工具的自述、实际权限、传出的字段和操作回执各有出处。沿一次请求检查每次委托。'])):
            y=207+80*j
            tone=COLORS[b['id']]
            self.text(L,y,f'{j+1:02}',20,HEAD,tone)
            self.jump('book-'+b['id'],L+46,y,b['name']+'　/　'+q,CW-46,14,HEAD,tone)
            self.para(L+46,y+23,p,CW-50,10.6,16,color=MUTED)
        self.rule(520)
        self.text(L,552,'怎样复核',17,HEAD,GREEN)
        self.para(L,578,SCOPE,size=10.8,lead=18)
        self.para(L,653,'点击目录、年表和章内篇名可以跳页。正文下方的三位编号进入资料索引。点资料名可打开原文，右侧的页码可返回引用处。案例按题设判定，链接到网站后可更换条件。',size=10.8,lead=18)
        self.box(L,716,CW,50)
        self.text(L+15,746,'第一次读，沿十二个转折走一遍',13,HEAD,GREEN,link='tour-first')
        self.text(R-16,746,'第 '+str(self.pages['tour-first'])+' 页　→',11,BOLD,GREEN,'right',link='tour-first')

    def draw_contents(self):
        self.text(L,96,'目录',27,HEAD,GREEN)
        self.text(R,94,'卷首　/　正文　/　附录',10,BODY,MUTED,'right')
        self.jump('timeline',L,131,'演进年表与年代导读',CW,13,HEAD)
        self.rule(146)
        for i,b in enumerate(self.books):
            tone=COLORS[b['id']]
            y=180+117*i
            self.text(L,y,f'{i+1:02}　{b["name"]}',16,HEAD,tone)
            self.text(R,y,b['title'],11,HEAD,MUTED,'right')
            for j,t in enumerate(b['topics']):
                x=L+(j%2)*(CW/2+10)
                self.jump('topic-'+t['id'],x,y+32+27*(j//2),self.topic_no[t['id']]+'　'+t['title'],CW/2-16,11,BODY,tone)
            self.rule(y+82)
        self.text(L,648,'附录',16,HEAD,GREEN)
        for j,(key,name,count) in enumerate([
            ('risks','风险演进',None),('incidents','事件档案','incidents'),('tours','阅读路线','tours'),('comparisons','概念对照','comparisons'),
            ('cases','教学案例','cases'),('sources','资料索引','sources')]):
            total=len(self.db[count]) if count else len(self.records)
            self.jump(key,L+(j%2)*(CW/2+10),681+30*(j//2),name+'　·　'+str(total),CW/2-16,11)

    def draw_timeline(self):
        self.text(L,93,'演进年表',26,HEAD,GREEN)
        self.para(L,126,'横向比较同一时期的四个领域，纵向回看同一领域。点击数字，跳到该组收录的第一篇。时期名称连接到年代导读。',size=11.3,lead=18)
        self.rule(170,color=GREEN)
        self.text(L,196,'时期　/　领域',10,BOLD,MUTED)
        for j,b in enumerate(self.books):
            self.text(L+220+81*j,196,b['name'],11,HEAD,COLORS[b['id']],'center',link='book-'+b['id'])
        for i,p in enumerate(self.db['periods']):
            y=228+42*i
            self.rule(y-20)
            self.text(L,y+4,span(p),11,HEAD,GREEN)
            self.text(L+86,y+4,p['name'],10.5,BOLD,GREEN)
            self.link(L,y-12,169,26,'era-'+p['id'])
            for j,b in enumerate(self.books):
                tone=COLORS[b['id']]
                x=L+220+j*81
                events=[e for e in self.in_period(p) if self.shelf[self.chapter[e['id']]['id']]==b]
                if not events:
                    self.text(x,y+4,'·',12,BOLD,MUTED,'center')
                    continue
                self.c.setFillColor(HexColor(tone if len(events)>=10 else LIGHT))
                self.c.setStrokeColor(HexColor(tone))
                self.c.setLineWidth(.7)
                self.c.circle(x,H-y,13 if len(events)>=10 else 10,fill=1)
                self.text(x,y+3.6,len(events),10,HEAD,'#ffffff' if len(events)>=10 else tone,'center')
                self.link(x-15,y-15,30,30,'node-'+events[0]['id'])
        self.rule(672,color=GREEN)
        self.para(L,703,'数字为本册收录篇数，实心圆表示至少十篇。各栏都包含技术前史。例如，2018–2019 年的语音技能研究讨论第三方服务的身份，当时的架构与后来大模型助手使用的技能包有别。',size=10.8,lead=18,color=MUTED)
        self.text(L,764,'在交互年表中按时期、领域和类型筛选　→',11,BOLD,ORANGE,link=self.site+'#time')

    def draw_periods(self,items):
        for j,p in enumerate(items):
            top=69+j*365
            self.text(L,top+13,span(p)+'　/　'+p['name'],17,HEAD,GREEN)
            self.text(R,top+11,f'{len(self.in_period(p))} 个节点　→',10,BOLD,ORANGE,'right',link=self.site+'#time/'+p['id'])
            self.text(L,top+47,p['question'],13.5,HEAD,INK)
            y=self.para(L,top+76,p['intro'],size=11.1,lead=18.5)
            y=self.para(L,y+7,p['read'],size=10.6,lead=17.5,color=MUTED)
            y=max(y+19,top+202)
            for i,key in enumerate(p['featured']):
                x=L+(i%2)*(CW/2+12)
                self.jump('node-'+key,x,y+26*(i//2),limit=CW/2-14,sz=10.3,face=BODY)
            assert y+26*((len(p['featured'])-1)//2) < top+325
            if not j:
                self.rule(401)
        if len(items)==1:
            self.summary(442,'进入四个领域',[(b['name'],b['title'],'book-'+b['id']) for b in self.books])

    def summary(self,y,title,items):
        self.text(L,y+18,title,18,HEAD,self.sheet.tone)
        y+=60
        for label,name,key in items:
            self.text(L,y,label,10,BOLD,MUTED,limit=97)
            self.jump(key,L+110,y,name,CW-110,12,HEAD)
            self.rule(y+16)
            y+=54
        assert y-36 < END,(self.n,y)

    def draw_chapter(self,b,t):
        color=self.sheet.tone
        es=t['events']
        self.text(L,84,'第 '+self.topic_no[t['id']]+' 章　 /　 '+str(len(es))+' 篇',11,BOLD,color)
        self.text(R,84,es[0]['date'][:4]+' — '+es[-1]['date'][:4],12,HEAD,color,'right')
        self.text(L,132,t['title'],27,HEAD,color)
        self.text(L,165,t['question'],14.2,HEAD,INK)
        y=self.para(L,194,t['intro'],size=11,lead=18)
        self.rule(y+3,color=color)
        spacing=min(33,(654-y)/len(es))
        for i,e in enumerate(es):
            row=y+spacing*(i+.85)
            self.text(L+1,row,date(e),10,HEAD,color)
            self.text(L+80,row,e['kind'],9,BODY,MUTED)
            self.jump('node-'+e['id'],L+125,row,e['title'],CW-128,10.6,BODY,color)
            self.rule(row+spacing*.34)
        self.box(L,676,CW,100)
        self.text(L+15,700,'读完这一章',12,HEAD,color)
        last=self.para(L+15,722,t['takeaway'],CW-30,10.1,16)
        assert last<=795,(t['id'],last)

    def draw_entries(self,t,items):
        tone=self.sheet.tone
        for j,e in enumerate(items):
            top=68+j*364
            r=self.records.get(e['id'])
            label=date(e)+('　'+r['dateLabel'] if r else '')+'　 /　 '+e['kind']
            if r:
                label+='　 /　 '+self.proofs[r['evidence']]['name']+('　'+r['cve'] if r.get('cve') else '')
            self.text(L,top+11,label,10.6,BOLD,tone,limit=CW-140)
            self.text(R,top+11,'第 '+self.topic_no[t['id']]+' 章　·　'+f'{t["events"].index(e)+1:02}　 /　 '+str(len(t['events'])),9,BODY,MUTED,'right',link='topic-'+t['id'])
            self.text(L,top+43,e['title'],18.5,HEAD,tone,limit=CW)
            self.text(L,top+70,e['question'],12.5,HEAD,INK,limit=CW)
            y=self.para(L,top+100,e['story'],size=12,lead=19.8)
            for sub,field in [('举例','example'),('边界','limit')]:
                y+=10
                self.text(L,y,sub,10.3,BOLD,tone)
                y=self.para(L+42,y,e[field],CW-42,11.2,18.8,color=INK if field=='example' else MUTED)
            y=max(y+8,top+278)
            assert y<top+319,(self.n,e['id'],y-top)
            self.text(L,y,'资料',9.6,BOLD,MUTED)
            x=L+42
            for key in e['refs']:
                ref=self.refs[key]
                self.text(x,y,'['+ref['no']+']',10,BOLD,tone,link='ref-'+key)
                x+=48
            if r:
                self.text(R-135,y,'风险演进',9.5,BOLD,GREEN,'right',link='risk-row-'+e['id'])
            if e['id'] in self.incidents:
                self.text(R-74,y,'事件档案',9.5,BOLD,ORANGE,'right',link='report-'+e['id'])
            self.text(R,y,'在线阅读 →',9.5,BOLD,tone,'right',link=self.site+'#node/'+e['id'])
            if not j:
                self.rule(405,color=tone,thick=.75)
        if len(items)==1:
            choices=[]
            for e in t['events']:
                for path,label,tag in self.adjacent(e['id']):
                    group,slug=path.split('/')
                    collection={'compare':'comparisons','tour':'tours','case':'cases'}[group]
                    title=next(v['title'] for v in self.db[collection] if v['id']==slug)
                    choice=(label+' · '+tag,title,group+'-'+slug)
                    if choice not in choices:
                        choices.append(choice)
            i=self.topics.index(t)
            nxt=self.topics[(i+1)%len(self.topics)]
            choices=choices[:4]+[('另一条线',nxt['title']+' · '+nxt['question'],'topic-'+nxt['id'])]
            self.summary(442,'延伸阅读',choices)

    def draw_risk_guide(self):
        self.text(L,92,'风险演进',26,HEAD,GREEN)
        self.text(R,90,str(len(self.records))+' 条记录　 /　 按问题或证据选读',11,BOLD,MUTED,'right')
        self.para(L,121,self.risk['intro'],size=11,lead=17)
        for j,(key,title) in enumerate([('eras','六段历史'),('signals','四组报告数据'),('cve','CVE 编号索引')]):
            self.jump('risk-'+key,L+j*175,172,title,154,11,HEAD,ORANGE)
        self.rule(188,color=GREEN)
        self.text(L,219,'按风险读',16,HEAD,GREEN)
        self.text(R,218,'点击篇名进入分期解读',9.5,BODY,MUTED,'right')
        for j,(key,t) in enumerate(self.tracks.items()):
            y=250+33*j
            color=COLORS[t['book']]
            self.text(L,y,t['name'],11.2,HEAD,color)
            self.jump('risk-'+key,L+124,y,t['question'],CW-124,10.3,BODY,color)
            self.rule(y+11)
        self.text(L,496,'按证据读',16,HEAD,GREEN)
        self.text(R,495,'记录按主要证据归类',9.5,BODY,MUTED,'right')
        for j,(key,k) in enumerate(self.proofs.items()):
            y=525+34*j
            count=sum(r['evidence']==key for r in self.records.values())
            self.text(L,y,k['name']+'　'+str(count),10.6,HEAD,GREEN)
            self.jump('proof-'+key,L+100,y,k['note'],CW-100,9.8,BODY,MUTED)
            self.rule(y+11)
        self.box(L,691,CW,79)
        self.para(L+13,715,self.risk['scope'],CW-26,10.2,16,color=MUTED)
        self.text(L+13,757,'在交互图中选择时期、风险与证据　→',10,BOLD,GREEN,link=self.site+'#risk')

    def draw_risk_eras(self):
        self.text(L,91,'风险沿什么路径传播？',23,HEAD,GREEN)
        self.text(R,89,'返回风险目录　→',10,BOLD,ORANGE,'right',link='risks')
        self.para(L,121,'分期按本册的代表材料组织。新的风险出现后，以往的风险仍然存在。数字链接到正文页。',size=10.5,color=MUTED)
        for j,era in enumerate(self.risk['eras']):
            y=164+j*102
            self.rule(y-19)
            self.text(L,y,span(era),12,HEAD,ORANGE)
            self.text(L+104,y,era['title'],13,HEAD,GREEN)
            end=self.para(L,y+23,era['text'],CW,10.4,16)
            assert end<=y+57
            for k,node_id in enumerate(era['nodes']):
                x=L+(CW+12)*k/3
                item=self.by_id[node_id]
                tag=item['title']
                self.text(x,y+66,tag,9.2,BODY,GREEN,limit=141)
                self.text(x+159,y+66,self.pages['node-'+node_id],9.5,BOLD,GREEN,'right')
                self.link(x,y+54,159,17,'node-'+node_id)
        self.rule(758,color=GREEN)

    def draw_risk_signals(self):
        self.text(L,93,'四组报告数据',25,HEAD,GREEN)
        self.text(R,91,'返回风险目录　→',10,BOLD,ORANGE,'right',link='risks')
        self.para(L,124,'攻击事件、关联包、恶意包与技能样本各有单位，无法拼成一条增长曲线。点篇名核对原报告。',size=10.6,color=MUTED)
        for j,s in enumerate(self.risk['signals']):
            y=175+146*j
            e=self.by_id[s['node']]
            self.rule(y-20)
            self.text(L,y,s['window'],10,BOLD,MUTED)
            self.text(L,y+34,s['figure'],17,HEAD,ORANGE,limit=128)
            self.text(L,y+56,s['unit'],11,BOLD,ORANGE)
            self.jump('node-'+s['node'],L+151,y,e['title'],CW-151,13,HEAD)
            end=self.para(L+151,y+26,s['text'],CW-151,11,17.5)
            end=self.para(L+151,end+6,e['limit'],CW-151,10.3,16,color=MUTED)
            assert end<y+131
        self.rule(729,color=GREEN)
        self.text(L,761,'继续对读　/　从一条漏洞公告到一次真实攻击　→',11,BOLD,GREEN,link='tour-breach')

    def draw_risk_cve(self):
        self.text(L,93,'CVE 编号索引',25,HEAD,GREEN)
        self.text(R,91,'返回风险目录　→',10,BOLD,ORANGE,'right',link='risks')
        self.para(L,126,'同一编号可以关联多份记录。公告会描述组件缺陷，也可能记录有意加入的恶意内容。日期下方标注时间依据，例如修复发布和下游确认。',size=11,lead=18,color=MUTED)
        self.box(L,176,CW,27)
        for x,title in [(6,'编号'),(116,'记录日期'),(196,'主要证据'),(268,'对应篇目')]:
            self.text(L+x,194,title,10,BOLD,GREEN)
        rows=[(cve,key) for cve,keys in self.cves.items() for key in keys]
        step=510/len(rows)
        assert step>26
        for j,(cve,key) in enumerate(rows):
            e=self.by_id[key]
            y=204+(j+.65)*step
            self.text(L+6,y,cve,10.2,BOLD,GREEN,link=self.site+'#risk/'+cve.lower())
            self.text(L+116,y-7,date(e),9.7,BODY,MUTED)
            self.text(L+116,y+5,self.records[key]['dateLabel'],8.8,BODY,MUTED)
            self.text(L+196,y,self.proofs[self.records[key]['evidence']]['name'],10,BODY,ORANGE)
            self.jump('node-'+key,L+268,y,e['title'],CW-275,10,BODY,GREEN)
            self.rule(y+step*.35)
        self.jump('compare-exposure',L,755,'对照　/　漏洞、攻击、投毒和故障怎样区分？',CW,11.5,HEAD)

    def node_pages(self,keys):
        # A page number is printed once. If both articles match, start at the
        # first one on that page so a jump never skips the earlier citation.
        pages={}
        for key in keys:
            anchor='node-'+key
            page=self.pages[anchor]
            pages.setdefault(page,[]).append(anchor)
        return {page:next(k for k,_ in self.targets[page] if k in matches)
                for page,matches in pages.items()}

    def draw_risk_track(self,t):
        color=self.sheet.tone
        self.text(L,90,t['name'],23,HEAD,color)
        self.text(R,88,'返回风险目录　→',10,BOLD,ORANGE,'right',link='risks')
        self.text(L,125,t['question'],13.2,HEAD,INK)
        y=self.para(L,153,t['intro'],size=10.8,lead=17.4,color=MUTED)
        assert y<212
        self.text(L,221,'按时期对读',10,BOLD,color)
        self.text(R,221,'右侧数字为相应记录的正文页',9.5,BODY,MUTED,'right')
        sections=list(self.risk_sections(t))
        step=min((647-239)/len(sections),110 if len(sections)<4 else 125)
        for i,(era,turn,rows) in enumerate(sections):
            y=236+i*step
            self.rule(y)
            self.text(L,y+17,span(era),10.2,BOLD,color)
            links=self.node_pages(r['node'] for r in rows)
            self.text(L+82,y+17,turn['title'],11.3,HEAD,color,limit=CW-82-30*len(links))
            for j,(page,target) in enumerate(reversed(links.items())):
                self.text(R-j*30,y+17,page,9.7,BOLD,color,'right',link=target)
            last=self.para(L,y+37,turn['text'],CW,10.5,15.8)
            assert last<=y+step+2,(t['id'],y,last,step)
        if len(sections)<4:
            self.rule(y+step)
            self.jump('compare-'+t['compare'],L,y+step+30,'进一步对照不同类型的证据',CW,11.5,HEAD)
            self.jump('case-'+t['practice'],L,y+step+57,'练习　/　更换一项证据，再判断能否交付',CW,11.5,HEAD)
        self.box(L,655,CW,72)
        self.text(L+13,676,'怎样核实',11.2,BOLD,color)
        last=self.para(L+13,697,t['verify'],CW-26,10.4,16)
        assert last<=731
        self.text(L,754,'延伸阅读',10,BOLD,MUTED)
        for i,key in enumerate(t['controls']):
            self.text(L+62+i*150,754,self.by_id[key]['title'],9.6,BOLD,color,limit=144,link='node-'+key)

    def draw_evidence(self,k,rows,part,count):
        self.text(L,92,k['name'],23,HEAD,GREEN)
        self.text(L+121,90,f'{part}　/　{count}',10,BODY,MUTED)
        self.text(R,90,'返回风险目录　→',10,BOLD,ORANGE,'right',link='risks')
        self.para(L,124,k['note'],size=10.7,color=MUTED)
        for j,r in enumerate(rows):
            e=self.by_id[r['node']]
            y=170+j*60
            color=COLORS[self.tracks[r['tracks'][0]]['book']]
            self.rule(y-18)
            self.text(L,y,date(e),10.2,BOLD,color)
            self.text(L+84,y,r['dateLabel'],9.5,BODY,MUTED)
            self.jump('node-'+r['node'],L+148,y,e['title'],CW-148,11.7,HEAD,color)
            self.text(L,y+22,self.tracks[r['tracks'][0]]['short'],9.5,BODY,color,limit=80,link='risk-'+r['tracks'][0])
            self.text(L+84,y+22,r['change'],10.2,BODY,INK,limit=CW-84)
        if len(rows)<=5:
            self.summary(170+len(rows)*60+12,'联系上下游',[
                ('攻击与披露','漏洞、攻击、投毒和故障怎样区分？','compare-exposure'),
                ('投毒层次','哪些变化会被误称为“大模型投毒”？','compare-poison'),
                ('核查现场','一次异常回答，能把新版模型交给用户吗？','case-poison')])
        self.rule(747,color=GREEN)
        self.text(L,771,'点击左侧风险类型回到分期解读，点击篇名查阅正文与来源。',9.6,BODY,MUTED)

    def draw_incidents(self,items):
        for i,inc in enumerate(items):
            e=self.by_id[inc['node']]
            top=65+365*i
            self.text(L,top+14,date(e)+'　'+self.records[e['id']]['dateLabel']+'　 /　 '+inc['group'],10.8,BOLD,ORANGE)
            self.text(R,top+14,inc['subject'],11,HEAD,MUTED,'right')
            self.jump('node-'+e['id'],L,top+49,e['title'],CW,17,HEAD)
            y=self.para(L,top+78,e['story'],size=11,lead=17.5)
            y+=11
            self.text(L,y,inc['question'],12.5,HEAD,GREEN,limit=CW)
            y=self.para(L,y+23,'核实材料　'+inc['evidence'],size=10.2,lead=16,color=MUTED)
            y=self.para(L,y+12,inc['relation'],size=10.8,lead=17)
            y+=16
            self.jump('node-'+inc['other'],L,y,'对读　'+self.by_id[inc['other']]['title'],CW-159,10.2,BOLD,GREEN)
            self.jump('case-'+inc['case'],R-130,y,'试做案例',130,10.2)
            assert y<top+319
            if not i:
                self.rule(401)
        if len(items)==1:
            self.summary(444,'复核事件时，分开这四个问题',[
                ('对象','是不是同一份文件或产品？','compare-naming'),
                ('来源','签署和构建记录分别支持什么判断？','compare-proof'),
                ('范围','产品状态如何与组件清单对应？','compare-response'),
                ('处置','这一次发布满足哪些验收条件？','case-release')])

    def draw_tour(self,i,t):
        self.text(L,78,f'路线 {i:02}　/　{t["tag"]}',10.8,BOLD,ORANGE)
        self.text(L,116,t['title'],21,HEAD,GREEN)
        y=self.para(L,146,t['intro'],size=10.8,lead=17,color=MUTED)
        steps=t['steps']
        spacing=(721-y)/len(steps)
        for j,step in enumerate(steps):
            e=self.by_id[step['node']]
            row=y+spacing*j+2
            tone=COLORS[self.shelf[self.chapter[e['id']]['id']]['id']]
            self.rule(row)
            self.text(L,row+spacing*.46,f'{j+1:02}',13,HEAD,tone)
            self.text(L+38,row+spacing*.46,step['title'],11.8,HEAD,tone)
            self.jump('node-'+e['id'],L+185,row+spacing*.46,date(e)+'　'+e['title'],CW-185,9.7,BODY,tone)
            self.text(L+38,row+spacing*.46+18,step['text'],10.3,BODY,INK,limit=CW-38)
        c=next(v for v in self.db['cases'] if v['id']==t['case'])
        self.rule(727,color=GREEN)
        self.jump('case-'+c['id'],L,757,'动手核验　/　'+c['title'],CW,11.4,HEAD)

    def draw_tables(self,items):
        for j,v in enumerate(items):
            top=67+j*365
            tone=COLORS[v['book']]
            self.text(L,top+14,v['title'],16.8,HEAD,tone)
            y=self.para(L,top+39,v['intro'],size=10,lead=15.5,color=MUTED)
            y=top+76
            cols=[92,135,139,CW-366]
            self.box(L,y-13,CW,22)
            for k,label in enumerate(v['cols']):
                self.text(L+5+sum(cols[:k]),y+1,label,9.6,BOLD,tone)
            y+=25
            for row in v['rows']:
                bottoms=[]
                for k,label in enumerate(row['cells']):
                    x=L+5+sum(cols[:k])
                    color=INK if k else tone
                    bottoms.append(self.para(x,y,label,cols[k]-12,9.6,14,BODY if k else BOLD,color))
                bottom=max(bottoms)
                self.link(L,y-11,cols[0],bottom-y+6,'node-'+row['node'])
                self.rule(bottom-4)
                y=bottom+11
            y=self.para(L,y+4,v['lesson'],size=10,lead=15.5,color=MUTED)
            assert y<top+350,(v['id'],y-top)
            if not j:
                self.rule(410,color=GREEN,thick=.8)

    def draw_case(self,i,c):
        tone=self.sheet.tone
        self.text(L,80,f'案例 {i:02}　/　{c["tag"]}　·　虚构情境',10.5,BOLD,tone)
        self.text(R,80,'在线更换条件　→',10.4,BOLD,ORANGE,'right',link=self.site+'#case/'+c['id'])
        self.text(L,121,c['title'],20,HEAD,tone,limit=CW)
        y=self.para(L,153,c['context'],size=11.1,lead=17.7)
        y=self.para(L,y+7,'本题约定　'+c['rule'],size=10.3,lead=16.5,color=MUTED)
        assert y<250
        for j,row in enumerate(c['checks']):
            y=253+j*112
            self.text(L,y,f'{j+1:02}　'+row['name']+'　/　'+c['flow'][j],12.4,HEAD,tone)
            self.rule(y+11)
            for index,opt in enumerate(row['options']):
                z=y+30+22*index
                if int(c['initial'][j])==index:
                    self.box(L,z-14,CW,20)
                self.text(L+5,z,['满足','待核','冲突'][index],9.4,BOLD,STATES[index])
                self.text(L+44,z,opt['label'],9.8,BOLD,INK,limit=160)
                self.text(L+216,z,opt['reason'],9.8,BODY,MUTED,limit=CW-220)
        self.rule(579,color=tone)
        level=int(max(c['initial']))
        self.text(L,608,'初始判断　/　'+c['labels'][level],14,HEAD,STATES[level])
        self.text(L,632,'浅色底纹标出初始条件。三项都满足才通过，任一项冲突即暂停采纳，其余情况保留待核。',10,BODY,MUTED,limit=CW)
        self.para(L,663,c['lesson'],size=11,lead=17)
        for j,key in enumerate(c['nodes']):
            self.jump('node-'+key,L+(j%2)*(CW/2+12),724+27*(j//2),limit=CW/2-14,sz=10.4,face=BODY)

    def draw_sources(self,items):
        self.text(L,81,'资料　'+items[0]['no']+' – '+items[-1]['no'],16,HEAD,GREEN)
        self.text(R,80,'点标题读原文　/　页码返回正文',9,BODY,MUTED,'right')
        for j,s in enumerate(items):
            y=115+(658/len(items))*j
            self.rule(y-17)
            self.text(L,y,'['+s['no']+']',9.5,BOLD,GREEN,link=self.site+'#sources/'+s['id'])
            self.text(L+42,y,s['org'],9,BOLD,MUTED,limit=270)
            cites=sorted(self.node_pages(e['id'] for e in self.cited[s['id']]).items())
            for slot,(p,key) in enumerate(reversed(cites)):
                self.text(R-slot*35,y,p,9,BOLD,GREEN,'right',link=key)
            bottom=self.para(L+42,y+14,s['title'],CW-43,9.4,12.3,HEAD,INK)
            assert bottom-y<40,(s['id'],bottom-y)
            # Keep the title link below the preceding row of return-page numbers.
            self.link(L+41,y+4.5,CW-41,bottom-y-7.5,s['url'])


def main():
    WORK.mkdir(parents=True,exist_ok=True)
    db=get_data()
    register_fonts(db)
    Book(db).render()


if __name__=='__main__':
    main()
