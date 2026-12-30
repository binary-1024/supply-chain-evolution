"""Browser regression tests for the served site, its Pages URL and both offline editions."""
from argparse import ArgumentParser
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile
import re

from playwright.sync_api import sync_playwright, expect
from build import ROOT, DOWNLOADS, get_data
from editions import Atlas, ARCHIVE
from engines import launch


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


@contextmanager
def local():
    handler = partial(QuietServer,directory=str(ROOT))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/'
        finally:
            server.shutdown()
            thread.join()


def exercise(browser,home,deep=False):
    offline=home.startswith('file:')
    single=home.endswith('atlas.html')
    ctx=browser.new_context(viewport={'width':1440,'height':920},reduced_motion='reduce')
    if offline:
        # Simulated WebKit offline mode blocks even file:// navigations.
        # Fail every HTTP(S) request and assert that none were made.
        ctx.route(re.compile(r'^https?://'),lambda route:route.abort())
        if browser.browser_type.name != 'webkit':
            ctx.set_offline(True)
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.on('requestfailed',lambda req:errors.append([req.url[:100], req.failure]))
    page.on('response',lambda res:errors.append([res.url[:100],res.status]) if res.status>=400 else None)
    page.set_default_timeout(5200)
    db=Atlas(get_data())
    q=page.locator

    def go(route):
        page.evaluate('path=>{location.hash=path}',route)
        if route.startswith('node/') and route[5:] in db.by_id:
            expect(q('#reader')).to_be_visible()
        else:
            expect(q('#view')).to_have_attribute('data-route',route)

    def check_layout():
        trouble=page.evaluate('''() => {
          const errors=[];
          if(document.documentElement.scrollWidth>innerWidth+1)errors.push("page width");
          const header=document.querySelector('#reader[open] .dialog-top') || document.querySelector('.mast');
          const home=header.querySelector('a.library-home');
          const box=home?.getBoundingClientRect();
          if(!home || home.getAttribute('href')!=='https://binary-1024.github.io/library/' ||
             home.innerText.trim()!=='返回书房' || home.target || box.width<60 ||
             box.height<32 || box.left<0 || box.right>innerWidth+1 || box.top<0 || box.bottom>innerHeight)
            errors.push("library home");
          const panel=document.querySelector('dialog[open]') || document;
          for(const el of panel.querySelectorAll("h1,h2,h3,.tabs a,.entry time,.matrix-date time,.stats,.side-body a,.topic-link,.verdict,.dialog-top,#paper,.note-box,.passage-refs li,.download-list,.source,.parallel-row,.collection>a,.node-links a,.checklist legend,.contrast td,.risk-cell,.risk-axis,.risk-types a,.risk-doors a,.risk-meta,.risk-item,.risk-period,.signals article,.risk-index li")) {
            if(!el.classList.contains("sr-only") && el.clientWidth && el.scrollWidth>el.clientWidth+2)
              errors.push([el.tagName,el.className,el.textContent.slice(0,22),el.clientWidth,el.scrollWidth]);
          }
          for(const label of panel.querySelectorAll(".entry .date-note")){
            const date=label.getBoundingClientRect();
            const heading=label.closest(".entry").querySelector("h2,h3").getBoundingClientRect();
            if(date.right>heading.left && date.left<heading.right && date.bottom>heading.top && date.top<heading.bottom)
              errors.push(["date overlaps heading",label.closest(".entry").hash]);
          }
          return errors;
        }''')
        assert not trouble,(page.url,page.viewport_size,trouble[:3])

    response=page.goto(home,wait_until='load',timeout=60000)
    assert offline or response.ok,response.status
    page.evaluate('document.fonts.ready')
    expect(q('.matrix-book')).to_have_count(4)
    expect(q('.matrix-date')).to_have_count(len(db.db['periods']))
    assert sum(map(int,q('.dot').all_text_contents()))==len(db.events)
    assert page.evaluate('[...document.images].every(i=>i.complete&&i.naturalWidth)')
    for w in [320,360,374,375,390,414,520,521,640,660,740,760,761,810,940,960,961,1024,1091,1100,1180,1241,1280,1440,1920]:
        page.set_viewport_size({'width':w,'height':900})
        check_layout()
    page.set_viewport_size({'width':1360,'height':860})
    for b in db.books:
        station=q('.plate [href="#book/'+b['id']+'"]')
        # WebKit's automation protocol may omit the offset of the SVG text box.
        # Use rendered coordinates and a real pointer click for both hit targets.
        label=station.locator('text').evaluate('el=>el.getBoundingClientRect().toJSON()')
        page.mouse.click(label['x']+label['width']/2,label['y']+label['height']/2)
        expect(q('.article-head h1')).to_have_text(b['title'])
        q('.brand').click()
        area=station.evaluate('el=>el.getBoundingClientRect().toJSON()')
        page.mouse.click(area['x']+area['width']/2,area['y']+area['height']/2)
        expect(q('.article-head h1')).to_have_text(b['title'])
        expect(q('.topic-row a')).to_have_count(4)
        q('.brand').click()
    q('.hero-links [href="#tour/first"]').click()
    expect(q('.stops li')).to_have_count(12)
    selected=q('.stops a[href="#node/solarwinds"]')
    selected.scroll_into_view_if_needed()
    sy=page.evaluate('scrollY')
    selected.click()
    expect(q('#node-title')).to_contain_text('SolarWinds')
    page.keyboard.press('ArrowRight')
    expect(q('#node-title')).to_contain_text('BLOOM')
    page.keyboard.press('ArrowLeft')
    expect(q('#node-title')).to_contain_text('SolarWinds')
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    assert abs(page.evaluate('scrollY')-sy)<6,(sy,page.evaluate('scrollY'))
    q('.brand').click()
    q('.matrix a[href="#time/boundaries/origins"]').click()
    assert q('.timeline .entry').count()>1
    q('#kind').select_option(label='事件')
    expect(q('.timeline .entry')).to_have_count(1)
    expect(q('.side-body [aria-current] em')).to_have_text('1')
    q('.entry').first.click()
    expect(q('#node-title')).to_contain_text('XZ Utils')
    expect(q('.position')).to_have_text('1 / 1')
    expect(q('#reader [data-turn]:disabled')).to_have_count(2)
    page.keyboard.press('ArrowRight')
    expect(q('#node-title')).to_contain_text('XZ Utils')
    q('#paper .source-no').first.click()
    expect(q('.source-url')).to_be_visible()
    page.go_back()
    expect(q('#node-title')).to_contain_text('XZ Utils')
    q('#reader [data-action="close"]').click()
    expect(q('#reader')).to_be_hidden()
    expect(q('#view')).to_have_attribute('data-route','time/boundaries/origins/event')
    q('#kind').select_option(label='论文')
    expect(q('#kind')).to_be_focused()
    expect(q('.notice')).to_be_visible()
    expect(q('.side-body [aria-current] em')).to_have_text('0')
    q('.result-label a').click()
    expect(q('.timeline a[href="#node/xz"]')).to_have_count(1)
    q('#tabs [href="#parallel"]').click()
    q('#line-0').select_option('resolve')
    expect(q('#line-0')).to_be_focused()
    q('#line-1').select_option('agents')
    expect(q('#line-1')).to_be_focused()
    q('.parallel-choice .square').click()
    expect(q('#line-0')).to_have_value('agents')
    expect(q('#line-1')).to_have_value('resolve')
    assert q('.parallel-events a').count()==sum(len(t['events']) for t in db.topics if t['id'] in ('resolve','agents'))
    q('.brand').click()
    q('.risk-doors [href="#risk/oss"]').click()
    expect(q('#risk-track')).to_have_value('oss')
    q('#risk-era').select_option('powers')
    q('.risk-types [href="#risk/oss/attack/powers"]').click()
    expect(q('#view')).to_have_attribute('data-route','risk/oss/attack/powers')
    expect(q('.risk-period h2')).to_have_text(db.tracks['oss']['turns']['powers']['title'])
    q('.risk-item[data-node="nx"] h3 a').click()
    expect(q('#paper .proof')).to_have_text('攻击事件')
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    expect(q('#risk-era')).to_have_value('powers')
    expect(q('.risk-types [aria-current]')).to_contain_text('攻击事件')
    q('#tabs [href="#risk"]').click()
    expect(q('.risk-item')).to_have_count(len(db.records))
    q('.risk-cell[href="#risk/model/all/inputs"]').click()
    expect(q('.risk-item .proof')).to_have_text([db.proofs['study']['name']]*q('.risk-item').count())
    q('#risk-era').select_option('')
    q('.risk-types [href="#risk/model/attack"]').click()
    expect(q('.risk-item')).to_have_count(0)
    expect(q('.notice')).to_contain_text('未收录')
    q('.notice a').click()
    expect(q('.risk-item[data-node="instruction-poison"]')).to_have_count(1)
    q('.risk-bar a[href="#risk/cve"]').click()
    expect(q('.code-list a')).to_have_count(len(db.cves))
    q('.code-list a[href="#risk/cve-2017-5638"]').click()
    expect(q('.risk-item .proof')).to_have_text(['漏洞公告','攻击事件'])
    expect(q('.risk-limit')).to_have_text([db.by_id[key]['limit'] for key in ('struts-fix','equifax')])
    q('.risk-item h2 a').first.click()
    page.keyboard.press('ArrowRight')
    expect(q('#node-title')).to_have_text(db.by_id['equifax']['title'])
    q('#paper .risk-meta .cve').click()
    expect(q('.risk-item')).to_have_count(2)
    q('.risk-bar a[href="#signals"]').click()
    expect(q('.signals article')).to_have_count(len(db.risk['signals']))
    page.keyboard.press('/')
    q('#query').fill('大模型投毒')
    expect(q('#matches a').first).to_have_attribute('href','#risk/model')
    q('#query').fill('event-stream')
    expect(q('#matches a').first).to_have_attribute('href','#node/event-stream')
    q('#query').fill('...')
    expect(q('#matches a')).to_have_count(0)
    q('#query').fill('cve-2017-5638')
    expect(q('#matches a').first).to_have_attribute('href','#risk/cve-2017-5638')
    page.keyboard.press('ArrowDown')
    expect(q('#selection-status')).to_contain_text('CVE-2017-5638')
    page.keyboard.press('Escape')
    expect(q('#search')).to_be_hidden()
    page.keyboard.press('/')
    q('#query').fill('CVE-2025-32434')
    q('#matches [href="#node/torch-load"]').click()
    expect(q('#paper .proof')).to_have_text('漏洞公告')
    q('#paper a[href="#risk/artifact"]').click()
    expect(q('#risk-track')).to_have_value('artifact')
    go('case/readonly')
    expect(q('.verdict')).to_have_attribute('data-result','2')
    q('[data-action="pass-case"]').click()
    expect(q('.verdict')).to_have_attribute('data-result','0')
    assert page.url.endswith('#case/readonly/000')
    q('[name=step-0][value="1"]').check()
    expect(q('.verdict')).to_have_attribute('data-result','1')
    assert page.url.endswith('#case/readonly/100')
    q('.node-links a').first.click()
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    expect(q('.verdict')).to_have_attribute('data-result','1')
    q('[data-action="reset-case"]').click()
    assert page.url.endswith('#case/readonly')
    page.keyboard.press('/')
    expect(q('#query')).to_be_focused()
    q('#query').fill('#000')
    expect(q('#matches a')).to_have_count(0)
    q('#query').fill('#025')
    expect(q('#matches a')).to_have_count(1)
    page.keyboard.press('Enter')
    expect(q('.source-url')).to_be_visible()
    page.keyboard.press('Control+k')
    q('#query').fill('MCP')
    page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
    expect(q('#node-title')).to_have_text(db.by_id['mcp']['title'])
    expect(q('.cross-links a')).to_have_count(3)
    page.keyboard.press('/')
    q('#query').fill('投毒')
    page.keyboard.press('Escape')
    expect(q('#search')).to_be_hidden()
    expect(q('#node-title')).to_have_text(db.by_id['mcp']['title'])
    page.keyboard.press('/')
    q('#query').fill('DeepSeek R1')
    page.keyboard.press('Enter')
    expect(q('#node-title')).to_contain_text('DeepSeek')
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    go('sources')
    expect(q('#bibliography .source')).to_have_count(len(db.refs))
    q('#ref-book').select_option('models')
    q('#ref-search').fill('DeepSeek')
    assert 0<q('#bibliography .source').count()<10
    fragment=page.url.split('#')[-1]
    assert 'book=models' in fragment and 'DeepSeek' in fragment,fragment
    q('.source-no').first.click()
    page.go_back()
    expect(q('#ref-search')).to_have_value('DeepSeek')
    expect(q('#ref-book')).to_have_value('models')
    # Typing must not spend the browser's history quota or lose the final
    # search when following a result before the pending address has settled.
    q('#ref-search').evaluate('''input=>{
      for(let i=0;i<120;i++){
        input.value=i%2?'DeepSeek':'Deep';
        input.dispatchEvent(new Event('input',{bubbles:true}));
      }
      input.value='DeepSeek R1';
      input.dispatchEvent(new Event('input',{bubbles:true}));
    }''')
    q('.source-no').first.click()
    expect(q('.source-url')).to_be_visible()
    page.go_back()
    expect(q('#ref-search')).to_have_value('DeepSeek R1')
    expect(q('#ref-book')).to_have_value('models')
    q('.download-btn').click()
    expect(q('#downloads a')).to_have_count(len(DOWNLOADS))
    page.keyboard.press('Escape')
    page.set_viewport_size({'width':390,'height':844})
    q('.mobile-menu').click()
    expect(q('#tabs a').first).to_be_focused()
    page.keyboard.press('Escape')
    expect(q('.mobile-menu')).to_be_focused()
    expect(q('#tabs')).to_be_hidden()
    page.keyboard.press('Enter')
    q('#tabs [href="#topics"]').click()
    expect(q('.topic-link')).to_have_count(len(db.topics))
    q('.domain .topic-link').first.click()
    q('.fold').click()
    q('.side-body [href="#topic/access"]').click()
    expect(q('.article-head h1')).to_have_text('身份与授权')
    for route in ['time','topic/agents','book/models','parallel','parallel/models/agents','compare/proof',
                  'tour/first','case/readonly','case','incidents','incidents/1','sources','sources/001',
                  'risk','risk/model','risk/oss/attack','risk/all/sample/skills','risk/cve','risk/cve-2017-5638',
                  'risk/outage/attack','signals','case/poison','tour/poison','compare/poison','compare/exposure',
                  'about','companions','history','home','unavailable','time/all/all/invalid']:
        go(route)
        widths=[320,390,768,961,1200]
        if route in ('risk','risk/cve-2017-5638','risk/model','time'):
            widths.extend([374,375,520,521,760,761,960,1090,1091,1440])
        for w in widths:
            page.set_viewport_size({'width':w,'height':840})
            check_layout()
    if deep:
        exhaustive(page,db)
    # Start with a fresh history, as someone arriving directly from the timeline would.
    page.goto('about:blank')
    page.goto(home,timeout=60000)
    page.set_viewport_size({'width':390,'height':840})
    q('.matrix a[href="#time/inventory/agents"]').click()
    expect(q('.article-head h1')).to_have_text('2018–2019 · Agent 供应链')
    expect(q('.overview-text')).to_contain_text('技术前史')
    selected=[e['id'] for e in db.events if e['date'][:4] in ('2018','2019')
              and db.shelf[db.chapter[e['id']]['id']]['id']=='agents']
    assert q('.timeline .entry').evaluate_all('els=>els.map(a=>a.hash.slice(6))')==selected
    check_layout()
    q('.entry[href="#node/skill-squatting"]').click()
    expect(q('#paper .proof')).to_have_text(db.proofs['study']['name'])
    expect(q('#paper')).to_contain_text('11,460')
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    q('.result-label a[href="#risk/agent/study/publish"]').click()
    assert q('.risk-item').evaluate_all('els=>els.map(el=>el.dataset.node)')==[
        'skill-squatting','dangerous-skills','alexa-review']
    expect(q('.risk-item .date-note')).to_have_text(['会议发表']*3)
    check_layout()
    q('.risk-focus a[href="#tour/voice"]').click()
    expect(q('.stops li')).to_have_count(len(next(t for t in db.db['tours'] if t['id']=='voice')['steps']))
    check_layout()
    page.keyboard.press('/')
    q('#query').fill('Agent 供应链 18-19')
    expect(q('#matches a').first).to_have_attribute('href','#time/inventory/agents')
    page.keyboard.press('Enter')
    expect(q('#view')).to_have_attribute('data-route','time/inventory/agents')
    q('#kind').select_option(label='事件')
    expect(q('.notice')).to_be_visible()
    q('#kind').select_option(label='全部类型')
    expect(q('.entry')).to_have_count(len(selected))
    # A bookmarked CVE must not silently expand to all risks on a fresh visit.
    page.goto('about:blank')
    page.goto(home+'#risk/CVE-2017-5638',timeout=60000)
    expect(q('.risk-item .proof')).to_have_text(['漏洞公告','攻击事件'])
    q('.risk-item a[href="#node/equifax"]').click()
    q('#paper .source-no').first.click()
    page.go_back()
    expect(q('#reader')).to_be_visible()
    page.keyboard.press('Escape')
    expect(q('.risk-item a[href="#node/equifax"]')).to_be_focused()
    go('sources?q=CVE-2017-5638')
    q('.mentions a').first.click()
    expect(q('#reader')).to_be_visible()
    assert page.evaluate('''() => {
      const ids=[...document.querySelectorAll('[id]')].map(el=>el.id);
      return ids.length===new Set(ids).size;
    }''')
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    for bad in ['risk/cve-9999-0000','risk/model/invalid','risk/oss/attack/unknown',
                'case/poison/2222','sources/000','time/invalid','incidents/999','node/unknown']:
        go(bad)
        expect(q('.fallback h1')).to_be_visible()
        expect(q('.risk-item,.entry,.verdict')).to_have_count(0)
    # A fresh fragment visit has no in-app history entry behind the reader.
    page.goto('about:blank')
    page.goto(home+'#node/deepseek-r1',timeout=60000)
    expect(q('#node-title')).to_contain_text('DeepSeek')
    check_layout()
    page.keyboard.press('Escape')
    expect(q('#reader')).to_be_hidden()
    assert page.url.endswith('#topic/weights')
    if not single:
        q('.entry[href="#node/deepseek-r1"]').click()
        q('.node-end a[href*="read/"]').click()
        expect(q('#node-deepseek-r1')).to_be_in_viewport()
        check_layout()
        q('#node-deepseek-r1 a[href="../index.html#node/deepseek-r1"]').click()
        expect(q('#node-title')).to_contain_text('DeepSeek')
        page.goto(home.split('index.html')[0]+'read/risks.html#model',timeout=60000)
        expect(q('.risk-manual #model h2')).to_be_in_viewport()
        expect(q('.risk-index li')).to_have_count(sum(len(r['tracks']) for r in db.records.values()))
        check_layout()
        q('#model .risk-index a[href$="#node-instruction-poison"]').click()
        expect(q('#node-instruction-poison')).to_be_in_viewport()
        q('#node-instruction-poison a[href="risks.html#model"]').click()
        expect(q('.risk-manual #model h2')).to_be_in_viewport()
    assert not errors,errors
    ctx.close()
    if not single:
        fallback=browser.new_page(java_script_enabled=False,viewport={'width':320,'height':700})
        fallback.goto(home+'#risk',timeout=60000)
        expect(fallback.locator('.mast .library-home')).to_be_visible()
        expect(fallback.locator('.mast .tabs,.mast button,.hero-links,.stats,.hero figure,.footer button').filter(visible=True)).to_have_count(0)
        expect(fallback.locator('.fallback a')).to_have_count(3)
        static_risk=fallback.locator('.fallback a[href$="read/risks.html"]')
        expect(static_risk).to_be_in_viewport()
        static_risk.click()
        expect(fallback.locator('.risk-index li')).to_have_count(sum(len(r['tracks']) for r in db.records.values()))
        fallback.locator('#model .risk-index a[href$="#node-instruction-poison"]').click()
        expect(fallback.locator('#node-instruction-poison')).to_be_in_viewport()
        fallback.close()
    print('Navigation, keyboard, sharing, layout and reading OK',home,flush=True)


def exhaustive(page,db):
    # Chromium's history API can handle this many same-document transitions.
    result=page.evaluate('''() => {
      const db=JSON.parse(document.getElementById("db").textContent);
      let visited=0, combinations=0, pairs=0, riskFilters=0, timeFilters=0, timeCells=0, riskCells=0;
      const topics=db.books.flatMap(b=>b.topics);
      const labels=new Map(db.risks.records.map(r=>[r.node,r.dateLabel]));
      function open(path) {
        history.replaceState({}, "", "#"+path);
        dispatchEvent(new PopStateEvent("popstate"));
        const stale=path.startsWith("node/")?!document.querySelector("#reader[open]"):document.querySelector("#view").dataset.route!==path;
        if(stale || document.documentElement.scrollWidth>innerWidth+1) throw Error("Unexpected route "+path);
        visited++;
      }
      for(const topic of topics){
        open("topic/"+topic.id);
        for(const e of topic.events) {
          open("node/"+e.id);
          const reader=document.getElementById("reader");
          if(document.querySelector("#node-title").textContent!==e.title ||
             reader.querySelector("time").dateTime!==e.date ||
             reader.querySelector(".date-note")?.textContent!==labels.get(e.id) ||
             reader.querySelectorAll(".source").length!==e.refs.length || reader.scrollWidth>reader.clientWidth+1)
            throw Error(e.id);
        }
        for(const b of topics) {
          if(b===topic)continue;
          open("parallel/"+topic.id+"/"+b.id);
          if(document.querySelectorAll(".parallel-events a").length!==topic.events.length+b.events.length)
            throw Error("Incomplete pair");
          pairs++;
        }
      }
      for(const c of db.cases){
        open("case/"+c.id);
        for(const a of [0,1,2]) for(const b of [0,1,2]) for(const d of [0,1,2]){
          const opts=[a,b,d];
          opts.forEach((v,i)=>document.querySelector('[name="step-'+i+'"][value="'+v+'"]').checked=true);
          document.querySelector(".experiment input:checked").dispatchEvent(new Event("change",{bubbles:true}));
          const code=opts.join("");
          const expected="#case/"+c.id+(code===c.initial?"":"/"+code);
          const k=Math.max(...opts);
          if(document.querySelector(".verdict").dataset.result!==String(k) ||
             document.querySelector(".verdict h2").textContent!==c.labels[k] ||
             !c.checks.every((r,i)=>document.querySelector(".verdict").textContent.includes(r.options[opts[i]].reason)) ||
             location.hash!==expected) throw Error(c.id+" "+code+" "+location.hash);
          combinations++;
        }
      }
      for(const s of db.sources) {
        open("sources/"+s.id);
        if(document.querySelector(".source-url a").getAttribute("href")!==s.url)throw Error(s.id);
      }
      const years=new Map(topics.flatMap(t=>t.events.map(e=>[e.id,Number(e.date.slice(0,4))])));
      const records=db.risks.records;
      const span=p=>p.first===p.last?String(p.first):p.first+'–'+p.last;
      const inPeriod=(p,e)=>!p || (years.get(e.id)>=p.first && years.get(e.id)<=p.last);
      // Check the visible links independently of the filters they lead to. A missing
      // or transposed cell can otherwise go unnoticed when totals still balance.
      open('home');
      const matrix=document.querySelectorAll('.matrix .cell');
      for(const b of db.books)for(const p of db.periods){
        const cell=matrix[timeCells++];
        const n=b.topics.flatMap(t=>t.events).filter(e=>inPeriod(p,e)).length;
        const label=span(p)+' · '+b.name+' · '+n+' 个节点';
        if(!cell || (n ? cell.hash!=='#time/'+p.id+'/'+b.id || cell.textContent!==String(n) ||
            cell.getAttribute('aria-label')!==label : !cell.classList.contains('empty')))
          throw Error('Timeline cell '+label);
      }
      if(matrix.length!==timeCells)throw Error('Extra timeline cell');
      open('risk');
      const riskGrid=document.querySelectorAll('.risk-cell');
      for(const t of db.risks.tracks)for(const p of db.risks.eras){
        const cell=riskGrid[riskCells++];
        const group=records.filter(r=>r.tracks.includes(t.id) && inPeriod(p,{id:r.node}));
        const kinds=db.risks.evidence.filter(k=>group.some(r=>r.evidence===k.id));
        const label=t.name+' · '+span(p)+' · '+group.length+' 条 · '+kinds.map(k=>k.name).join('、');
        if(!cell || (group.length ? cell.hash!=='#risk/'+t.id+'/all/'+p.id ||
            cell.getAttribute('aria-label')!==label ||
            [...cell.querySelectorAll('[data-proof]')].map(el=>el.dataset.proof).join()!==kinds.map(k=>k.id).join()
            : !cell.classList.contains('empty')))throw Error('Risk cell '+label);
      }
      if(riskGrid.length!==riskCells)throw Error('Extra risk cell');
      const codes=[...new Set(records.filter(r=>r.cve).map(r=>r.cve.toLowerCase()))];
      for(const track of ['all','cve',...codes,...db.risks.tracks.map(t=>t.id)]){
        for(const kind of ['all',...db.risks.evidence.map(k=>k.id)]){
          for(const era of [null,...db.risks.eras]){
            const route='risk/'+track+'/'+kind+(era?'/'+era.id:'');
            open(route);
            const want=records.filter(r=>(track==='all'||r.tracks.includes(track)||(track==='cve'&&!!r.cve)||track===r.cve?.toLowerCase())
              && (kind==='all'||r.evidence===kind)
              && (!era || (years.get(r.node)>=era.first && years.get(r.node)<=era.last)));
            const rows=[...document.querySelectorAll('.risk-item')];
            if(rows.length!==want.length || rows.some((el,i)=>el.dataset.node!==want[i].node ||
                el.querySelector('.proof').dataset.proof!==want[i].evidence ||
                el.querySelector('.date-note').textContent!==want[i].dateLabel ||
                el.querySelector('p').textContent!==want[i].change ||
                el.querySelector('h2 a,h3 a').hash!=='#node/'+want[i].node)) throw Error(route);
            if((!rows.length)!==!!document.querySelector('.notice'))throw Error('empty result '+route);
            if(track==='cve'){
              const got=[...document.querySelectorAll('.code-list a')].map(a=>a.textContent);
              const ids=[...new Set(want.map(r=>r.cve))];
              if(ids.length!==got.length||ids.some((id,i)=>id!==got[i]))throw Error('index '+route);
            }
            riskFilters++;
          }
        }
      }
      for(const c of db.comparisons)open("compare/"+c.id);
      for(const tour of db.tours){
        open('tour/'+tour.id);
        const steps=[...document.querySelectorAll('.stops li a')];
        if(steps.length!==tour.steps.length || steps.some((el,i)=>el.hash!=='#node/'+tour.steps[i].node))
          throw Error('Tour '+tour.id);
      }
      const periods=[null,...db.periods];
      const kinds={all:null,release:'发布',practice:'实践',spec:'规范',paper:'论文',event:'事件',policy:'政策',report:'报告'};
      for(const b of [null,...db.books]){
        const events=(b?b.topics:topics).flatMap(t=>t.events).sort((a,b)=>a.date.localeCompare(b.date));
        for(const [key,kind] of Object.entries(kinds)){
          const matching=events.filter(e=>!kind || e.kind===kind);
          const groups=periods.map(p=>matching.filter(e=>inPeriod(p,e)));
          for(const [i,p] of periods.entries()){
            const route='time/'+(p?.id||'all')+'/'+(b?.id||'all')+'/'+key;
            open(route);
            const expected=groups[i];
            const counts=[...document.querySelectorAll('.side-body a em')];
            const rows=[...document.querySelectorAll('.entry')];
            if(counts.length!==groups.length || counts.some((el,j)=>el.textContent!==String(groups[j].length)) ||
               document.querySelector('.result-label b').textContent!==expected.length+' 个节点' ||
               document.querySelector('#kind option:checked').textContent!==(kind||'全部类型') ||
               document.querySelector('.filters a[aria-current]').dataset.book!==(b?.id||'all') ||
               (!expected.length)!==!!document.querySelector('.notice'))throw Error('filter '+route);
            if(rows.length!==expected.length || rows.some((el,j)=>el.hash!=='#node/'+expected[j].id ||
              el.querySelector('time').dateTime!==expected[j].date ||
              el.querySelector('.date-note')?.textContent!==labels.get(expected[j].id)))throw Error('rows '+route);
            timeFilters++;
          }
        }
      }
      return {visited,combinations,pairs,riskFilters,timeFilters,timeCells,riskCells};
    }''')
    assert result['combinations']==27*len(db.db['cases'])
    assert result['pairs']==len(db.topics)*(len(db.topics)-1)
    assert result['riskFilters']==(2+len(db.tracks)+len(db.cves))*(1+len(db.proofs))*(1+len(db.risk['eras']))
    assert result['timeFilters']==(1+len(db.db['periods']))*(1+len(db.books))*(1+len({e['kind'] for e in db.events}))
    print('Exhaustive checks',result)


def main():
    ap=ArgumentParser()
    ap.add_argument('--url',help='Deployed site, with trailing slash or index.html')
    ap.add_argument('--engine',choices=['chromium','webkit','firefox'],default='chromium')
    ap.add_argument('--offline',action='store_true',help='Also test file:// with no network')
    ap.add_argument('--full',action='store_true',help='Exercise all pairings and cases in Chromium')
    args=ap.parse_args()
    with sync_playwright() as p,local() as home:
        b=launch(p,args.engine)
        try:
            exercise(b,args.url or home,args.full and args.engine=='chromium')
            if args.offline:
                exercise(b,(ROOT/'downloads/atlas.html').as_uri())
                with TemporaryDirectory() as tmp:
                    with ZipFile(ROOT/ARCHIVE) as z:
                        z.extractall(tmp)
                    exercise(b,(Path(tmp)/'supply-chain-atlas/index.html').as_uri())
        finally:
            b.close()


if __name__=='__main__':
    main()
