[![软件供应链安全演进史 · 1955 至 2026 年](assets/cover.png)](https://binary-1024.github.io/supply-chain-evolution/)

# 软件供应链安全演进史

[**在线图谱**](https://binary-1024.github.io/supply-chain-evolution/)　·　[**风险演进**](https://binary-1024.github.io/supply-chain-evolution/#risk)　·　[年代导读](https://binary-1024.github.io/supply-chain-evolution/#history)　·　[研读手册](https://binary-1024.github.io/supply-chain-evolution/read/)　·　[PDF](https://binary-1024.github.io/supply-chain-evolution/output/pdf/supply-chain-atlas.pdf)　·　[离线资料包](https://binary-1024.github.io/supply-chain-evolution/downloads/supply-chain-atlas.zip)　·　[人工智能书房](https://binary-1024.github.io/library/)

一位财务同事请助手查本月差旅总额。工具目录写着“只读统计”，它就能直接查吗？

试着在[这道题](https://binary-1024.github.io/supply-chain-evolution/#case/readonly)里把权限换成“受限账号只能读本部门月报”。如果返回结果附送员工明细，为什么还要暂停？删去明细以后，再把端点换成同名的外部服务，结论又会怎样变？

在程序靠磁带流转的年代，接收者先要弄清谁能分发、哪些部分允许修改。包管理器替人选择版本以后，要继续问“实际取回了什么”。模型把数据、权重、适配器和加载代码带进交付。到了 Agent，同一份软件可以在不同人的授权下采取不同的行动。

[从一卷磁带到一次工具调用](https://binary-1024.github.io/supply-chain-evolution/#tour/first)用十二个转折串起这段历史。

## 漏洞、攻击和投毒怎样沿供应链传播？

[风险演进](https://binary-1024.github.io/supply-chain-evolution/#risk)从 1984 年的编译器研究读到 2026 年的技能目录和扫描器事件。点风险名称、时期或图中符号可以筛选，链接会保留选择。81 条记录按主要证据分为 9 条漏洞公告、34 条攻击事件、5 条样本观测、27 条研究与演示和 6 条中断复盘。一个节点可能出现在多条风险线中，总数按节点去重。

日期旁标明时间依据。例如 [XZ](https://binary-1024.github.io/supply-chain-evolution/#node/xz) 取 Red Hat 发布通告的时间，[Shai-Hulud](https://binary-1024.github.io/supply-chain-evolution/#node/shai-hulud) 取平台收到通报的时间。攻击事件包含共用组件遭利用的前史和上游失守的调查。下游受害情况需要独立证据。

| 选一条线 | 可以对读的材料 |
| --- | --- |
| [组件漏洞](https://binary-1024.github.io/supply-chain-evolution/#risk/vuln) | [CVE-2017-5638](https://binary-1024.github.io/supply-chain-evolution/#risk/cve-2017-5638) 把 3 月的 Struts 修复与 9 月 Equifax 确认的泄露联系起来。另有 [14 个 CVE 编号的索引](https://binary-1024.github.io/supply-chain-evolution/#risk/cve)。 |
| [构建与更新攻击](https://binary-1024.github.io/supply-chain-evolution/#risk/delivery) | 从 XcodeGhost 到 SolarWinds、Trivy，分别追开发工具、厂商更新与扫描器。也可[只看真实攻击](https://binary-1024.github.io/supply-chain-evolution/#risk/all/attack)。 |
| [开源软件投毒](https://binary-1024.github.io/supply-chain-evolution/#risk/oss) | 比较 event-stream 的维护权交接、node-ipc 的维护者改动、XZ 发行包和 [2025 年的连锁发布](https://binary-1024.github.io/supply-chain-evolution/#risk/oss/attack/powers)。 |
| [数据与大模型投毒](https://binary-1024.github.io/supply-chain-evolution/#risk/model) | 从分类样本、BadNets 到预训练权重、指令微调与下游适配实验。这里的研究不能证明某个在用大模型已被投毒。 |
| [托管与模型文件](https://binary-1024.github.io/supply-chain-evolution/#risk/artifact) | 对照 nullifAI 恶意文件样本、PyTorch 加载器漏洞和平台服务凭据事件。 |
| [Agent 与外部工具](https://binary-1024.github.io/supply-chain-evolution/#risk/agent) | 把[语音助手的身份研究](https://binary-1024.github.io/supply-chain-evolution/#risk/agent/study/publish)、检索、记忆和工具描述的研究，与[第三方邮件工具和技能样本](https://binary-1024.github.io/supply-chain-evolution/#risk/agent/sample)分开读。 |
| [可用性中断](https://binary-1024.github.io/supply-chain-evolution/#risk/outage) | left-pad 撤包和 Falcon 配置更新都会影响交付。仅凭影响范围不能判断恶意。 |

[四组报告数据](https://binary-1024.github.io/supply-chain-evolution/#signals)注明观察时间、样本和单位。ENISA 选取的攻击案例、Google 统计的关联包、Sonatype 识别的恶意包和 Snyk 复核的技能各有不同分母。本册收录篇数只说明选材范围，不能据此估计攻击发生率。

## 四个领域，十六条脉络

| 领域 | 节点 | 从一条线开始 |
| --- | ---: | --- |
| [开源软件](https://binary-1024.github.io/supply-chain-evolution/#book/origins) | 75 | [共享与许可](https://binary-1024.github.io/supply-chain-evolution/#topic/share)　·　[社区与维护权](https://binary-1024.github.io/supply-chain-evolution/#topic/maintain)　·　[软件包与仓库](https://binary-1024.github.io/supply-chain-evolution/#topic/registry)　·　[版本与依赖](https://binary-1024.github.io/supply-chain-evolution/#topic/resolve) |
| [构建与交付](https://binary-1024.github.io/supply-chain-evolution/#book/delivery) | 94 | [构建与证明](https://binary-1024.github.io/supply-chain-evolution/#topic/build)　·　[签名与更新](https://binary-1024.github.io/supply-chain-evolution/#topic/delivery)　·　[清单与响应](https://binary-1024.github.io/supply-chain-evolution/#topic/inventory)　·　[标准与治理](https://binary-1024.github.io/supply-chain-evolution/#topic/govern) |
| [开放模型](https://binary-1024.github.io/supply-chain-evolution/#book/models) | 79 | [数据来源](https://binary-1024.github.io/supply-chain-evolution/#topic/data)　·　[大模型开放与许可](https://binary-1024.github.io/supply-chain-evolution/#topic/models)　·　[权重与派生](https://binary-1024.github.io/supply-chain-evolution/#topic/weights)　·　[加载与验证](https://binary-1024.github.io/supply-chain-evolution/#topic/loading) |
| [Agent 供应链](https://binary-1024.github.io/supply-chain-evolution/#book/agents) | 87 | [外部信息与指令](https://binary-1024.github.io/supply-chain-evolution/#topic/context)　·　[工具与协议](https://binary-1024.github.io/supply-chain-evolution/#topic/tools)　·　[身份与授权](https://binary-1024.github.io/supply-chain-evolution/#topic/access)　·　[技能与多方协作](https://binary-1024.github.io/supply-chain-evolution/#topic/agents) |

- [演进年表](https://binary-1024.github.io/supply-chain-evolution/#time)按 11 个时期组织 335 个代表节点。点击全景中的数字，可以限定时期和领域。例如[2024 年开放模型](https://binary-1024.github.io/supply-chain-evolution/#time/boundaries/models)。
- [双线并读](https://binary-1024.github.io/supply-chain-evolution/#parallel/build/loading)把两条历史按年份对齐。试读[源码许可和模型开放](https://binary-1024.github.io/supply-chain-evolution/#parallel/share/models)，或[包仓库与技能目录](https://binary-1024.github.io/supply-chain-evolution/#parallel/registry/agents)。16 条脉络可以组成 120 对。
- [事件档案](https://binary-1024.github.io/supply-chain-evolution/#incidents)按受影响环节整理 54 条档案，逐项列出范围和复核材料。例如把 [left-pad 撤包](https://binary-1024.github.io/supply-chain-evolution/#node/left-pad)、[XZ 发行压缩包](https://binary-1024.github.io/supply-chain-evolution/#node/xz)和 [Falcon 内容配置更新](https://binary-1024.github.io/supply-chain-evolution/#node/falcon-update)放在一起看，三者影响交付的方式各不相同。
- [跨册对读](https://binary-1024.github.io/supply-chain-evolution/#companions)有 83 个入口，连接同一书房的 [AI Agent 演进树](https://binary-1024.github.io/agent-evolution/)、[人工智能演进图谱](https://binary-1024.github.io/agent-evolution/ai/)和 [Agent 评测与验证](https://binary-1024.github.io/agent-evolution/evals/)。

## 2018–2019 年，谁接到了用户的请求？

[这两年的 Agent 前史](https://binary-1024.github.io/supply-chain-evolution/#time/inventory/agents)有六篇。2018 年的 [USENIX 论文](https://binary-1024.github.io/supply-chain-evolution/#node/skill-squatting)研究语音助手是否唤起了预期技能，2019 年的 [IEEE 论文](https://binary-1024.github.io/supply-chain-evolution/#node/dangerous-skills)追问用户能否辨认当前的对话方。两项研究分别涉及服务选择与身份辨认。它们没有统计真实入侵。

另外四篇讨论[浏览器控制](https://binary-1024.github.io/supply-chain-evolution/#node/webdriver)、[外部材料进入对话](https://binary-1024.github.io/supply-chain-evolution/#node/wizard)、[跨设备授权](https://binary-1024.github.io/supply-chain-evolution/#node/device-grant)和[服务描述](https://binary-1024.github.io/supply-chain-evolution/#node/schema-dialogue)。这些是委托与工具使用的技术前史。语音助手接入的第三方服务和后来的 Agent Skills 文件包具有不同的运行方式。

[收录核查表](COVERAGE.md)按领域、时期、专题和风险类型列出数量及原文入口。它也标出未收录的专题时期，便于逐格复查。

## 沿一个问题读历史

除了 [11 条路线](https://binary-1024.github.io/supply-chain-evolution/#tour)，还有 [14 张对照表](https://binary-1024.github.io/supply-chain-evolution/#compare)和 [9 个交互案例](https://binary-1024.github.io/supply-chain-evolution/#case)。

| 想弄清的事 | 沿历史回看 | 对照或练习 |
| --- | --- | --- |
| 漏洞公告能证明下游已被攻破吗 | [从公告到真实攻击](https://binary-1024.github.io/supply-chain-evolution/#tour/breach) | [区分漏洞、攻击、投毒和故障](https://binary-1024.github.io/supply-chain-evolution/#compare/exposure) |
| 大模型答错一次就能认定投毒吗 | [分辨投毒层次](https://binary-1024.github.io/supply-chain-evolution/#tour/poison) | [固定检索条件，复测新版模型](https://binary-1024.github.io/supply-chain-evolution/#case/poison) |
| 为什么同一条命令装出的东西会变 | [版本与解析](https://binary-1024.github.io/supply-chain-evolution/#tour/install) | [同名包来自另一处仓库](https://binary-1024.github.io/supply-chain-evolution/#case/package) |
| 签名有效之后还缺什么 | [文件与构建](https://binary-1024.github.io/supply-chain-evolution/#tour/release) | [把构建记录换成另一份文件的](https://binary-1024.github.io/supply-chain-evolution/#case/release) |
| 公告能否覆盖手上这台设备 | [SBOM、VEX 与产品](https://binary-1024.github.io/supply-chain-evolution/#tour/impact) | [把桌面版换成服务器版](https://binary-1024.github.io/supply-chain-evolution/#case/inventory) |
| 权重可以下载，哪些材料仍需核实 | [开源 AI 与开放权重](https://binary-1024.github.io/supply-chain-evolution/#tour/open) | [对照三种开放范围](https://binary-1024.github.io/supply-chain-evolution/#compare/license) |
| 适配器没变能否沿用评测 | [模型谱系](https://binary-1024.github.io/supply-chain-evolution/#tour/lineage) | [换掉底座](https://binary-1024.github.io/supply-chain-evolution/#case/model) |
| 说出服务名称，谁会收到请求 | [从语音技能到 Agent 工具](https://binary-1024.github.io/supply-chain-evolution/#tour/voice) | [核对工具说明与实际权限](https://binary-1024.github.io/supply-chain-evolution/#case/readonly) |
| 哪些外部内容能作为行动依据 | [工具与授权](https://binary-1024.github.io/supply-chain-evolution/#tour/toolchain) | [改变检索材料的时效](https://binary-1024.github.io/supply-chain-evolution/#case/rag) |
| 安装一个技能和委托一次任务有什么区别 | [技能与委托](https://binary-1024.github.io/supply-chain-evolution/#tour/handoff) | [技能目录](https://binary-1024.github.io/supply-chain-evolution/#case/skill)或[关单回执](https://binary-1024.github.io/supply-chain-evolution/#case/handoff) |

案例为虚构情境。每题只判断题设的三项条件，任一项冲突时暂停采纳，缺少依据时保留待核，全部满足才通过。计算在浏览器中完成。复制案例链接会保留所选条件。

## 查证与引用

选材截至 **2026 年 12 月 29 日**。1955 年指 SHARE 用户组织的起点。早期语料、权限原则、移动智能体和语音技能按技术前史编入相应领域。各时期的取样密度不同，空白只表示本册未收录。前后出现、并列展示或交叉引用均不足以推断直接因果。

每篇分列史实、教学举例、证据边界与出处。[462 份资料](https://binary-1024.github.io/supply-chain-evolution/#sources)涵盖原始论文、规范、发布记录、当事人回忆和机构披露。日期按原始材料支持的粒度记录。论文、公告、事件发生和规范生效可能相隔多年。项目文档与调查范围也会更新，核对时请留意版本与发布方。

[本版复核记录](AUDIT.md)列出风险日期、统计口径和证据范围的修订，以及交互、离线阅读和图册的复测结果。

按 `/`、`⌘ K` 或 `Ctrl K` 搜索，例如 `Agent 供应链 18-19`、`CVE-2017-5638`、`大模型投毒`、`MCP` 或 `#025`。篇目窗口中用左右方向键翻篇，按 `Esc` 返回。引用时建议保留[节点固定地址](https://binary-1024.github.io/supply-chain-evolution/#node/deepseek-r1)、原始资料和版本日期。

## 离线阅读与维护

[风险专题手册](https://binary-1024.github.io/supply-chain-evolution/read/risks.html)可关闭 JavaScript 连续阅读。页内有分期导读、数据来源、编号索引和七条风险线。

- [完整资料包](https://binary-1024.github.io/supply-chain-evolution/downloads/supply-chain-atlas.zip)解压后打开 `index.html`。图谱、手册、案例和图册均可断网阅读。[单文件版](downloads/atlas.html)内含交互图谱，独立手册与下载入口指向在线地址。外部原文与跨册跳转需要联网。
- [305 页图册](output/pdf/supply-chain-atlas.pdf)有分级书签、目录和引用互跳。第 4 页为年表，第 11 页起读正文，第 198 页起读风险演进，第 219 页起看事件，第 256 页为语音技能路线，第 264 页起做案例，第 273 页起查出处。
- [文字版](downloads/atlas.md)、[年代大纲](downloads/timeline.opml)、[专题大纲](downloads/topics.opml)、[风险大纲](downloads/risks.opml)和 [JSON](data/atlas.json)使用同一组编号。OPML 的条目备注保留史实、举例和来源。
- 本地预览可运行 `python3 -m http.server 8000 --bind 127.0.0.1`，打开 [本地首页](http://127.0.0.1:8000/)。运行 `python3 scripts/check.py` 核对数据与生成文件。更多步骤见[维护与校验](CONTRIBUTING.md)。

[提交勘误](https://github.com/binary-1024/supply-chain-evolution/issues/new)时，请附篇名、具体表述、建议改法和可核对的公开材料。字体子集采用 [Newsreader](assets/fonts/newsreader-OFL.txt)、[Noto Serif SC](assets/fonts/notoserifsc-OFL.txt) 和 [Noto Sans SC](assets/fonts/notosanssc-OFL.txt)，遵循 SIL Open Font License 1.1。
