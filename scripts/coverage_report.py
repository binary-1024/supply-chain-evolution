"""Derive an auditable overview of historical coverage from the edition."""
from collections import Counter

from editions import Atlas, span


def report(db):
    a = Atlas(db)
    periods = db['periods']
    eras = a.risk['eras']
    lines = ['# 历史收录核查表', '',
             f"选材截至 {db['date']}。本表随图谱生成，统计 {len(a.events)} 个节点、"
             f"{len(a.refs)} 份来源和 {len(a.records)} 条去重风险记录。点击数字可回到对应筛选。", '',
             '本册选取能说明交接方式或风险变化的材料。各时期长短不同，篇数无法用来估计事件频率。'
             '早期技术按问题归入今天的领域，不据此推断当时已经有同名产品。', '']

    def link(path, label):
        return f'[{label}]({a.site}#{path})'

    def table(head, rows):
        def row(items):
            return '| ' + ' | '.join(map(str, items)) + ' |'
        lines.extend([row(head), row(['---'] * len(head))])
        for items in rows:
            assert len(items) == len(head)
            lines.append(row(items))
        lines.append('')

    def domain(e):
        return a.shelf[a.chapter[e['id']]['id']]['id']

    def counts(rows):
        width = len(rows[0])
        return f'{sum(bool(x) for row in rows for x in row)}/{len(rows)*width}'

    by_period = [a.in_period(p) for p in periods]
    books = [[sum(domain(e) == b['id'] for e in group) for b in a.books] for group in by_period]
    lines.extend(['## 年表中的四个领域', '',
                  f'有条目的组合为 **{counts(books)}**。每个节点只计入一个领域和一个时期。'
                  '每段年代导读都从当期有材料的各领域中选读。', ''])
    rows = [[link('time/'+p['id'], span(p)), *[
        link(f"time/{p['id']}/{b['id']}", n) for b, n in zip(a.books, row)], sum(row)]
        for p, row in zip(periods, books)]
    rows.append(['合计', *map(sum, zip(*books)), len(a.events)])
    table(['时期', *(b['name'] for b in a.books), '合计'], rows)

    lines.extend(['## 2018–2019 年的 Agent 供应链前史', '',
                  '语音助手可以把请求转给第三方服务。浏览器控制、对话检索、设备授权和服务描述分别说明控制权、材料来源、'
                  '授权人与服务接口。语音技能和今天分发的 Agent Skills 具有不同的执行方式。'
                  '表中两篇语音安全研究讨论委托风险，未据此认定发生过真实入侵。', ''])
    group = next(group for p, group in zip(periods, by_period) if p['id'] == 'inventory')
    rows = []
    for e in group:
        if domain(e) != 'agents':
            continue
        r = a.records.get(e['id'])
        proof = a.proofs[r['evidence']]['name'] if r else e['kind']
        refs = '、'.join(f"[{a.refs[s]['no']}]({a.refs[s]['url']})" for s in e['refs'])
        rows.append([e['date'], link('node/'+e['id'], e['title']), proof, e['question'], refs])
    table(['时间', '节点', '类型', '核查问题', '资料'], rows)
    lines.extend([link('tour/voice', '沿语音技能读到 Agent 工具')+'。'
                  +link('risk/agent/study/publish', '对应的风险分期')+
                  '还包含 2021 年的商店审核研究。年表和风险表使用不同的时间区间。', ''])

    lines.extend(['## 风险类型与时期', ''])
    groups = [[a.records[e['id']] for e in a.in_period(p) if e['id'] in a.records] for p in eras]
    matrix = [[sum(t in r['tracks'] for r in group) for group in groups] for t in a.tracks]
    lines.extend([f'有条目的组合为 **{counts(matrix)}**。同一项调查可涉及多种风险。'
                  '行内按节点计数，末行按时期去重。', ''])
    rows = [[link('risk/'+key, t['name']), *[
        link(f"risk/{key}/all/{p['id']}", n) for p, n in zip(eras, row)], sum(row)]
        for (key, t), row in zip(a.tracks.items(), matrix)]
    rows.append(['去重合计', *map(len, groups), len(a.records)])
    table(['风险线', *map(span, eras), '合计'], rows)

    lines.extend(['## 证据能说明什么', '',
                  '每条记录只计入一种主要证据。风险研究单列，其他记录可从'
                  +link('incidents', f'{len(a.incidents)} 条事件档案')+'按受影响环节核查。'
                  +link('risk/cve', f'{len(a.cves)} 个 CVE 编号')+'按编号去重，一个编号可串起多条记录。', ''])
    proofs = Counter(r['evidence'] for r in a.records.values())
    table(['主要证据', '记录数', '阅读边界'],
          [[link('risk/all/'+key, t['name']), proofs[key], t['note']] for key, t in a.proofs.items()])

    matrix = [[sum(a.chapter[e['id']] is t for e in group) for group in by_period] for t in a.topics]
    lines.extend(['## 逐条脉络复查', '',
                  f'细分到专题，有条目的组合为 **{counts(matrix)}**。'
                  '表头为时期起始年，完整区间见第一张表。0 表示未选入该专题的材料，'
                  '不能据此断言当时没有相关工作。复核时应查原始资料和相邻专题，避免为了填格重复收录。', ''])
    table(['专题', *(p['first'] for p in periods), '合计'],
          [[link('topic/'+t['id'], t['title']), *row, sum(row)] for t, row in zip(a.topics, matrix)])
    lines.extend(['## 如何复查', '',
                  '在仓库根目录运行 `python3 scripts/check.py` 核对日期、分组、来源引用与生成文件。'
                  '运行 `python3 scripts/browser.py --full` 对照每个入口、筛选结果和原始节点。'
                  '程序能发现引用缺失、分组变化和显示错误。历史取舍、材料真实性及因果解释仍需人工审阅。', ''])
    return '\n'.join(lines)
