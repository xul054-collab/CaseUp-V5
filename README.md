# CaseUp · 数据分析与商业分析面试练习

本地运行的 DA / BA 求职训练工具。用模拟业务数据练习 SQL，在业务面试中查数据、讲判断，再用目标岗位的 JD 和自己的项目经历做五轮文字模拟。顶部可选择「自动」「中文」或「English」。默认按浏览器的语言偏好选择首个支持的语言，未匹配时使用英文。选择只保存在当前浏览器。题面和界面通过本地词典切换，无需翻译 API。岗位、外部资料和 SQL 数据保留原文。业务 Case 的规则评分仍依赖中文关键词，可选本地模型用中文追问。

**English** · Practice for data and business analyst interviews on your computer. With Python 3.12 in a virtual environment, run `python -m pip install -r requirements.txt` and then `python app.py --no-sync --rules-only --open` for offline practice. The language menu follows your browser by default. Choose English or 中文 to override it on this device. SQL prompts, business cases and company drills include English translations. Job postings, source materials and SQL values keep their original wording. Use Chinese for scored case answers and optional local model follow-ups. The five-round resume interview supports English in rules mode.

## 快速开始

使用 Python 3.12。Windows 用户可以双击 `Start-CaseUp.cmd`。缺少依赖时脚本会创建项目内的虚拟环境，通过 pip 安装依赖。手动启动方式如下。

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux 使用 source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py --open
```

浏览器打开 <http://127.0.0.1:8765/>。只做离线练习可运行 `python app.py --rules-only --no-sync --open`。不要直接打开静态 HTML。退出服务用 Ctrl+C。

## 第一次练习

- **SQL 练习**　100 道题，支持精确查题号。用 DuckDB 查询独立模拟库，先运行看结果，再提交。两组数据都要通过。每题有两种参考写法。建议从 S38 退款后净收、S47 七日回访、S67 串组检查开始。判题只覆盖有限样本，无法证明任意输入下都正确。
- **Case 面试**　30 个分析场景。先看视图，再陈述口径、分解、证据和行动。C8 至 C30 用统一的分组比较框架，覆盖电商、零售、内容、出行、搜索与云服务。规则评分可能误读否定和替代推导，仅供自测。
- **大厂专项**　10 家公司各有一条练习路线，含 2 题 SQL、1 个 Case 和 1 道口述题。题目会跨公司复用。题源映射表示考点相关，未经企业确认。
- **本地知识库**　可检索 100 道 SQL、30 个 Case、10 道口述题及 407 条外部资料。381 条为社区面经链接，其中 132 条依据公开正文、209 条依据公开摘要、26 条依据免费导读、8 条沿用旧版标题摘要核对、6 条依据公开文章。其余含笔试、在线练习和历史岗位样本。索引保留链接、分类和原创练习映射。部分站点可能要求登录或调整访问权限。DA 包含数据科学、数据运营等相近方向，分类及去重可能有误。
- **简历面试**　粘贴招聘要求和去掉姓名、联系方式的项目摘要，或从岗位雷达进入。默认按关键词、项目片段和上轮数字生成问题。第 2、5 轮可选本机 Qwen 追问，生成等待约 10 秒，失败时回到规则。最后标出每轮体现的能力与练习建议。没有语音录制、语音识别或云端模型调用。

## 岗位雷达

选公司、岗位词、城市、排除词及招聘类型。点击“填入 DA / BA 校招条件”只填表单，点击“保存并立即刷新”后生效。岗位名按关键词匹配，首次抓取建立基线，后续比较新增、变动和连续缺失。保留各来源最近一次成功数据及状态。以招聘公司官网为准。

- 23 家可选，默认 6 家。美团与京东覆盖部分校招、实习，腾讯接入社招搜索，其他来源使用公开招聘列表。部分列表只提供标题和链接。岗位不是实时全量，职位失效或网站变动时可能漏报。
- 服务开启时按北京时间每天 07 点刷新，允许在界面调整。关机期间不能抓取，当日错过后启动可补跑。若不常开服务，可在操作系统任务计划中使用同一 Python 环境运行 `python radar.py --due`，建议每小时检查一次。开源包不自动注册系统任务。
- 联网刷新会请求目标招聘站点，腾讯接口会收到岗位词。其他筛选主要在本机完成。无需 API 密钥。

## 本地数据与模型

仅适合单机个人训练，不要将服务转发到公网或用于运行不受信任的 SQL。默认在用户主目录的 `.caseup-local` 保存练习、订阅和职位缓存，可用 `CASEUP_HOME` 指定目录。当前计算机账户内的浏览器共享这些记录。匿名使用统计需自主开启。简历面试文本不写入练习历史，切换页面后清空，浏览器、输入法和自管模型的行为由使用者控制。

可选模型接口为本机 `127.0.0.1:11439` 的 Ollama，模型名 `qwen3:4b`。Windows 下如已存在受信任的 `%LOCALAPPDATA%\CaseUpAI\ollama.exe`，应用可尝试启动它。项目不附带模型或推理器。用 `--rules-only` 禁用模型。系统没有云端备用模型。

## 公开题源维护

`queue5.json` 是人工选定的牛客候选链接。采集脚本只处理允许域名的公开页，遵守 robots 限制，保存题型标签、日期与去重指纹。面经库只读取免费导读。编辑候选列表前请核对来源使用要求。遇到登录、限流或拒绝访问时应停止，不提交个人 Cookie 或付费内容。

```bash
python collector.py queue5.json checks.jsonl
python catalog5.py catalog.jsonl
python merge5.py checks.jsonl catalog.jsonl
```

同名检查日志可断点续跑。新一轮重新核验时使用新的文件名。采集牛客时在当前目录建空文件 `pause5.flag` 可暂停。合并使用 `articles5.json` 的人工标注和 `exclude5.json` 的审核排除记录。如检查结果缺失已有 V5 链接，合并会拒绝覆盖旧索引。发布前请人工核对来源和映射。遇到错误链接或归属问题，请通过仓库 Issues 提供资料编号与公开链接，无需转发原题。

## 测试

```bash
python verify5.py
python -m unittest -v test_caseup
```

测试使用临时数据库，覆盖参考解、反例、SQL 只读限制、Case 数据、检索、面试、隐私与岗位变动。依赖在 `requirements.txt`。外部站点不在自动化可用性保证内。

## 许可

项目代码和自编练习按 MIT 许可发布。第三方网页、商标、招聘信息和外部题目各归原权利人所有。仅提供索引，不包含已购资料、个人简历或本地数据库。
