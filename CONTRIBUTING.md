# 维护与校验

欢迎补充能解释一次交付变化的历史材料。勘误可以直接[提交 Issue](https://github.com/binary-1024/supply-chain-evolution/issues/new)。请注明节点链接、原句、建议修改和公开出处。涉及调查更新时，列出公告主体、时间和受影响范围，不要附带凭据或未公开的业务数据。

## 内容约定

每个节点保留稳定的英文 ID 和一个主要归属。其他方向从路线、对照、案例或跨册链接进入。同一事件只计一次。

| 要修改的内容 | 源文件 |
| --- | --- |
| 领域、分期与代表篇目 | [guide.json](data/guide.json) |
| 四个领域的章节和节点 | [origins.json](data/origins.json)、[delivery.json](data/delivery.json)、[models.json](data/models.json)、[agents.json](data/agents.json) |
| 资料及其编号 | [sources.json](data/sources.json) |
| 按问题选读、事件追溯与对照 | [tours.json](data/tours.json)、[incidents.json](data/incidents.json)、[comparisons.json](data/comparisons.json) |
| 教学情境与跨册入口 | [cases.json](data/cases.json)、[companions.json](data/companions.json) |

- 新资料追加到资料数组末尾，保留已有编号。记录发布者、标题与可直接查阅的 HTTPS 地址。论文注明具体版本，规范区分提案、发布和生效。引用回顾材料说明更早的事件时，写清两者的日期关系。
- `date` 可写成 `YYYY`、`YYYY-MM` 或 `YYYY-MM-DD`。章节按日期排序。用 `story` 写可回查的历史记录，`example` 写教学举例，`limit` 写无法由该材料推出的判断。用 `refs` 关联资料 ID。所有正文使用纯文本。
- 事件节点同步在事件档案中登记，尽量对读一件机制不同或范围不同的事件。平台自述要保留主体和时间。技术前史、直接影响与编者对照分别陈述。
- 每个教学案例有三项独立检查。每项选项按满足、待核、冲突的次序记录，编码分别为 0、1、2。结论取三项中最高的级别，初始状态放在 `initial`。变更时验证所有组合。
- 更新选材截止日时同步检查 [构建脚本](scripts/build.py) 的 `DATE`、分期、封面文字和 README。保留他人引用过的片段地址。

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

`check.py` 核对数据引用、日期、生成结果、静态页面、OPML 与 ZIP。`check_print.py` 打开图册逐页核对内容、书签和链接。`browser.py` 默认使用临时本地 HTTP 服务，`--full` 在 Chromium 中遍历节点、资料、双线与案例条件，`--offline` 另测独立 HTML 和解压目录。跨册入口及外部引文需要另行联网复核。

## 发布

GitHub Pages 使用 `main` 分支的根目录，保留 `.nojekyll`。提交时一并包含源数据、脚本、静态页面、下载件与图册。不要把抓取缓存或其他项目的副本提交进来。部署后比对 Pages 构建版本，再用浏览器验证正式入口。

```sh
python3 scripts/browser.py --url https://binary-1024.github.io/supply-chain-evolution/
```
