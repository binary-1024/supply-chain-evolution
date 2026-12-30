# 软件供应链安全演进史 · 复核记录

## 2026 年 12 月 30 日 · 历史覆盖复查

与 [8159c73](https://github.com/binary-1024/supply-chain-evolution/commit/8159c73e12d313dc5422cf77a3a180016c0012ea) 比较。资料截止日仍为 2026 年 12 月 29 日。新增 63 个历史节点和 82 份来源，其中 18 个节点进入风险演进。原有 272 个节点、380 份资料及其顺序、63 条风险记录逐项比对一致。

### 上次检查漏掉了什么

旧版验证了页面展示和原数据是否一致。当原数据本身缺少某段历史时，零条也能通过。这正是 [2018–2019 年 Agent 一栏](https://binary-1024.github.io/supply-chain-evolution/#time/inventory/agents)留空的原因。此次从各时期应回答的问题出发，查阅原文后重新检查领域与风险的交叉分布。

| 核查单位 | 原有材料的组合 | 本版有材料的组合 |
| --- | ---: | ---: |
| 4 个领域 × 11 个时期 | 43 / 44 | 44 / 44 |
| 7 条风险线 × 6 个时期 | 30 / 42 | 42 / 42 |
| 16 个专题 × 11 个时期 | 116 / 176 | 144 / 176 |

[收录核查表](COVERAGE.md)列出每个组合的数量。这些数字衡量选材分布，不能表示历史已经穷尽，也不能用来比较风险发生率。专题表中的 32 个零保留原意，表明本册在该处没有选入节点。

### 六篇 Agent 前史如何归类

- 2018 年的 [WebDriver 推荐标准](https://www.w3.org/TR/2018/REC-webdriver1-20180605/)描述浏览器控制。[Wizard of Wikipedia](https://arxiv.org/abs/1811.01241)研究外部知识怎样进入对话。
- [USENIX Security 2018](https://www.usenix.org/conference/usenixsecurity18/presentation/kumar)研究误选技能。11,460 指语音样本数。[IEEE S&P 2019](https://www.ieee-security.org/TC/SP2019/program-papers.html)的 Dangerous Skills 研究对话中各方的身份。二者以会议月份入表，均归入研究。平台技能与现代 Agent Skills 的执行方式分开说明。
- 2019 年的 [RFC 8628](https://www.rfc-editor.org/rfc/rfc8628.txt)讨论跨设备授权。[Schema-Guided Dialogue](https://arxiv.org/abs/1909.05855)以 2019 年预印本首投日入表，同时链接 2020 年会议版。
- [风险表的对应分期](https://binary-1024.github.io/supply-chain-evolution/#risk/agent/study/publish)跨到 2021 年，另含 NDSS 对上架后服务的研究。[语音技能路线](https://binary-1024.github.io/supply-chain-evolution/#tour/voice)把它们与后来的目录、工具权限和执行回执放在一起对读，不据年代推定继承关系。

### 其他需要分辨的史实

| 范围 | 本轮采用的证据边界 |
| --- | --- |
| 开源软件 | [近名恶意包](https://binary-1024.github.io/supply-chain-evolution/#node/crossenv)、[源码仓库的冒名提交](https://binary-1024.github.io/supply-chain-evolution/#node/php-repo)和 [PyPI 账号接管](https://binary-1024.github.io/supply-chain-evolution/#node/pypi-ownership)发生在不同环节。后两项不能直接推断正式发布件已被改动。 |
| 漏洞与中断 | [curl 安全公告](https://binary-1024.github.io/supply-chain-evolution/#node/curl-tool)的范围限于具体工具，和库分别核对。阿丽亚娜、Fastly、Cloudflare 和 PyPI 的故障按中断复盘收录。 |
| 模型与工具 | 2006 年分类研究、2018 年网络权重实验和 2026 年的[微调研究](https://binary-1024.github.io/supply-chain-evolution/#node/lora-retention)按论文范围解读。[模型与工具联合实验](https://binary-1024.github.io/supply-chain-evolution/#node/agent-backdoor)归入两条风险线，去重后只计一次。 |
| 历史规范 | [移动智能体安全报告](https://binary-1024.github.io/supply-chain-evolution/#node/mobile-agents)和 [NIST 早期控制项](https://binary-1024.github.io/supply-chain-evolution/#node/sa12)写明撤回情况。美国联邦采购的两份备忘录与[撤销记录](https://binary-1024.github.io/supply-chain-evolution/#node/omb-revision)对读。 |

### 核查方法与限制

- 462 份资料中，460 个地址在本轮取到正文、摘要、公告或发布方记录。GNU 的 [004](https://binary-1024.github.io/supply-chain-evolution/#sources/gnu) 和 [005](https://binary-1024.github.io/supply-chain-evolution/#sources/gpl) 经命令行和浏览器重试仍超时。保留编写时的原文记录，另以 [FSF 历史](https://www.fsf.org/history/)和 [SPDX 许可文本](https://spdx.org/licenses/GPL-1.0-only.html)交叉核实日期与条款。
- 335 个节点中的 298 个日期可在提取文本中匹配，30 个在原始页面或元数据中匹配。另核对 left-pad 撤包日、两届 CCS 会议月份、Log4j 统计修订日、WordNet 研讨会日期、MNIST 论文页眉与 IEEE 会议日期。日期匹配只能辅助定位，无法自动验证整个历史叙述。
- Chromium 全量检查 2,535 次视图切换，逐格核对年表、风险图与来源，覆盖 480 种年表筛选、966 种风险筛选、240 种有序双线组合。另验证 9 个案例的 243 种条件组合。Chromium、WebKit、Firefox 均测试网页、单文件版和解压版，检查书房入口、键盘操作、窄屏及无脚本手册。
- 检查 39 个页面状态的布局。Chromium 采用 21 个宽度，WebKit 与 Firefox 各采用 7 个宽度。axe-core 4.10.3 扫描 155 个状态，未报告确定违规。对工具未能判定的图中文字、弹窗及遮挡元素，按前景与背景样式补算 288 处对比度，最低为 5.66∶1。未覆盖所有设备和辅助技术。
- 校验 20 个 HTML 文件的 3,330 处链接和资源、全书 Markdown 的 827 个锚点和 2,655 个链接、三份 OPML 和 ZIP 内下载件。逐页渲染 305 页 PDF，检查 512 个书签、5,871 个链接、落点与点击区域。另用 Poppler 抽看年表、长目录、语音研究、风险页、路线和来源。
- 在空目录用同一套工具和字体重新生成站点、下载件及收录核查表。共比较 51 个文件，逐字节一致。

常规校验和重新制版见[维护说明](CONTRIBUTING.md)。数据变更后，构建会更新核查表，检查脚本会比较年代导读涉及的领域与实际条目，并检查这六篇前史及其证据归类。外部材料的修订与历史语境仍需人工复核。

---

## 上版复核记录存档

以下是此前的复核快照。数量与页码仅对应当时版本。

本轮以 [261bcf9](https://github.com/binary-1024/supply-chain-evolution/commit/261bcf9b5c61cbaaa28e240aefb18421ea150710) 为起点，复核日期为 2026 年 12 月 30 日。图谱的选材截止日仍为 2026 年 12 月 29 日。范围包括公开资料、风险分类、交互图谱、研读手册与下载件。

### 哪些地方会影响读者的判断

| 问题 | 修订与核实方式 |
| --- | --- |
| 一条日期可能指事件、修复、通报或研究公开 | 逐项核对 63 条风险记录的时间依据，在日期旁标明含义。例如 [event-stream](https://binary-1024.github.io/supply-chain-evolution/#node/event-stream) 的依赖变更在 9 月，节点取 11 月 27 日 npm 复盘发布日。[Codecov](https://binary-1024.github.io/supply-chain-evolution/#node/codecov) 分列发现和披露日期。 |
| 同一个漏洞编号可能同时出现在公告和攻击调查里 | 核对 13 个编号对应的 14 条记录。搜索 [CVE-2017-5638](https://binary-1024.github.io/supply-chain-evolution/#risk/cve-2017-5638) 可以对读 3 月的修复与 9 月的下游确认。大小写不同的编号地址得到相同结果。 |
| 统计口径变化可能被读成修复进度 | [Log4j](https://binary-1024.github.io/supply-chain-evolution/#node/log4j-scope) 的两次统计分别取 12 月 16 日和 19 日，后者只计 Core。[报告数据](https://binary-1024.github.io/supply-chain-evolution/#signals)分别说明样本、时间和计数单位。 |
| 恶意文件、平台入侵和训练投毒容易混淆 | [nullifAI](https://binary-1024.github.io/supply-chain-evolution/#node/nullifai) 说明样本与常规加载方式的兼容性限制。[平台披露](https://binary-1024.github.io/supply-chain-evolution/#node/hf-incident) 区分数据处理设施受损和训练数据实际采用。[数据与大模型投毒](https://binary-1024.github.io/supply-chain-evolution/#risk/model)所收 12 条均为研究演示。 |

历史节点按主归属计一次。七条风险线允许交叉，全部风险按节点去重。攻击事件还包括共用组件遭利用的前史、上游失守的调查等。判断某个下游用户是否受害，需要该用户实际取得、使用相关交付物及其影响的证据。

### 哪些地方会影响阅读

- 年表侧栏随领域和类型一起计数，空结果也显示零。单篇筛选不能翻出当前集合。无效编号和筛选条件显示明确提示。
- 资料检索合并连续输入产生的地址更新，避免 WebKit 达到历史记录写入上限。打开引用再返回时保留筛选和键盘焦点。弹窗中的搜索可用 Esc 单独关闭。
- 调整窄屏年表的日期、标题和说明位置，补充菜单焦点、控件名称及搜索结果提示。关闭脚本后，首页直接给出手册、风险专题和图册入口。
- 修正图册中相邻目录和资料链接的点击区域。多篇相关内容合用一个页码时，从该页第一篇相关内容开始读。
- 字体子集改为从当版源文件生成。图册封面插图的内部名称改按图片内容计算，避免工作目录不同导致 PDF 和 ZIP 出现差异。

### 复测范围

| 对象 | 本次检查 |
| --- | --- |
| 数据与引用 | 比对原有 272 个节点 ID 及前 378 份资料的编号、标题和地址。逐条检查风险时间依据，复核 4 组报告的数字和单位。 |
| 浏览器 | Chromium 全量遍历 2,345 次视图切换，含 480 种年表筛选、924 种风险筛选和 240 种有序双线组合。另核对 9 个案例的 243 种条件组合。 |
| 离线与可访问性 | Chromium、WebKit、Firefox 验证本地站点、独立 HTML 和解压后的资料包。另抽查手机横屏、菜单、键盘返回与停用脚本的阅读路径。axe-core 4.10.3 扫描 113 个状态，未报告确定违规项。对工具无法判定的图中文字及遮挡场景另查配色。 |
| 手册和导出 | 核对 20 个 HTML 文件的内部链接与资源、三份 OPML 的逐篇备注和引用、Markdown 的 682 个锚点和 2,236 个链接。校验 ZIP 内各下载件。 |
| 图册 | 逐页渲染 262 页，核对 434 个书签和 4,957 个链接，检查点击区域重叠、页内跳转位置、正文、出处与证据标签。 |
| 重建 | 在同一台机器使用相同工具和字体，换到空目录从源文件重新制版。50 个发布文件逐字节一致。 |

常规回归命令见[维护与校验](CONTRIBUTING.md#重新制版)。外部材料、浏览器尺寸抽查、独立渲染与线上部署需要另行复查。

### 证据范围

380 份资料中，378 个地址在本轮重新取得正文。GNU 的 [004](https://binary-1024.github.io/supply-chain-evolution/#sources/gnu) 和 [005](https://binary-1024.github.io/supply-chain-evolution/#sources/gpl) 在此次网络环境下连接超时。保留原链接与编号，结合此前保存的正文核对，并追加 [FSF 的 GNU 历史记录](https://www.fsf.org/history/)和 [SPDX 的 GPL 1.0 原文](https://spdx.org/licenses/GPL-1.0-only.html)。原站即时可用性仍待确认。

本轮复测未再发现可复现的站内问题。外部材料可能修订，自动检查不能验证每句话的历史解释，也不能覆盖所有设备和辅助技术。欢迎附[具体节点与原始资料](https://github.com/binary-1024/supply-chain-evolution/issues/new)提交勘误。
