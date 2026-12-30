/* Chain Atlas. No network calls: the same dataset powers the site and offline edition. */
(() => {
  'use strict';
  const $ = (q, root = document) => root.querySelector(q);
  const $$ = (q, root = document) => [...root.querySelectorAll(q)];
  const db = JSON.parse($('#db').textContent);
  const {books, periods, cases, comparisons, sources, incidents, tours, companions} = db;
  const view = $('#view');
  const baseTitle = document.title;
  const reader = $('#reader'), search = $('#search'), downloads = $('#downloads');
  const topics = books.flatMap(b => b.topics);
  const byId = (arr, id) => arr.find(e => e.id === id);
  const topic = id => byId(topics, id);
  const book = id => byId(books, id);
  const period = id => byId(periods, id);
  const node = id => nodeIndex.get(id);
  const num = n => String(n).padStart(2, '0');
  const year = e => Number(e.date.slice(0, 4));
  const stamp = e => e.date.replaceAll('-', '.');
  const inPeriod = (e, p) => year(e) >= p.first && year(e) <= p.last;
  const span = p => p.first === p.last ? p.first : p.first + '–' + p.last;
  const byDate = (a, b) => year(a) - year(b) || a.date.localeCompare(b.date) || a.no - b.no;
  const join = (list, fn) => list.map(fn).join('');
  const esc = v => String(v).replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[s]);
  const art = (name = 'arrow', cls = '') => `<svg class="icon ${cls}" aria-hidden="true"><use href="#${name}"/></svg>`;
  const link = (url, label, cls='arrow-link') => `<a class="${cls}" href="#${url}">${label}${art()}</a>`;
  const outside = (url, label) => `<a class="out" target="_blank" rel="noopener noreferrer" href="${esc(url)}">${esc(label)}${art('external')}</a>`;
  const copyButton = () => `<button class="copy-btn" data-action="copy" aria-label="复制链接">${art('copy')}<span>复制链接</span></button>`;
  const readBase = $('a[href$="read/index.html"]').getAttribute('href').slice(0,-10);
  const sectionHead = (title, sub, links = '') => `<div class="section-title"><h2>${title}</h2>${sub ? `<p>${sub}</p>` : ''}${links ? `<nav aria-label="${esc(title)}相关链接">${links}</nav>` : ''}</div>`;
  const tone = o => `data-book="${o.book || o.id}"`;
  const eventIndex = [], nodeIndex = new Map();
  const sourcesById = new Map();
  sources.forEach((s, i) => {
    s.no = String(i+1).padStart(3,'0');
    s.nodes = [];
    sourcesById.set(s.id, s);
  });
  books.forEach((b, i) => {
    b.no = num(i+1);
    b.topics.forEach(t => {
      t.book = b.id;
      t.no = num(topics.indexOf(t)+1);
      t.events.forEach((e, index) => {
        Object.assign(e, {topic:t.id, book:b.id, position:index, no:eventIndex.length+1, period:periods.find(p=>inPeriod(e,p)).id});
        eventIndex.push(e);
        nodeIndex.set(e.id,e);
        e.refs.forEach(ref => sourcesById.get(ref).nodes.push(e.id));
      });
    });
  });
  const events = [...eventIndex].sort(byDate);
  const kinds = ['发布','实践','规范','论文','事件','政策','报告'];
  const kindIds = ['release','practice','spec','paper','event','policy','report'];
  const chronicle = p => events.filter(e => e.period === p.id);
  const bookEvents = b => events.filter(e => e.book === b.id);
  const labels = {home:'全景', time:'演进年表', topics:'专题脉络', parallel:'双线并读', risk:'风险演进', incidents:'事件档案', tour:'阅读路线', compare:'概念对照', case:'交互案例', sources:'资料索引', about:'编选说明'};
  let pageTitle = '', currentList = [], activePage = '', activeNode = null, originFocus = null;
  let searchOrigin = null, searchCursor = -1, toastTimer;

  function pageHead(name, text, extra = '', tag='') {
    pageTitle = name;
    return `<div class="page-head"><div><div class="crumb"><a href="#home">全景</a><span>/</span>${tag || labels[activePage] || name}</div>
      <h1>${name}</h1><p>${text}</p></div>${extra || copyButton()}</div>`;
  }

  function quickNodes(ids) {
    return `<div class="node-links">${join(ids, id => {
      const e = node(id);
      return `<a href="#node/${id}" ${tone(e)}><time>${year(e)}</time>${e.title}${art()}</a>`;
    })}</div>`;
  }

  function grid() {
    const names = ['开源','交付','模型','Agent'];
    const rows = books.map(b => ({
      b, entries:periods.map(p => bookEvents(b).filter(e=>inPeriod(e,p)))
    }));
    return `<div class="matrix" style="--columns:${periods.length}" role="group" aria-label="按时期和领域浏览，数字表示收录的节点数">
      <span class="matrix-key"><span>领域</span><span>时期</span></span>
      ${join(periods,(p,i)=>`<a class="matrix-date" href="#time/${p.id}" style="--pos:${i+2}"><time>${span(p)}</time><span>${p.name}</span></a>`)}
      ${join(rows,({b,entries},r)=>`<a class="matrix-book" href="#book/${b.id}" ${tone(b)} style="--row:${r+2}"><b></b><span>${b.name}</span><em>${names[r]}</em></a>
      ${join(entries,(part,i)=>{
        const css = `style="--row:${r+2};--pos:${i+2}"`;
        const n = part.length;
        const info = `${span(periods[i])} · ${b.name} · ${n} 个节点`;
        if (!n) return `<span class="cell empty" role="img" aria-label="${info}，本册未收录" ${css}></span>`;
        return `<a href="#time/${periods[i].id}/${b.id}" ${tone(b)} class="cell" ${css} aria-label="${info}" title="${info}"><span class="dot ${n >= 10?'big':n >= 5?'medium':''}">${n}</span></a>`;
      })}`)}
      </div>`;
  }

  function matrixSection() {
    return `<section class="chronology">
      ${sectionHead('演进年表','数字为各领域当期收录的篇数，包含技术前史。点数字展开阅读。',link('history','年代导读')+link('time','展开年表'))}
      ${grid()}
    </section>`;
  }

  function spark(t) {
    const start = year(t.events[0]), end = year(t.events.at(-1));
    const range = Math.max(1,end-start);
    const columns = new Map();
    for (const e of t.events) {
      const x = 3+Math.round((year(e)-start)/range*118);
      columns.set(x,1+(columns.get(x)||0));
    }
    const step = Math.min(4.15,24/(Math.max(...columns.values())-1));
    const dots = join([...columns], ([x,n]) => {
      return join(Array.from({length:n}),(_,row)=>
        `<circle cx="${x}" cy="${(27-row*step).toFixed(1)}" r="${step*.47}" />`);
    });
    return `<div class="spark"><span>${start}–${end}</span><svg viewBox="0 0 124 31" aria-hidden="true">
      <path d="M3 27H121" stroke="currentColor" stroke-opacity=".56" stroke-width=".8"/>${dots}</svg></div>`;
  }

  function topicLink(t) {
    return `<a href="#topic/${t.id}" class="topic-link" ${tone(t)}><h3>${t.title}</h3>${spark(t)}<p>${t.question}</p>
      <span class="more">${t.events.length} 个节点${art()}</span></a>`;
  }
  function shelves(heading='h3') {
    return join(books,b=>`<section class="domain" ${tone(b)}>
      <a class="domain-title" href="#book/${b.id}"><i>${b.no}</i><${heading}>${b.name}</${heading}>${art()}</a>
      ${join(b.topics,topicLink)}</section>`);
  }
  function highlights() {
    return `<div class="highlight-list">${join(['readonly','release','model','inventory'].map(id=>byId(cases,id)), c=>`
      <a href="#case/${c.id}" ${tone(c)}><span>${c.tag}</span><h3>${c.title}</h3>${art()}</a>`)}</div>`;
  }
  function home() {
    return `${matrixSection()}${riskShelf()}
      <section class="areas">${sectionHead('专题脉络','每条线独立标记所选年份，点越密集，收录的节点越多。',link('tour','按问题选读')+link('incidents','事件档案'))}${shelves()}</section>
      <section class="pick">${sectionHead('交互案例','改动一项条件，看看结论如何变化。',link('case','全部案例'))}${highlights()}</section>
      <div class="related"><span>同一书房</span>${link('companions','跨册对读')}${join(companions,b=>outside(b.url,b.title))}</div>`;
  }
  function companionView() {
    return pageHead('跨册对读','从本册的历史节点出发，接着读书房里另外三册对原理、机制和验收的解释。带斜箭头的链接将打开对应书册。')+
      join(companions,b=>`<section class="pair-list">${sectionHead(b.title,b.links.length+' 处对读',outside(b.url,'打开此册'))}
        ${join(b.links,(item)=>{
          const e=node(item.node);
          return `<div ${tone(e)}>${link('node/'+e.id,year(e)+'　'+e.title)}${outside(b.url+'#node/'+item.target,item.name)}</div>`;
        })}</section>`);
  }
  function topicsView() {
    return pageHead('专题脉络','沿一个具体问题读历史，或选择两条线，比较同一年发生了什么。',link('parallel','双线并读'))+shelves('h2');
  }

  function eraView() {
    currentList=periods.flatMap(p=>p.featured);
    return pageHead('年代导读','从程序的再分发权，读到模型的来源和智能体的行动权限。十一段历史，每一段从当时需要回答的一个问题开始。')+
      `<div class="era-guide">${join(periods,p=>`<article>
        <header><a href="#time/${p.id}"><time>${span(p)}</time><b>${p.name}</b></a></header>
        <div><h2>${p.question}</h2><p>${p.intro}</p><p>${p.read}</p>
          <div class="era-nodes">${join(p.featured,k=>`<a href="#node/${k}" ${tone(node(k))}>${node(k).title}</a>`)}</div>
          ${link('time/'+p.id,'展开这一时期的 '+chronicle(p).length+' 个节点')}</div>
        </article>`)}</div><div class="next-page">${link('home','回到全景')}${link('risk','接着读风险演进')}</div>`;
  }

  function sidebar(title, entries, selected, mobileLabel='') {
    const side = `<div class="side-body">${join(entries, (item,i)=>`<a href="#${item.link}" ${item.book ? tone(item) : ''} ${item.id===selected?'aria-current="page"':''}>
      <small>${item.no || num(i+1)}</small><span>${item.name}</span>${item.count!=null ? `<em>${item.count}</em>`:''}</a>`)}</div>`;
    return `<aside class="side" aria-label="${title}"><h2>${title}</h2>
      <button class="fold" data-action="fold" aria-expanded="false">${title}<span>${mobileLabel || entries.find(e=>e.id===selected)?.name || '选择'}</span>${art('chevron')}</button>${side}</aside>`;
  }
  function series(kind, list, selected, title) {
    return sidebar(title,list.map(c=>({id:c.id,name:c.tag,book:c.book,link:kind+'/'+c.id})),selected);
  }
  function articleHeader(tag, title, question='') {
    pageTitle = title;
    return `<header class="article-head"><div class="small-row"><div class="crumb"><a href="#home">全景</a><span>/</span>${tag}</div>${copyButton()}</div>
      <h1>${title}</h1>${question?`<p>${question}</p>`:''}</header>`;
  }
  function timelineRows(list, split=false, heading='h3') {
    currentList = list.map(e=>e.id);
    if (!list.length) return '<p class="notice">这一组条件下没有收录节点。可以切换时期、领域或类型。</p>';
    let last = '';
    return `<div class="timeline">${join(list, e=>{
      const p = period(e.period);
      const cut = split && last !== e.period ? `<a class="period-band" href="#time/${p.id}"><time>${span(p)}</time>${p.name}${art()}</a>` : '';
      last=e.period;
      return cut+`<a href="#node/${e.id}" class="entry" ${tone(e)}>
        <time datetime="${e.date}">${stamp(e)}${dateNote(e)}</time><div>
          <div class="entry-tags">${topic(e.topic).title}<i></i>${e.kind}${riskIndex.has(e.id)?`<i></i>${proof(riskIndex.get(e.id)).name}`:""}</div>
          <${heading}>${e.title}</${heading}><p>${e.question}</p></div>${art()}</a>`;
    })}</div>`;
  }
  function timeView([pid,bid,kid]) {
    if (!kindIds.includes(kid)) kid=undefined;
    const p = period(pid), b = book(bid), kind = kinds[kindIds.indexOf(kid)];
    const matching = events.filter(e=>(!b || b.id===e.book) && (!kind || kind===e.kind));
    const forPeriod = item => matching.filter(e=>e.period===item.id);
    const filtered = p ? forPeriod(p) : matching;
    const address = (id,area,k) => 'time/'+(id||'all')+(area || k ? '/'+(area||'all') : '')+(k?'/'+k:'');
    const items = [{id:'all',name:'全部年代',no:'—',link:address('all',b?.id,kid),count:matching.length},
      ...periods.map(p=>({id:p.id,name:p.name,no:span(p),link:address(p.id,b?.id,kid),count:forPeriod(p).length}))];
    const filter = `<div class="controls"><div class="filters" role="group" aria-label="选择领域">${join([{id:'all',name:'全部领域'}, ...books],opt=>
      `<a href="#${address(p?.id,opt.id==='all'?'':opt.id,kid)}" ${tone(opt)} ${opt.id===(b?.id||'all')?'aria-current="true"':''}>${opt.name}</a>`)}
      </div><select id="kind" aria-label="节点类型"><option value="#${address(p?.id,b?.id)}">全部类型</option>
      ${join(kinds,(label,i)=>`<option value="#${address(p?.id,b?.id,kindIds[i])}" ${kind===label?'selected':''}>${label}</option>`)}
      </select></div>`;
    const voice = p?.id==='inventory' && b?.id==='agents';
    const overview = voice
      ? `<p>当时的语音助手已经能把请求交给第三方技能。两篇研究分别检查平台选中了谁、对话中由谁接收资料。另外四篇分别讨论浏览器控制、对话资料、跨设备授权与服务描述。</p>
         <p>这里收录的是技术前史。语音技能由外部服务响应，今天的 Agent Skills 可以作为文件和脚本分发。</p>`
      : p ? `<p>${p.intro}</p><p>${p.read}</p>` : '';
    const header = p
      ? articleHeader('<a href="#time">演进年表</a>',span(p)+' · '+(voice ? b.name : p.name),voice ? '用户说出一个名字，究竟哪家服务接到了请求？' : p.question)+`<div class="overview-text">${overview}</div>`
      : articleHeader('演进年表','1955 – 2026','按史料所能支持的精度标注日期。选择一个时期，读当时的问题与变化。');
    const tip = (voice ? link('tour/voice','从语音技能到工具')+link('risk/agent/study/publish','对读 2018–2021 年研究') : '')+
      (b||kind ? link(address(p?.id),'清除筛选') : link('history','年代导读')+link('risk','风险演进')+link('parallel','双线并读'));
    return `<div class="layout era-layout">${sidebar('选择时期',items,p?.id||'all')}
      <article>${header}${filter}<div class="result-label"><b>${filtered.length} 个节点</b>${tip}</div>${timelineRows(filtered,!p,'h2')}</article></div>`;
  }
  function bookView(b) {
    const menu = books.map(v=>({id:v.id,link:'book/'+v.id,name:v.name,book:v.id,count:bookEvents(v).length}));
    return `<div class="layout">${sidebar('四个领域',menu,b.id)}<article ${tone(b)}>
      ${articleHeader('<a href="#topics">专题</a><span>/</span>'+b.name,b.title,b.lead)}
      <h2 class="sr-only">本领域专题</h2><div class="topic-row">${join(b.topics,topicLink)}</div>
      ${sectionHead('选读节点', '',(b.id==='agents'?link('tour/voice','从语音技能到工具'):'')+link('time/all/'+b.id,'查看全部 '+bookEvents(b).length+' 个节点'))}
      ${timelineRows(b.featured.map(node).sort(byDate))}</article></div>`;
  }
  function topicView(t) {
    const selected = book(t.book);
    const items = topics.map(v=>({id:v.id,name:v.title,book:v.book,link:'topic/'+v.id,count:v.events.length}));
    const intro = articleHeader(`<a href="#topics">专题</a><span>/</span><a href="#book/${t.book}">${selected.name}</a>`,t.title,t.question);
    const counterpart = topics[(topics.indexOf(t)+4)%topics.length];
    return `<div class="layout">${sidebar('专题脉络',items,t.id)}<article ${tone(t)}>
      ${intro}<div class="overview-text"><p>${t.intro}</p><p>${t.takeaway}</p></div>
      <div class="result-label"><b>${t.events.length} 个节点</b>${link('parallel/'+t.id+'/'+counterpart.id,'选另一条线对读')}<a class="arrow-link" href="${readBase}${t.id}.html">连续阅读${art()}</a></div>
      ${timelineRows(t.events,false,'h2')}</article></div>`;
  }

  function parallelView([left, right]) {
    const a = topic(left) || topic('build');
    const b = topic(right) && right !== a.id ? topic(right) : topic(a.id==='loading'?'build':'loading');
    const choose = (t,other,i) => `<label ${tone(t)}><span>${i===0?'左':'右'}线 · ${book(t.book).name}</span>
      <select id="line-${i}" aria-label="${i===0?'左':'右'}线">${join(books,g=>`<optgroup label="${g.name}">${join(g.topics,v=>`
      <option value="${v.id}" ${t.id===v.id?'selected':''} ${v.id===other.id?'disabled':''}>${v.title}</option>`)}</optgroup>`)}</select></label>`;
    const lineIntro = t => `<div ${tone(t)}>${link('topic/'+t.id,t.title)}<p>${t.question}</p></div>`;
    const both = [...a.events,...b.events].sort(byDate);
    currentList = both.map(e=>e.id);
    const years = [...new Set(both.map(year))];
    function together(items, side) {
      return `<div class="parallel-events ${side}" ${tone(side==='left'?a:b)}>${join(items,e=>
        `<a href="#node/${e.id}"><small>${e.kind}</small><span>${e.title}</span>${art()}</a>`)||'<span class="dash">—</span>'}</div>`;
    }
    const intro=pageHead('双线并读','自选两条脉络，按公开年份对齐。空行表示本册未收录该线当年的材料，同年出现不代表相互影响。');
    pageTitle=a.title+' / '+b.title+' · 双线并读';
    return intro+`<div class="parallel-choice">${choose(a,b,0)}<a href="#parallel/${b.id}/${a.id}" class="square" aria-label="交换两条线">${art('swap')}</a>${choose(b,a,1)}</div>
      <div class="duet">${lineIntro(a)}${lineIntro(b)}</div>
      <div class="parallel-rows">${join(years,y=>`<div class="parallel-row">
        ${together(a.events.filter(e=>year(e)===y),'left')}<time>${y}</time>${together(b.events.filter(e=>year(e)===y),'right')}</div>`)}</div>
      <div class="duet end-duet"><div ${tone(a)}><p>${a.takeaway}</p></div><div ${tone(b)}><p>${b.takeaway}</p></div></div>`;
  }
  // The atlas counts unique nodes. One record can belong to more than one track.
  const {tracks, evidence, eras, records, signals} = db.risks;
  const riskIndex = new Map(records.map(r=>[r.node,r]));
  const dateNote = e => riskIndex.has(e.id)?`<small class="date-note">${riskIndex.get(e.id).dateLabel}</small>`:'';
  const proof = r => byId(evidence,r.evidence);
  const track = id => byId(tracks,id);
  const cves = [...new Set(records.filter(r=>r.cve).map(r=>r.cve))];
  const isTrack = (r,id) => !id || (id==='cve' ? !!r.cve : r.tracks.includes(id) || r.cve?.toLowerCase()===id);
  const riskPath = (id,kind,era) => 'risk'+(id||kind||era?'/'+(id||'all'):'')+(kind||era?'/'+(kind||'all'):'')+(era?'/'+era:'');
  const riskMark = id => `<i class="risk-mark" data-proof="${id}" aria-hidden="true"></i>`;
  const riskBadge = r => `<span class="proof" data-proof="${r.evidence}">${riskMark(r.evidence)}${proof(r).name}</span>`;
  const cveLink = r => r.cve?`<a class="cve" href="#risk/${r.cve.toLowerCase()}">${r.cve}</a>`:'';

  function riskMeta(r) {
    return `<div class="risk-meta">${riskBadge(r)}${join(r.tracks,k=>`<a href="#risk/${k}">${track(k).name}</a>`)}${cveLink(r)}</div>`;
  }
  function riskShelf() {
    const choices=[
      ['vuln','组件漏洞','从 Struts 修复到 Equifax 泄露','delivery'],
      ['all/attack','攻击事件','从镜像改动到更新渠道失守','delivery'],
      ['oss','开源软件投毒','从维护权交接到连锁发布','origins'],
      ['model','大模型投毒','从训练样本到权重后门','models'],
      ['agent','Agent 风险','从语音技能到记忆与工具','agents']
    ];
    return `<section class="risk-shelf">${sectionHead('风险演进','沿交付过程，分清漏洞、恶意改动和实验结果。',link('risk','全部 '+records.length+' 条')+link('signals','报告数据'))}
      <div class="risk-doors">${join(choices,([id,name,text,b])=>`<a data-book="${b}" href="#risk/${id}"><h3>${name}${art()}</h3><p>${text}</p></a>`)}</div></section>`;
  }

  function riskChart() {
    return `<figure class="risk-chart"><div class="risk-grid" style="--cols:${eras.length}" role="group" aria-label="按风险和时期选择记录，符号表示该格收录的证据类型">
      <span class="risk-axis">风险 / 时期</span>
      ${join(eras,p=>`<a class="risk-axis" href="#${riskPath('','',p.id)}" title="${p.title}"><time>${span(p)}</time><span>${p.label}</span></a>`)}
      ${join(tracks,t=>{
        const rows = records.filter(r=>isTrack(r,t.id));
        return `<a ${tone(t)} class="risk-axis" href="#risk/${t.id}" aria-label="${t.name}"><span>${t.name}</span><em>${t.short}</em>${art()}</a>`+
          join(eras,p=>{
            const part=rows.filter(r=>inPeriod(node(r.node),p));
            if(!part.length)return `<span class="risk-cell empty" role="img" aria-label="${t.name} · ${span(p)} · 未收录"></span>`;
            const types=evidence.filter(k=>part.some(r=>r.evidence===k.id));
            const label=`${t.name} · ${span(p)} · ${part.length} 条 · ${types.map(k=>k.name).join('、')}`;
            return `<a class="risk-cell" href="#${riskPath(t.id,'',p.id)}" title="${label}" aria-label="${label}">${join(types,k=>riskMark(k.id))}</a>`;
          });
      })}
    </div><figcaption>每种符号在一格中只出现一次，代表该时期收录的证据类型。点行名、年份或符号筛选。</figcaption></figure>`;
  }
  function riskSignals() {
    const lead=pageHead('四组报告数据','攻击事件、依赖包、恶意包和技能样本各有统计单位。先看收集时间和样本范围，再判断这些数据能回答哪个问题。','', '<a href="#risk">风险演进</a><span>/</span>报告数据');
    currentList=signals.map(s=>s.node);
    return lead+`<div class="signals">${join(signals,s=>{
      const e=node(s.node);
      return `<article ${tone(e)}><div><small>${esc(sourcesById.get(e.refs[0]).org)}　·　${s.window}</small><strong>${s.figure}</strong>${s.unit}</div>
        <div><h2>${link('node/'+s.node,e.title)}</h2><p>${e.story}</p>
        <p><b>解读边界</b>　${e.limit}</p><div class="refs-inline">${join(e.refs,refChip)}</div></div></article>`;
    })}</div><div class="next-page">${link('risk','回到风险演进')}${link('tour/breach','从公告读到攻击')}</div>`;
  }
  function riskView([id,kind,when]) {
    id=id?.toLowerCase();
    const t=track(id), cve=cves.find(c=>c.toLowerCase()===id);
    if(!id || id==='all')id='';
    const k=byId(evidence,kind), p=byId(eras,when);
    const selected=records.filter(r=>isTrack(r,id) && (!p || inPeriod(node(r.node),p)));
    const list=selected.filter(r=>!k || k.id===r.evidence);
    currentList=list.map(r=>r.node);
    const all=!id&&!k&&!p;
    const title=t?.name || cve || (id==='cve'?'CVE 编号索引':k?.name || (p?span(p)+' · '+p.label:'风险演进'));
    const lead=t?.question || (cve?'沿同一个编号对读公告和相关记录。核对日期时，请区分修复发布、事件发生和调查确认。':
      id==='cve'?'本册收录 '+cves.length+' 个相关编号。编号可以关联组件缺陷，也可以关联恶意发布。选择编号查看对应记录。':
      k?.note || (p?p.text:db.risks.intro));
    const head=pageHead(title,lead,'',all?'风险演进':'<a href="#risk">风险演进</a><span>/</span>筛选记录');
    if(!all) pageTitle=[title,k&&id?k.name:'',p&&(id||k)?span(p):'','风险演进'].filter(Boolean).join(' · ');
    const select=(axis,label,options,value)=>`<select id="risk-${axis}" aria-label="${label}">${join(options,([name,v])=>`<option value="${v}" ${value===v?'selected':''}>${name}</option>`)}</select>`;
    const toolbar=`<div class="risk-bar">
      <div class="risk-selects">${select('track','风险类型',[['全部风险',''],...tracks.map(it=>[it.name,it.id]),['CVE 编号索引','cve'],...(cve?[[cve,id]]:[])],id)}
      ${select('era','风险时期',[['全部时期',''],...eras.map(it=>[span(it)+'',it.id])],p?.id||'')}</div>
      <nav aria-label="风险延伸阅读">${all?'':link('risk','清除筛选')}${link('risk/cve','CVE 索引')}${link('signals','报告数据')}<a class="arrow-link" href="${readBase}risks.html">连读手册${art()}</a></nav>
      <nav class="risk-types" aria-label="证据类型">${join([{id:'',name:'全部证据'},...evidence],opt=>{
        const n=opt.id?selected.filter(r=>r.evidence===opt.id).length:selected.length;
        return `<a href="#${riskPath(id,opt.id,p?.id)}" ${(k?.id||'')===opt.id?'aria-current="true"':''} title="${opt.note||'查看全部证据'}">${opt.id?riskMark(opt.id):''}${opt.name}<small>${n}</small></a>`;
      })}</nav></div>`;
    let detail='';
    if(t)detail=`<section class="risk-focus" ${tone(t)}><div><h2>变化在哪里</h2><p>${t.intro}</p>
      <div class="row-links">${t.id==='agent'?link('tour/voice','从语音技能到工具'):''}${link('compare/'+t.compare,'概念对照')}${link('case/'+t.practice,'试做案例')}</div></div>
      <div><h2>怎样核实</h2><p>${t.verify}</p>
      <div class="row-links">${join(t.controls,key=>`<a href="#node/${key}">${node(key).title}</a>`)}</div></div></section>`;
    if(id==='cve' && list.length){
      const codes=[...new Set(list.map(r=>r.cve))];
      detail=`<nav class="code-list" aria-label="所选范围内的漏洞编号">${join(codes,code=>`<a class="cve" href="#risk/${code.toLowerCase()}">${code}</a>`)}</nav>`;
    }
    const leadIn=`<div class="result-label risk-total"><b>${list.length} 条记录${k?' · '+k.name:''}</b>
      ${link('tour/breach','从漏洞到攻击')}${link('tour/poison','投毒发生在哪一层')}</div>`;
    const rows=group=>join(group,r=>{
      const e=node(r.node), heading=cve?'h2':'h3';
      return `<article class="risk-item" data-node="${r.node}" ${tone(e)}><time datetime="${e.date}">${stamp(e)}${dateNote(e)}</time>
        <div>${riskMeta(r)}<${heading}>${link('node/'+r.node,e.title)}</${heading}><p>${r.change}</p>
        ${cve?`<p class="risk-limit">${e.limit}</p>`:''}
        <div class="refs-inline">${join(e.refs,refChip)}</div></div></article>`;
    });
    const sections=cve ? rows(list) : join(p?[p]:eras,era=>{
      const group=list.filter(r=>inPeriod(node(r.node),era));
      if(!group.length)return '';
      const label=span(era), turn=t?t.turns[era.id]:era;
      return `<section class="risk-period"><header><a href="#${riskPath(id,k?.id,era.id)}"><time>${label}</time>${art()}</a>
        <h2>${turn.title}</h2>${id||k||!p?`<p>${turn.text}</p>`:''}</header>
        <div>${rows(group)}</div></section>`;
    });
    return head+toolbar+(all?riskChart():detail)+
      (cve?'':`<p class="risk-note">${k && id ? k.note : db.risks.scope}</p>`)+leadIn+
      (sections||`<div class="notice">所选范围没有收录这类证据。未收录不代表从未发生。 ${link(riskPath(id),'查看该类全部时期和证据')}</div>`)+
      `<div class="next-page">${link(all?'home':'risk',all?'回到全景':'全部风险')}${link('incidents','按受影响环节读事件档案')}</div>`;
  }

  const groups = [...new Set(incidents.map(x=>x.group))];
  function incidentView([id]) {
    const group = groups[Number(id)-1];
    const items = incidents.filter(x=>!group || group===x.group).sort((x,y)=>byDate(node(x.node),node(y.node)));
    currentList = items.map(i=>i.node);
    return pageHead('事件档案','按受影响环节查看 '+incidents.length+' 条档案。日期旁标明了时间依据，修复发布、事件发生和对外通报可能相隔数月。',link('risk','按风险类型读'))+
      `<div class="controls"><div class="filters" role="group" aria-label="按受影响环节筛选">${join(['全部类型',...groups],(label,i)=>`
        <a href="#incidents${i?'/'+i:''}" ${(group||'全部类型')===label?'aria-current="true"':''}>${label} ${i?incidents.filter(x=>x.group===label).length:incidents.length}</a>`)}</div></div>
        <div class="files">${join(items,i=>{
          const e=node(i.node);
          return `<article class="incident" ${tone(e)}><div><time datetime="${e.date}">${stamp(e)}${dateNote(e)}</time><span>${i.group}</span></div>
            <div>${riskMeta(riskIndex.get(e.id))}<h2>${link('node/'+e.id,e.title)}</h2><p>${e.story}</p><div class="refs-inline">${join(e.refs,refChip)}</div></div>
            <div><h3>${i.question}</h3><p>${i.evidence}</p><div class="row-links">${link('node/'+i.other,'对读另一事件')}${link('case/'+i.case,'试做案例')}</div></div>
          </article>`;
        })}</div>`;
  }

  function collection(title, sub, type, list, fn) {
    return pageHead(title,sub)+`<div class="collection">${join(list,(v,i)=>{
      const b = v.book || node(v.steps[0].node).book;
      return `<a href="#${type}/${v.id}" data-book="${b}">
        <div class="meta"><i>${num(i+1)}</i>${v.tag}${art()}</div><h2>${v.title}</h2><p>${fn(v)}</p></a>`;
    })}</div>`;
  }
  function continueTo(route,items,v) {
    const next = items[(items.indexOf(v)+1)%items.length];
    return `<div class="next-page">${link(route,'全部'+labels[route])}${link(route+'/'+next.id,'下一篇 · '+next.tag)}</div>`;
  }
  function tourView([id]) {
    const t = byId(tours,id);
    if(!t) return collection('阅读路线','从一个问题出发，串起不同年代的选择。每一站都可以打开原始资料。','tour',tours,v=>v.intro);
    currentList = t.steps.map(s=>s.node);
    return `<div class="layout">${series('tour',tours,t.id,'阅读路线')}<article>
      ${articleHeader('<a href="#tour">阅读路线</a><span>/</span>'+t.steps.length+' 站',t.title,t.intro)}
      <ol class="stops">${join(t.steps,(s,i)=>{
        const e=node(s.node);
        return `<li ${tone(e)}><a href="#node/${e.id}"><i>${num(i+1)}</i><div><h2>${s.title}</h2>
          <p>${s.text}</p><span><time>${stamp(e)}</time>${e.title}${art()}</span></div></a></li>`;
      })}</ol>
      <div class="follow"><small>动手核验</small>${link('case/'+t.case,byId(cases,t.case).title)}</div>
      ${continueTo('tour',tours,t)}</article></div>`;
  }
  function compareView([id]) {
    const v = byId(comparisons,id);
    if(!v) return collection('概念对照','把相近的术语放在同一张表里。从对象、证据和适用范围看区别。','compare',comparisons,v=>v.intro);
    currentList = v.rows.map(r=>r.node);
    return `<div class="layout">${series('compare',comparisons,v.id,'概念对照')}<article ${tone(v)}>
      ${articleHeader('<a href="#compare">概念对照</a><span>/</span>'+v.tag,v.title,v.intro)}
      <table class="contrast"><thead><tr>${join(v.cols,n=>`<th scope="col">${n}</th>`)}</tr></thead>
        <tbody>${join(v.rows,r=>`<tr><th scope="row">${link('node/'+r.node,r.cells[0])}</th>
          ${join(r.cells.slice(1),(text,i)=>`<td data-label="${v.cols[i+1]}">${text}</td>`)}</tr>`)}</tbody></table>
      <div class="note-box"><b>使用边界</b><p>${v.lesson}</p></div>
      ${sectionHead('回到历史','')}${quickNodes(currentList)}${continueTo('compare',comparisons,v)}</article></div>`;
  }

  // In a teaching case, 0 = satisfied, 1 = missing evidence, 2 = conflict.
  // Every check is mandatory. A conflict takes precedence over an unknown.
  function verdict(c, code) {
    const status = Math.max(...code.split('').map(Number));
    const classes = ['pass','unknown','conflict'];
    const marks = ['通过','待核','冲突'];
    const count = [...code].filter(x=>x==='0').length;
    return `<div class="verdict ${classes[status]}" data-result="${status}">
      <div class="small-row"><h2>${c.labels[status]}</h2><b>${count} / 3 项满足</b></div>
      ${join(c.checks,(row,i)=>`<p><span class="${classes[code[i]]}">${marks[code[i]]}</span><strong>${row.name}</strong>　${row.options[code[i]].reason}</p>`)}
      <small>三项都满足才通过。任一项冲突即暂停采纳，其余情况保留待核。</small></div>`;
  }
  function caseView([id,state]) {
    const c=byId(cases,id);
    if(!c)return collection('交互案例',cases.length+' 个虚构场景。更换证据，观察哪些判断会随之改变。所有计算在本页完成，不会连接服务或发起真实操作。','case',cases,c=>c.context);
    const code=/^[0-2]{3}$/.test(state)?state:c.initial;
    currentList=c.nodes;
    return `<div class="layout">${series('case',cases,c.id,'交互案例')}<article ${tone(c)}>
      ${articleHeader('<a href="#case">交互案例</a><span>/</span>'+c.tag+' · 教学情境',c.title,c.context)}
      <div class="rule"><b>本题约定</b><p>${c.rule}</p></div>
      <div class="experiment" data-case="${c.id}">
        <div class="small-row exp-head"><h2>选择手头的证据</h2><div class="row-links">
          <button data-action="pass-case">补全三项</button><button data-action="reset-case">恢复初始</button></div></div>
        <div class="checklist">${join(c.checks,(ch,i)=>`<fieldset><legend><i>${num(i+1)}</i>${c.flow[i]}</legend>
          ${join(ch.options,(opt,j)=>`<label><input type="radio" name="step-${i}" value="${j}" ${Number(code[i])===j?'checked':''}><span>${opt.label}</span></label>`)}
        </fieldset>`)}</div>
        <div id="outcome" aria-live="polite" aria-atomic="true">${verdict(c,code)}</div>
      </div>
      <div class="note-box"><b>再想一步</b><p>${c.lesson}</p></div>
      ${sectionHead('回到历史','')}${quickNodes(c.nodes)}
      ${continueTo('case',cases,c)}</article></div>`;
  }
  function reviseCase(preset) {
    const panel=$('.experiment');
    const c=byId(cases,panel.dataset.case);
    const code=preset || $$('input:checked',panel).map(e=>e.value).join('');
    [...code].forEach((n,i)=>{ $(`input[name="step-${i}"][value="${n}"]`,panel).checked=true; });
    $('#outcome').innerHTML=verdict(c,code);
    updateRoute('case/'+c.id+(code===c.initial?'':'/'+code));
  }

  function refChip(key) {
    const s=sourcesById.get(key);
    return `<a href="#sources/${s.id}" title="${esc(s.title)}">[${s.no}] ${esc(s.org)}</a>`;
  }
  function refBlock(s,reverse=false) {
    return `<div class="source" data-ref="${s.id}"><a class="source-no" href="#sources/${s.id}">#${s.no}</a><div>
      <b>${esc(s.org)}</b>${outside(s.url,s.title)}
      ${reverse?`<div class="mentions">${join(s.nodes,id=>`<a href="#node/${id}">${node(id).title}</a>`)}</div>`
      :`<a class="ref-use" href="#sources/${s.id}">${s.nodes.length} 处引用</a>`}</div></div>`;
  }
  function sourceView([id]) {
    const selected = sourcesById.get(id) || sources.find(s=>s.no===id);
    if(selected) {
      const s=selected;
      currentList=s.nodes;
      const i=sources.indexOf(s);
      const head=articleHeader('<a href="#sources">资料索引</a><span>/</span>#'+s.no,esc(s.title),esc(s.org));
      pageTitle=s.title;
      return `<article class="narrow">${head}<p class="source-url">${outside(s.url,s.url)}</p>
        ${sectionHead('图谱引用','共 '+s.nodes.length+' 处')}${timelineRows(s.nodes.map(node))}
        <div class="next-page">${link('sources','全部资料')}${link('sources/'+sources[(i+1)%sources.length].id,'下一份资料')}</div></article>`;
    }
    return pageHead('资料索引',`收录 ${sources.length} 份公开材料，按首次编入图谱的编号排列。点标题访问原文，点下方篇名反查引用。`)+
      `<div class="source-filter"><label>${art('glass')}<input type="search" placeholder="查标题、机构、节点或编号" aria-label="筛选资料" id="ref-search"></label>
      <select id="ref-book" aria-label="资料领域"><option value="">全部领域</option>${join(books,b=>`<option value="${b.id}">${b.name}</option>`)}</select>
      <span id="ref-count" role="status">${sources.length} 份</span></div><div id="bibliography">${join(sources,s=>refBlock(s,true))}</div>`;
  }
  // Keep filtering live, but coalesce keystrokes before writing the address.
  // WebKit can stop accepting both replaceState and pushState after a burst.
  let refTimer, pendingRef='', lastRefInput=-Infinity;
  function flushRefFilter() {
    if(!pendingRef)return;
    clearTimeout(refTimer);
    updateRoute(pendingRef);
    pendingRef='';
  }
  function filterRefs(event) {
    const bid=$('#ref-book').value, q=$('#ref-search').value.trim();
    const found=sources.filter(s=>(!bid||s.nodes.some(id=>node(id).book===bid))&&match(s.text,q,s.no));
    $('#ref-count').textContent=found.length+' 份';
    $('#bibliography').innerHTML=join(found,s=>refBlock(s,true))||'<p class="notice">未找到符合条件的资料。可以去掉领域限制或缩短关键词。</p>';
    if (event) {
      const params=new URLSearchParams();
      if(bid)params.set('book',bid);
      if(q)params.set('q',q);
      pendingRef='sources'+(params.toString()?'?'+params:'');
      clearTimeout(refTimer);
      const now=performance.now();
      if(event.type==='input' && now-lastRefInput<450)refTimer=setTimeout(flushRefFilter,450);
      else flushRefFilter();
      lastRefInput=event.type==='input'?now:-Infinity;
    }
  }
  function about() {
    return `<article class="narrow about">${articleHeader('关于本册','编选说明','软件从作者手中到用户面前，每一次交接增加了什么依赖，又留下了什么可以复核的证据？')}
      <h2>范围与时间</h2><p>本册是“人工智能书房”的第四册。材料选至 ${stamp(db)}，用 ${events.length} 个节点回看开源软件、构建交付、开放模型与 Agent 供应链。1955 年指 SHARE 用户组织的起点，早期协作归入前史。此后才有“开源”命名。</p>
      <p>时间以文献首次提交、版本、发布公告、事件披露或具体政策节点为锚。年份和月份没有补造日号，同年不同精度的排序仅用于阅读。规范页面和项目文档可能继续更新，正文会区分历史版本和解释机制所用的材料。</p>
      <h2>如何读图</h2><p>每个节点有一个主要归属。年表数字表示收录篇数，筛选结果为零只表示本册没有符合这些条件的条目。专题内的圆点按该主题起止年展开，同一年可有多篇。两条线并排或前后出现，不能据此推断因果或直接继承。</p>
      <p>Agent 一栏也收录早期的任务分配、移动程序和语音助手。以 2018–2019 年为例，当时已有人研究第三方技能的选择与身份。这里按委托问题归类，不把它们算作大模型产品或已发生的入侵。</p>
      <div class="row-links">${link('time/inventory/agents','2018–2019 年 Agent 前史')}${link('tour/voice','从语音技能到工具')}${outside('https://github.com/binary-1024/supply-chain-evolution/blob/main/COVERAGE.md','收录核查表')}</div>
      <h2>风险演进的选材</h2><p>${db.risks.scope} 风险视图按变化发生的位置和机制组织，事件档案按受影响环节组织。年代分段用于对读，起始年不代表首例。</p>
      <p>攻击事件也收录共用组件遭到利用的前史，以及上游受损但尚未发现下游文件遭篡改的调查。核实一次完整的供应链攻击，还需逐段追踪受损交付物和下游采用记录。样本观测侧重研究者取得的具体文件或技能。阅读研究时，请区分威胁分析和实验结果。</p>
      ${join(evidence,k=>`<p><b>${k.name}</b>　${k.note}</p>`)}<div class="row-links">${link('risk','风险演进')}${link('signals','四组报告数据')}</div>
      <h2>资料与判断</h2><p>每篇分列历史记录、教学举例和证据边界。资料包括原始论文、项目文档、规范、官方通报与当事者回忆。平台自述的范围按原文归属，不把“尚未发现”改写成对全部资产的担保。政策节点用于理解历史，实际适用性请依现行文本与具体角色判断。</p>
      <p>所有交互案例都是编写的例题。三项条件由本题给定，结果只对这些条件负责。网页在本地计算，未向第三方发送查询或执行操作。外部资料、其他书册和勘误页面需要联网。</p>
      <h2>查找与引用</h2><p>按 / 或 Ctrl / ⌘ + K 搜索关键词、缩写、年份或 # 编号。篇目窗口可用左右键翻页，按 Esc 返回。复制链接会保留当前筛选或案例条件。资料页的篇名可反查对应节点。</p>
      <div class="row-links">${link('sources','资料索引')}${outside('https://github.com/binary-1024/supply-chain-evolution/issues/new','提交勘误')}${outside('https://binary-1024.github.io/','回到书房')}</div></article>`;
  }

  function plain(text) {
    return String(text).normalize('NFKC').toLowerCase().replace(/[\s_\-\u2010-\u2015·.\/]+/g,'');
  }
  function match(text,q,no) {
    if(!q)return true;
    const key=plain(q);
    if(/^#\d+$/.test(key))return Boolean(no) && Number(key.slice(1))===Number(no);
    return !!key && q.split(/\s+/).every(part=>text.includes(plain(part)));
  }
  const catalogue=[];
  function record(url,title,detail,terms,cat,categoryNo='') {
    catalogue.push({url,title,detail,cat,categoryNo,name:plain(title),text:plain([title,detail,terms].join(' '))});
  }
  record('history','年代导读','从 1955 到 2026 的十一段历史','历史 演进 时期','年表');
  periods.forEach(p=>record('time/'+p.id,p.name,span(p)+' · '+p.question,p.intro,'时期'));
  topics.forEach(t=>record('topic/'+t.id,t.title,t.question,t.intro,'专题'));
  tours.forEach(t=>record('tour/'+t.id,t.title,t.tag,t.intro,'路线'));
  cases.forEach(c=>record('case/'+c.id,c.title,c.tag,c.context,'案例'));
  comparisons.forEach(c=>record('compare/'+c.id,c.title,c.tag,c.rows.map(r=>r.cells[0]).join(' '),'对照'));
  record('risk','风险演进','按时期、风险和证据类型筛选','风向 风险趋势 漏洞 攻击 事件 开源投毒 大模型投毒','风险');
  record('risk/cve','CVE 编号索引','按编号对读公告、事件与恶意改动','漏洞索引','风险');
  cves.forEach(code=>{
    const items=records.filter(r=>r.cve===code);
    record('risk/'+code.toLowerCase(),code,items.map(r=>node(r.node).title).join(' · '),'','编号');
  });
  record('signals','四组报告数据','攻击、依赖包、恶意包和技能样本','数量 统计 风向 态势','风险');
  tracks.forEach(t=>record('risk/'+t.id,t.name,t.question,t.terms+' '+t.intro,'风险'));
  evidence.forEach(k=>record('risk/all/'+k.id,k.name,k.note,'风险 事件','证据'));
  // Make the same dated readings discoverable by name, including “Agent 18-19”.
  periods.forEach(p=>books.forEach(b=>{
    const entries=chronicle(p).filter(e=>e.book===b.id);
    if(!entries.length)return;
    const years=[...new Set(entries.map(year))].join(' ');
    const short=p.first===p.last?'':num(p.first%100)+'–'+num(p.last%100);
    record('time/'+p.id+'/'+b.id,b.name+' · '+span(p),p.name+' · '+entries.length+' 个节点',
      [years,short,b.name+short].join(' '),'年表');
  }));
  events.forEach(e=>{
    const r=riskIndex.get(e.id);
    const extra=r?[proof(r).name,r.dateLabel,r.change,...r.tracks.map(k=>track(k).name)].join(' '):'';
    record('node/'+e.id,e.title,stamp(e)+' · '+topic(e.topic).title+(r?' · '+proof(r).name:'')+(r?.cve?' · '+r.cve:''),
      [e.id,e.date,book(e.book).name,e.terms.join(' '),e.question,e.story,e.example,e.limit,e.kind,extra].join(' '),e.kind);
  });
  sources.forEach(s=>{
    const more=s.nodes.map(id=>node(id).title+' '+node(id).terms.join(' ')).join(' ');
    s.text=plain([s.org,s.title,s.no,more].join(' '));
    record('sources/'+s.id,s.title,'#'+s.no+' · '+s.org,more,'资料',s.no);
  });
  function showMatches(all=false) {
    const q=$('#query').value.trim();
    const hits=$('#matches'), info=$('#found');
    searchCursor=-1;
    $('#selection-status').textContent='';
    if(!q) {
      info.textContent='常用检索';
      hits.innerHTML=`<div class="suggestions">${join(['开源软件投毒','大模型投毒','攻击事件','CVE','XZ','SBOM','MCP','DeepSeek','技能','#025'],v=>
        `<button data-search="${v}">${v}</button>`)}</div>
        <p class="find-tip">用空格组合关键词。输入 # 和编号直达资料。</p>`;
      return;
    }
    const key=plain(q);
    const rank=x=>{
      if(x.name===key || (x.url.startsWith('node/') && plain(x.url.slice(5))===key))return -2;
      if(x.name.includes(key))return x.cat==='风险' ? -1 : 0;
      if(plain(x.detail).includes(key))return 1;
      return x.cat==='资料' ? 3 : 2;
    };
    const list=catalogue.filter(i=>match(i.text,q,i.categoryNo)).sort((x,y)=>rank(x)-rank(y));
    const limit=all?list.length:40;
    info.textContent=list.length?`找到 ${list.length} 项 · ↑ ↓ 选择，回车打开`:'没有匹配项，可试试较短的词或英文缩写。';
    hits.innerHTML=join(list.slice(0,limit),x=>`<a href="#${x.url}"><span>${x.cat}</span><div><b>${esc(x.title)}</b><small>${esc(x.detail)}</small></div>${art()}</a>`)+
      (list.length>limit?'<button class="more-results" data-action="more">显示全部结果</button>':'');
    hits.scrollTop=0;
  }
  function searchOpen() {
    if (search.open) return;
    searchOrigin=document.activeElement;
    $('#query').value='';
    showMatches();
    search.showModal();
    $('#query').focus({preventScroll:true});
  }
  function searchKey(e) {
    if(!search.open || e.isComposing) return;
    if(e.key==='Escape') {
      e.preventDefault();
      search.close();
      return;
    }
    const links=$$('#matches a');
    if (!links.length) return;
    if(e.key==='Enter' && e.target===$('#query')) {
      e.preventDefault();
      links[Math.max(0,searchCursor)].click();
    }
    if(['ArrowUp','ArrowDown'].includes(e.key) && e.target===$('#query')) {
      e.preventDefault();
      if(links[searchCursor])links[searchCursor].removeAttribute('data-active');
      searchCursor = e.key==='ArrowUp'?(searchCursor<=0?links.length-1:searchCursor-1):(searchCursor+1)%links.length;
      const picked=links[searchCursor];
      picked.dataset.active='true';
      $('#selection-status').textContent=`第 ${searchCursor+1} 项，${$('b',picked).textContent}，${$('small',picked).textContent}`;
      picked.scrollIntoView({block:'nearest'});
    }
  }
  function neighbours(e) {
    const context=currentList.includes(e.id) ? currentList : topic(e.topic).events.map(n=>n.id);
    const i=context.indexOf(e.id);
    return { i,prev:context[i-1],next:context[i+1],total:context.length };
  }
  function turnButton(id, arrow, label) {
    return `<button class="square" data-turn="${id||''}" ${id?'':'disabled'} aria-label="${label}">${art('arrow',arrow)}</button>`;
  }
  function readNode(e) {
    const {i,prev,next,total}=neighbours(e);
    const incident=incidents.find(x=>x.node===e.id);
    const risk=riskIndex.get(e.id);
    const companionLinks=companions.flatMap(b=>b.links.filter(x=>x.node===e.id)
      .map(x=>outside(b.url+'#node/'+x.target,b.title+' · '+x.name)));
    const connections=[
      ...tours.filter(t=>t.steps.some(s=>s.node===e.id)).map(t=>['tour/'+t.id,'路线',t.title]),
      ...comparisons.filter(t=>t.rows.some(s=>s.node===e.id)).map(t=>['compare/'+t.id,'对照',t.title]),
      ...cases.filter(t=>t.nodes.includes(e.id)).map(t=>['case/'+t.id,'案例',t.title])
    ];
    activeNode=e;
    document.title=e.title+' · '+baseTitle;
    const panel=$('#paper');
    panel.dataset.book=e.book;
    panel.innerHTML=`<div class="dialog-top">
        ${turnButton(prev,'back','上一篇')}${turnButton(next,'','下一篇')}<span class="position">${i+1} / ${total}</span>
        ${$('.tools .library-home').outerHTML}${copyButton()}<button class="square" data-action="close" aria-label="关闭篇目">${art('close')}</button></div>
      <article class="node-text">
      <div class="node-meta"><a href="#time/${e.period}"><time datetime="${e.date}">${stamp(e)}</time></a>${dateNote(e)}<i></i><a href="#topic/${e.topic}">${topic(e.topic).title}</a><i></i>${e.kind}</div>
      <h2 id="node-title" tabindex="-1">${e.title}</h2>
      ${risk?riskMeta(risk):''}<p class="node-question">${e.question}</p>
      <p>${e.story}</p><h3>举个例子</h3><p>${e.example}</p>
      <div class="note-box"><b>证据边界</b><p>${e.limit}</p></div>
      ${incident?`<div class="paired"><b>事件对读</b><p>${incident.relation}</p>${link('node/'+incident.other,node(incident.other).title)}</div>`:''}
      <h3>公开资料</h3><div class="source-list">${join(e.refs,k=>refBlock(sourcesById.get(k)))}</div>
      ${connections.length?`<h3>延伸阅读</h3>${join(connections,([path,kind,text])=>
        `<a class="more-row" href="#${path}"><small>${kind}</small>${text}${art()}</a>`)}`:''}
      ${companionLinks.length?`<h3>跨册对读</h3><div class="cross-links">${companionLinks.join('')}</div>`:''}
      <div class="node-end">${link('topic/'+e.topic,'回到专题')}<a class="arrow-link" href="${readBase}${e.topic}.html#node-${e.id}">在手册中读${art('external')}</a></div>
      </article>`;
    if(!reader.open) reader.showModal();
    reader.scrollTop=0;
    $('#node-title').focus({preventScroll:true});
  }
  function closeNode() {
    if(!activeNode) return;
    if(history.state?.modal) history.back();
    else go('topic/'+activeNode.topic, true);
  }
  function closeOther() {
    if(search.open)search.close();
    if(downloads.open)downloads.close();
  }

  // Hash routes are stable, shareable and independent of the Pages subdirectory.
  // An invalid filter must never silently widen the set of historical records.
  function validSelection(type, args, query) {
    const [id,second,third]=args;
    const optional=(value,accept)=>value===undefined || value==='all' || !!accept(value);
    if(args.some(v=>!v))return false;
    if(type==='time')return args.length<=3 && optional(id,period) && optional(second,book) &&
      optional(third,v=>kindIds.includes(v));
    if(type==='risk')return args.length<=3 && optional(id?.toLowerCase(),v=>
      track(v) || v==='cve' || cves.includes(v.toUpperCase())) &&
      optional(second,v=>byId(evidence,v)) && optional(third,v=>byId(eras,v));
    if(type==='parallel')return args.length<=2 && (!id || !!topic(id)) &&
      (!second || (!!topic(second) && second!==id));
    if(type==='case')return args.length<=2 && (!id || !!byId(cases,id)) &&
      (!second || /^[0-2]{3}$/.test(second));
    if(type==='sources'){
      const area=new URLSearchParams(query).get('book');
      return args.length<=1 && (!area || !!book(area)) && (!id || sourcesById.has(id) || sources.some(s=>s.no===id));
    }
    if(type==='topic' || type==='book')return args.length===1 && !!(type==='topic'?topic(id):book(id));
    if(!args.length)return true;
    if(args.length>1)return false;
    if(type==='incidents')return groups.some((_,i)=>id===String(i+1));
    if(type==='tour' || type==='compare')return !!byId(type==='tour'?tours:comparisons,id);
    return false;
  }
  function renderView(route) {
    const [path,query]=route.split('?');
    const [type,...args]=path.split('/');
    const here=type==='topic'||type==='book'?'topics':type==='history'?'time':type==='signals'?'risk':type;
    activePage=here;
    currentList=[];
    pageTitle='';
    $$('#tabs a').forEach(a=>{
      if(a.getAttribute('href')==='#'+here)a.setAttribute('aria-current','page');
      else a.removeAttribute('aria-current');
    });
    const pages={home,topics:topicsView,time:timeView,parallel:parallelView,risk:riskView,signals:riskSignals,incidents:incidentView,case:caseView,
      tour:tourView,compare:compareView,sources:sourceView,about,companions:companionView,history:eraView,
      book:()=>bookView(book(args[0])), topic:()=>topicView(topic(args[0]))};
    const valid=Object.hasOwn(pages,type) && validSelection(type,args,query);
    $('#hero').hidden=here!=='home' || !valid;
    if(!valid) {
      pageTitle='找不到此页';
      const reset=Object.hasOwn(labels,here) && here!=='home' ? link(here,'打开'+labels[here]) : '';
      view.innerHTML=`<div class="fallback"><h1>找不到这一页</h1><p>请检查链接中的编号或筛选条件，也可以搜索篇名、年份或资料编号。</p><div class="row-links">${reset}${link('home','回到全景')}</div></div>`;
    } else {
      view.innerHTML=pages[type](args);
    }
    view.dataset.route=route;
    document.title=pageTitle?pageTitle+' · '+baseTitle:baseTitle;
    if(type==='sources' && $('#ref-search')) {
      const params=new URLSearchParams(query);
      $('#ref-search').value=params.get('q') || '';
      $('#ref-book').value=book(params.get('book'))?.id || '';
      if(query)filterRefs();
      $('#ref-search').addEventListener('input',filterRefs);
      $('#ref-search').addEventListener('change',flushRefFilter);
      $('#ref-book').addEventListener('change',filterRefs);
    }
  }
  function updateRoute(path) {
    if(location.hash!=='#'+path)history.replaceState(history.state,'','#'+path);
    view.dataset.route=path;
  }
  function route() {
    // A browser back/forward action supersedes an unfinished edit.
    clearTimeout(refTimer);
    pendingRef='';
    lastRefInput=-Infinity;
    const current=location.hash.slice(1)||'home';
    const [type,id]=current.split('?')[0].split('/');
    closeOther();
    menu(false);
    if(type==='node' && node(id) && current.split('?')[0]==='node/'+id) {
      const parent=history.state?.parent || 'topic/'+node(id).topic;
      if(view.dataset.route!==parent) {
        renderView(parent);
        window.scrollTo(0, Number(history.state?.scroll)||0);
      }
      readNode(node(id));
      return;
    }
    const wasOpen=reader.open;
    if(wasOpen) {
      reader.close();
      activeNode=null;
    }
    if(view.dataset.route===current && wasOpen) {
      document.title=pageTitle?pageTitle+' · '+baseTitle:baseTitle;
      // Going back via a source page may have rebuilt the entire underlying list.
      const href=originFocus?.getAttribute('href');
      const target=originFocus?.isConnected ? originFocus :
        href && $$('a[href]',view).find(a=>a.getAttribute('href')===href);
      (target||view).focus({preventScroll:true});
      return;
    }
    renderView(current);
    window.scrollTo(0,Number(history.state?.scroll)||0);
    if(location.hash) view.focus({preventScroll:true});
  }
  function go(path,replace=false,trigger=document.activeElement) {
    flushRefFilter();
    const isNode=path.startsWith('node/');
    if(!reader.open && isNode) originFocus=search.open?searchOrigin:trigger;
    // WebKit limits history writes in a short interval. Save only changed positions.
    if(!reader.open && !replace && location.hash!=='#'+path && scrollY!==(history.state?.scroll||0))
      history.replaceState({scroll:scrollY},'');
    if(reader.open && isNode) {
      history.replaceState(history.state,'','#'+path);
    } else if(replace || location.hash==='#'+path) {
      history.replaceState({},'','#'+path);
    } else {
      history.pushState(isNode?{modal:true,parent:view.dataset.route,scroll:scrollY}:{},'','#'+path);
    }
    route();
  }
  function menu(on) {
    $('#tabs').classList.toggle('open',on);
    $('.mobile-menu').setAttribute('aria-expanded',String(on));
    $('.mobile-menu use').setAttribute('href',on?'#close':'#menu');
    if(on)$('#tabs a').focus({preventScroll:true});
  }
  document.addEventListener('focusin',e=>{
    if($('#tabs').classList.contains('open') && !e.target.closest('#tabs,.mobile-menu'))menu(false);
  });
  function toast(text) {
    const target=$('#toast');
    const parent=$('dialog[open]')||document.body;
    parent.append(target);
    target.textContent=text;
    clearTimeout(toastTimer);
    toastTimer=setTimeout(()=>{target.textContent='';},2200);
  }
  async function copyLink() {
    flushRefFilter();
    const url=db.url+(location.hash||'#home');
    try {
      await navigator.clipboard.writeText(url);
      toast('已复制本页链接');
    } catch {
      const tmp=document.createElement('textarea');
      tmp.value=url;
      tmp.className='temp-text';
      ($('dialog[open]')||document.body).append(tmp);
      tmp.select();
      const done=document.execCommand('copy');
      tmp.remove();
      if(done)toast('已复制本页链接');
      else window.prompt('复制此链接',url);
    }
  }
  document.addEventListener('click',e=>{
    const a=e.target.closest('a[href]');
    const path=a?.getAttribute('href');
    if(path?.startsWith('#')&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey) {
      e.preventDefault();
      if(path==='#view') {
        view.focus();
        view.scrollIntoView();
      } else go(path.slice(1),false,a);
      return;
    }
    const btn=e.target.closest('button');
    if(!e.target.closest('.mast'))menu(false);
    if(!btn)return;
    if(btn.dataset.search) {
      $('#query').value=btn.dataset.search;
      showMatches();
      $('#query').focus();
      return;
    }
    if(btn.dataset.turn) {
      go('node/'+btn.dataset.turn);
      return;
    }
    switch(btn.dataset.action) {
      case 'top': window.scrollTo(0,0);$('.brand').focus({preventScroll:true});break;
      case 'menu': menu(!$('#tabs').classList.contains('open'));break;
      case 'search': menu(false);searchOpen();break;
      case 'downloads': menu(false);downloads.showModal();break;
      case 'more': showMatches(true);break;
      case 'copy': copyLink();break;
      case 'close':
        if(btn.closest('dialog')===reader)closeNode();
        else btn.closest('dialog').close();
        break;
      case 'fold':
        btn.setAttribute('aria-expanded',String(btn.getAttribute('aria-expanded')!=='true'));
        break;
      case 'pass-case': reviseCase('000');break;
      case 'reset-case': reviseCase(byId(cases,$('.experiment').dataset.case).initial);break;
    }
  });
  document.addEventListener('change',e=>{
    const el=e.target;
    if(el.id==='kind')go(el.value.slice(1));
    else if(el.id==='risk-track'||el.id==='risk-era') {
      const kind=view.dataset.route.split('/')[2];
      const path=riskPath($('#risk-track').value,byId(evidence,kind)?.id,$('#risk-era').value);
      go(path);
    } else if(el.id==='line-0'||el.id==='line-1') {
      go('parallel/'+$('#line-0').value+'/'+$('#line-1').value);
    } else {
      if(el.closest('.experiment')&&el.matches('input'))reviseCase();
      return;
    }
    // Re-rendering replaces the select. Keep keyboard users on the same control.
    $('#'+el.id).focus();
  });
  document.addEventListener('keydown',e=>{
    if(e.isComposing)return;
    if(e.key==='Escape' && $('#tabs').classList.contains('open')) {
      menu(false);
      $('.mobile-menu').focus();
      return;
    }
    if(search.open) { searchKey(e); return; }
    if(downloads.open)return;
    if((e.key==='/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.matches('input,textarea,select')) ||
      (e.key.toLowerCase()==='k' && (e.ctrlKey||e.metaKey))) {
      e.preventDefault();searchOpen();return;
    }
    if(activeNode && !e.metaKey && !e.ctrlKey && !e.altKey && ['ArrowLeft','ArrowRight'].includes(e.key)) {
      const {prev,next}=neighbours(activeNode);
      const target=e.key==='ArrowLeft'?prev:next;
      if(target){ e.preventDefault();go('node/'+target); }
    }
  });
  $('.find').addEventListener('submit',e=>e.preventDefault());
  $('#query').addEventListener('input',()=>showMatches());
  reader.addEventListener('cancel',e=>{e.preventDefault();closeNode();});
  for(const d of [reader,search,downloads]) {
    d.addEventListener('click',e=>{
      if(e.target!==d)return;
      const r=d.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom) {
        if(d===reader) closeNode(); else d.close();
      }
    });
  }
  // popstate covers browser history and manually edited fragments.
  history.scrollRestoration='manual';
  window.addEventListener('popstate',route);
  if(!/Mac|iPhone|iPad/.test(navigator.platform))$('.search-btn kbd').textContent='Ctrl K';
  route();
})();
