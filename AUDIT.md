# 软件供应链安全演进史 · 复核记录

本轮以 [261bcf9](https://github.com/binary-1024/supply-chain-evolution/commit/261bcf9b5c61cbaaa28e240aefb18421ea150710) 为起点，复核日期为 2026 年 12 月 30 日。图谱的选材截止日仍为 2026 年 12 月 29 日。范围包括公开资料、风险分类、交互图谱、研读手册与下载件。

## 哪些地方会影响读者的判断

| 问题 | 修订与核实方式 |
| --- | --- |
| 一条日期可能指事件、修复、通报或研究公开 | 逐项核对 63 条风险记录的时间依据，在日期旁标明含义。例如 [event-stream](https://binary-1024.github.io/supply-chain-evolution/#node/event-stream) 的依赖变更在 9 月，节点取 11 月 27 日 npm 复盘发布日。[Codecov](https://binary-1024.github.io/supply-chain-evolution/#node/codecov) 分列发现和披露日期。 |
| 同一个漏洞编号可能同时出现在公告和攻击调查里 | 核对 13 个编号对应的 14 条记录。搜索 [CVE-2017-5638](https://binary-1024.github.io/supply-chain-evolution/#risk/cve-2017-5638) 可以对读 3 月的修复与 9 月的下游确认。大小写不同的编号地址得到相同结果。 |
| 统计口径变化可能被读成修复进度 | [Log4j](https://binary-1024.github.io/supply-chain-evolution/#node/log4j-scope) 的两次统计分别取 12 月 16 日和 19 日，后者只计 Core。[报告数据](https://binary-1024.github.io/supply-chain-evolution/#signals)分别说明样本、时间和计数单位。 |
| 恶意文件、平台入侵和训练投毒容易混淆 | [nullifAI](https://binary-1024.github.io/supply-chain-evolution/#node/nullifai) 说明样本与常规加载方式的兼容性限制。[平台披露](https://binary-1024.github.io/supply-chain-evolution/#node/hf-incident) 区分数据处理设施受损和训练数据实际采用。[数据与大模型投毒](https://binary-1024.github.io/supply-chain-evolution/#risk/model)所收 12 条均为研究演示。 |

历史节点按主归属计一次。七条风险线允许交叉，全部风险按节点去重。攻击事件还包括共用组件遭利用的前史、上游失守的调查等。判断某个下游用户是否受害，需要该用户实际取得、使用相关交付物及其影响的证据。

## 哪些地方会影响阅读

- 年表侧栏随领域和类型一起计数，空结果也显示零。单篇筛选不能翻出当前集合。无效编号和筛选条件显示明确提示。
- 资料检索合并连续输入产生的地址更新，避免 WebKit 达到历史记录写入上限。打开引用再返回时保留筛选和键盘焦点。弹窗中的搜索可用 Esc 单独关闭。
- 调整窄屏年表的日期、标题和说明位置，补充菜单焦点、控件名称及搜索结果提示。关闭脚本后，首页直接给出手册、风险专题和图册入口。
- 修正图册中相邻目录和资料链接的点击区域。多篇相关内容合用一个页码时，从该页第一篇相关内容开始读。
- 字体子集改为从当版源文件生成。图册封面插图的内部名称改按图片内容计算，避免工作目录不同导致 PDF 和 ZIP 出现差异。

## 复测范围

| 对象 | 本次检查 |
| --- | --- |
| 数据与引用 | 比对原有 272 个节点 ID 及前 378 份资料的编号、标题和地址。逐条检查风险时间依据，复核 4 组报告的数字和单位。 |
| 浏览器 | Chromium 全量遍历 2,345 次视图切换，含 480 种年表筛选、924 种风险筛选和 240 种有序双线组合。另核对 9 个案例的 243 种条件组合。 |
| 离线与可访问性 | Chromium、WebKit、Firefox 验证本地站点、独立 HTML 和解压后的资料包。另抽查手机横屏、菜单、键盘返回与停用脚本的阅读路径。axe-core 4.10.3 扫描 113 个状态，未报告确定违规项。对工具无法判定的图中文字及遮挡场景另查配色。 |
| 手册和导出 | 核对 20 个 HTML 文件的内部链接与资源、三份 OPML 的逐篇备注和引用、Markdown 的 682 个锚点和 2,236 个链接。校验 ZIP 内各下载件。 |
| 图册 | 逐页渲染 262 页，核对 434 个书签和 4,957 个链接，检查点击区域重叠、页内跳转位置、正文、出处与证据标签。 |
| 重建 | 在同一台机器使用相同工具和字体，换到空目录从源文件重新制版。50 个发布文件逐字节一致。 |

常规回归命令见[维护与校验](CONTRIBUTING.md#重新制版)。外部材料、浏览器尺寸抽查、独立渲染与线上部署需要另行复查。

## 证据范围

380 份资料中，378 个地址在本轮重新取得正文。GNU 的 [004](https://binary-1024.github.io/supply-chain-evolution/#sources/gnu) 和 [005](https://binary-1024.github.io/supply-chain-evolution/#sources/gpl) 在此次网络环境下连接超时。保留原链接与编号，结合此前保存的正文核对，并追加 [FSF 的 GNU 历史记录](https://www.fsf.org/history/)和 [SPDX 的 GPL 1.0 原文](https://spdx.org/licenses/GPL-1.0-only.html)。原站即时可用性仍待确认。

本轮复测未再发现可复现的站内问题。外部材料可能修订，自动检查不能验证每句话的历史解释，也不能覆盖所有设备和辅助技术。欢迎附[具体节点与原始资料](https://github.com/binary-1024/supply-chain-evolution/issues/new)提交勘误。
