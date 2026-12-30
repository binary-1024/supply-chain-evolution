# 维护与校验

欢迎补充能解释一次交付变化的历史材料。勘误可以直接[提交 Issue](https://github.com/binary-1024/supply-chain-evolution/issues/new)。请注明节点链接、原句、建议修改和公开出处。涉及调查更新时，列出公告主体、时间和受影响范围，不要附带凭据或未公开的业务数据。

## 内容约定

每个节点保留稳定的英文 ID 和一个主要归属。其他方向从路线、对照、案例或跨册链接进入。同一事件只计一次。

| 要修改的内容 | 源文件 |
| --- | --- |
| 领域、分期与代表篇目 | [guide.json](data/guide.json) |
| 四个领域的章节和节点 | [origins.json](data/origins.json)、[delivery.json](data/delivery.json)、[models.json](data/models.json)、[agents.json](data/agents.json) |
| 资料及其编号 | [sources.json](data/sources.json) |
| 风险类型、证据类别、分期、报告与关联节点 | [risks.json](data/risks.json) |
| 按问题选读、事件追溯与对照 | [tours.json](data/tours.json)、[incidents.json](data/incidents.json)、[comparisons.json](data/comparisons.json) |
| 教学情境与跨册入口 | [cases.json](data/cases.json)、[companions.json](data/companions.json) |

- 新资料追加到资料数组末尾，保留已有编号。记录发布者、标题与可直接查阅的 HTTPS 地址。论文注明具体版本，规范区分提案、发布和生效。引用回顾材料说明更早的事件时，写清两者的日期关系。
- `date` 可写成 `YYYY`、`YYYY-MM` 或 `YYYY-MM-DD`。章节按日期排序。用 `story` 写可回查的历史记录，`example` 写教学举例，`limit` 写无法由该材料推出的判断。用 `refs` 关联资料 ID。所有正文使用纯文本。
- 事件节点同步在事件档案中登记，尽量对读一件机制不同或范围不同的事件。平台自述要保留主体和时间。技术前史、直接影响与编者对照分别陈述。
- 每个教学案例有三项独立检查。每项选项按满足、待核、冲突的次序记录，编码分别为 0、1、2。结论取三项中最高的级别，初始状态放在 `initial`。变更时验证所有组合。
- 更新选材截止日时同步检查 [构建脚本](scripts/build.py) 的 `DATE`、分期、封面文字和 README。保留他人引用过的片段地址。

## 核查时间覆盖

- [收录核查表](COVERAGE.md)由 [coverage_report.py](scripts/coverage_report.py) 从源数据生成。按领域查看各时期的代表材料，再看专题和风险分期。零只表示本册没有收录。先回查原始资料、相邻专题、时间归属与筛选逻辑，避免以数量代替史料判断。
- 各时期的 `featured` 应包含当期有材料的每个领域。已有文献能证明早期的同类问题时，可收入技术前史并说明与后来系统的差异。不要把早期语音技能和现代技能目录当成同一种交付物。
- [年表回归检查](scripts/check.py)单独核对 2018–2019 年六篇 Agent 前史的来源和日期。语音研究须与真实事件档案分开。若材料发生订正，核对原文后再同步调整断言和导读。

## 如何维护风险演进

- 每条 `records` 关联一个已有节点。全册只存一份史实和引用。用 `tracks` 指定一个或多个相关风险，首项用于图册主分类，`change` 简明解释发生变化的环节。事件档案按环节分组，风险页按机制和证据筛选，两种视图复用相同节点。
- `advisory` 记录漏洞公告，`attack` 记录已披露的真实入侵或恶意改动，`sample` 记录公开渠道发现的恶意样本，`outage` 记录中断。四类均登记到事件档案。`study` 只收研究或演示，不能据此断言具名产品受害。不要链接恶意文件或附带复现步骤。
- 用 `dateLabel` 标注节点日期的依据。例如查阅论文的首次提交、发布日志、当事方确认或公告记录。区分研究日期、实际发生日、通报日和修复日。
- 有 CVE 编号时，同时写入记录的 `cve` 和节点 `terms`。同一编号可有多条记录，日期分别取修复、公开确认等有来源的时间点。核对原公告是否修订、撤回或更正。
- `eras` 给出全局时期解读。每条风险线在有记录的时期补充 `turns`，解释当时具体发生的变化。`controls` 提供核验材料，`compare` 和 `practice` 连接对照表与练习。三者都是编者选读，不主张直接因果。
- `signals` 的每个数字从对应节点的原始报告复核。写明观察窗口、计数单位和适用范围。区分样本、包名、上传、安装、实际利用和受害者。不可用收录数量推断行业发生率。
- 风险视图的片段地址形如 `#risk/oss/attack/powers`，依次表示风险、证据和时期。中间未选的维度写为 `all`，末尾未选的维度可以省略。`#risk/cve` 提供编号索引，`#signals` 对读报告。

## 本地阅读

仓库自带已生成的页面和资料。使用 Python 3.10 或更新版本，无需启动数据库或配置密钥。

```sh
python3 scripts/check.py
python3 -m http.server 8000 --bind 127.0.0.1
```

打开 [本地站点](http://127.0.0.1:8000/)。[交互界面](assets/app.js)读取 HTML 内嵌数据。[研读手册](read/index.html)不依赖脚本。想单独修改界面时，执行 `python3 scripts/build.py` 即可重建站点和压缩包。`--no-zip` 只构建阅读文件，`--check` 仅核对是否与当前源文件一致。

## 重新制版

完整制版需要字体工具、Chromium 和 PDF 工具。安装时可使用独立的 Python 虚拟环境。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-print.txt
python3 -m playwright install chromium webkit firefox
```

下载 Google Fonts 的 [Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc) 和 [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc) 可变 TTF。将两份原始字体以 `NotoSerifSC.ttf` 和 `NotoSansSC.ttf` 的名字放入 `.cache/fonts/`，或将 `ATLAS_FONTS` 指向所在目录。页面使用的 Newsreader 子集与各字体许可见 [assets/fonts](assets/fonts/)。

```sh
python3 scripts/fonts.py
python3 scripts/build.py --no-zip
python3 scripts/art.py
python3 scripts/book.py
python3 scripts/build.py
python3 scripts/check.py
python3 scripts/check_print.py
node --check assets/app.js
python3 scripts/browser.py --full --offline
python3 scripts/browser.py --engine webkit --offline
python3 scripts/browser.py --engine firefox --offline
```

`art.py` 从本仓库的 SVG 生成分享封面与图册插图。图册的目录、书签、节点、资料互跳和案例均取自同一份数据。新增文字后请重新生成字体和图册，抽看长标题、引文、表格、长章节及窄屏页面。印刷版字体和中间图像留在 `.cache/`。

`check.py` 核对资料、日期依据、编号、生成结果、静态页面、OPML 逐篇备注与 ZIP。`check_print.py` 逐页核对内容、书签、页内定位和链接点击范围。`browser.py` 默认使用临时本地 HTTP 服务，`--full` 在 Chromium 中逐格核对年表和风险图的链接、数字与标签，再遍历节点、资料、路线、双线、年表筛选、风险筛选与案例条件，`--offline` 另测独立 HTML 和解压目录。跨册入口及外部引文需要另行联网复核。参见[本版复核记录](AUDIT.md)。

## 发布

GitHub Pages 使用 `main` 分支的根目录，保留 `.nojekyll`。提交时一并包含源数据、脚本、收录核查表、静态页面、下载件与图册。不要把抓取缓存或其他项目的副本提交进来。部署后比对 Pages 构建版本，再用浏览器验证正式入口。

```sh
python3 scripts/browser.py --url https://binary-1024.github.io/supply-chain-evolution/
```
