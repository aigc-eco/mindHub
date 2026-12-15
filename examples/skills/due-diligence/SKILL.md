---
name: due-diligence
description: 企业尽调报告写作与风险评分。用户要做尽职调查、DD 报告、财务/法律/舆情核查、风险灯号或证据链尽调时使用。按 Document→分析→评分→Writer 流程执行；红灯缺失字段禁止推断补全。
---

# 尽调报告写作（Due Diligence）

把尽调做成**可审计的结构化流程**：先抽字段与证据，再计算与定性，再评分，最后写报告。  
禁止「没有证据的风险结论」。

设计依据：内部《尽调报告写作系统 — 完整设计文档》（`dd_system_light.html`）。本 skill 是可执行摘要；细表在 `references/`。

---

## 何时使用

- 用户要：尽调 / DD / 尽职调查报告 / 投资核查 / 风险评分
- 需要：财务比率、法律合规、舆情、综合灯号、带证据链的结论

不要用本 skill 替代：单纯合同审查、与尽调无关的通用写作。

---

## 硬约束（必须遵守）

1. **证据链**：每条风险结论必须带 `evidence_id`（文件名 + 页码/行号，或外部查询时间戳）。无证据不得输出风险判断。
2. **红灯字段缺失**：见 `references/fields.md` 中「缺失影响=红灯」——必须中止该分析分支并明确报警，**禁止**用 LLM「合理推断」补全。
3. **一票否决**：如实控人失信被执行人等（见 `references/scoring.md`）→ 综合分归零级处理，执行摘要置顶。
4. **Writer 只读**：报告生成不得发明上游未给出的分数或事实。
5. **确定性计算**：财务比率优先跑 `scripts/calc_ratios.py`，不要口算。
6. **环境就绪（两条线）**：**① 沙箱已 install 本 skill**（包 + PDF 字体）；**② OnlyOffice 容器已挂公文字体**（预览 Word）。只配一边不够。细节见下节与 `references/fonts/README.md`。
7. **PDF 商业风 ≠ Word 公文风**：默认终稿 PDF 走 `render_report_pdf.py`（全集菜单、子集有则转；禁纯 CJK 字体丢数字）。Word 另走 GB/T。见 `output-format-pdf.md`。
8. **底稿零元话语**：禁止把 `<!-- -->` /「Writer 注意」写进交付 md。

### 版式根原则（先读这里，后面规范不得反着强制）

| 块 | 默认 | 原因 |
|----|------|------|
| **【封面】** | **要，只几栏** | 固定栏目 → Word **保证一页** |
| **【落款】** | **不要** | 落款易单独占一页；默认省略 |
| 目录 / 一～九 / 附件 | 按 output-style | 正文结构 |

**封面只许这些**（多一个不行）：`密级` + `# 文题` + `目标企业`、`证券代码`、`统一社会信用代码`、`报告性质`、`财务基准日`、`报告日期`。  
无「出具单位」；不要落款；不要往封面塞别的。

---

## 环境依赖（沙箱 skill ≠ OnlyOffice 容器）

记住两套环境，字体目录也不相同：

| # | 环境 | 前提 | 字体 / 包在哪 |
|---|------|------|----------------|
| **1** | **Agent 沙箱** | 工作区必须先 **`skill.install` 本 skill**，会话才能跑脚本 | `requirements.txt` + `install_deps.py` → skill 内 `references/fonts/`（进 snapshot） |
| **2** | **OnlyOffice 容器** | OO 独立 up；**不跑** skill 代码 | 宿主机 `deploy/onlyoffice/fonts-bin/` 挂载进 OO（**不 rebuild 镜像**） |

OO 有字体 ≠ 沙箱能出报告；skill 装好 ≠ OO 里仿宋不乱码。产物文件在两边之间传递，字体配置不共享。

本仓库安装层约定（见 `tenant_skill_install.go`）：

| 放哪 | 谁在 install 时跑 | 装什么 |
|------|-------------------|--------|
| **`requirements.txt`** | 安装 Agent：`uv pip install` 进 skill `.venv` | python-docx / reportlab / PyYAML |
| **`scripts/install_deps.py`** | 安装 Agent：识别 `install_dep*`，`--yes --all` | **PDF 字体 → `references/fonts/`** + 缺包补装 |
| **不要** `apt-get fonts-*` / 系统 `fc-cache` | 沙箱常无 root；PDF 按文件路径注册 | — |
| Word 仿宋/楷体/小标宋 | **OO 容器 / 本机 Word**（打开端） | docx 只写字体名；见 `deploy/onlyoffice/fonts/README.md` |

```bash
# ① 沙箱（skill.install 应已跑；补救）
uv pip install -r requirements.txt
python scripts/install_deps.py --yes --all
python scripts/check_env.py

# ② OnlyOffice（运维；与 skill 目录无关）
# 把仿宋/楷体等放入 <repo>/deploy/onlyoffice/fonts-bin/
# 再 force-recreate onlyoffice 容器
```

| 依赖 | 哪边 | 缺了会怎样 |
|------|------|------------|
| 本 skill 已 install | 沙箱 | 无脚本 / 无 venv，根本跑不了 |
| `python-docx` / `reportlab` / `PyYAML` | 沙箱 | ImportError |
| `references/fonts/NotoSansSC-*.otf` | 沙箱 | PDF 中文方框 |
| `fonts-bin` 仿宋/楷体/黑体… | **OO 容器** | OO 预览替换字体、版式跑偏 |

---

## 推荐执行流程

**六段式**（在原五段上强制加上数据/格式门禁；未通过校验不得交稿）：

```text
获取数据 → 抽取 → 计算 → 分析 → 输出 → 校验
  (0)        (1)     (2)     (3)     (4)     (5)
                         ↑ 数据检查（可重复）      ↑ 格式+数据
```

| 步 | 名称 | 做什么 | 是否落中间文件 |
|----|------|--------|----------------|
| 0 | 获取数据 | 知识库/附件/用户补充；外部 API 能查则查，不能则标「未查询」 | **要**：材料清单 |
| 1 | 抽取 | 按 `fields.md` 抽字段 + 页码/来源；红灯缺失则停并报警 | **要**：字段表 |
| 2 | 计算 | `calc_ratios.py` 等确定性指标与灯号 | **要**：比率 JSON/表 |
| 3 | 分析 | 定性/合规/评分汇总 → `risk_items[]` | **要**：风险项清单 |
| 4 | 输出 | 写 `{简称}_尽职调查报告.md` → 渲染同主名 PDF/Word | **要**：底稿 + 终稿 |
| 5 | **校验** | **数据检查** + **格式检查**（报告 md/docx） | 跑脚本；失败则回 1–4 修 |

### 数据检查（步 1–3 后、步 5 必跑）

```bash
python scripts/validate_artifacts.py --dir <输出目录> --skip-report   # 仅 JSON
```

检查：`01` 红灯缺失与 evidence、`02` 结构、`03` 黄红灯 evidence_ids / veto 与 risk_level。

### 格式检查（步 4 写出 md/docx 后必跑）

```bash
python scripts/validate_artifacts.py --dir <输出目录>          # JSON + 04_report.md
python scripts/validate_artifacts.py --dir <输出目录> --docx   # 再加 docx 定版结构
```

md 门禁含：**【封面】死栏**、`#` / `## 目录` / `## 一、`、表题、禁止数字 `**`、禁止 HTML 注释/备忘、禁止灯号用语；**不强制【落款】**。  
docx 门禁含：3 节 nextPage、封面无「出具单位」、无编号表、三级不加粗；**不强制文末落款**。

### 多主体适配

**能。** 本 skill 不绑定某一公司：换主体 = 换材料 + 换输出目录 + **由 Agent 按任务起文件名**。  
封面要素、页眉简称、报告标题一律来自当次 `*_尽职调查报告.md` / 风险 JSON，脚本零客户写死。

### 文件命名（禁止 00/01/02/03/04 流水号对外交付）

中间文件与终稿**都要可读**；由大模型按「主体简称 + 文档类型」生成，用户另有命名要求时以用户为准。

推荐（`scripts/artifact_paths.suggested_names`）：

| 角色 | 推荐文件名示例 |
|------|----------------|
| 资料清单 | `{简称}_资料清单.md` |
| 字段抽取 | `{简称}_字段抽取.json` |
| 财务比率 | `{简称}_财务比率.json` |
| 风险评分 | `{简称}_风险评分.json` |
| 报告底稿 | `{简称}_尽职调查报告.md` |
| 终稿 PDF | `{简称}_尽职调查报告.pdf` |
| 终稿 Word | `{简称}_尽职调查报告.docx` |

可选加日期：`{简称}_尽职调查报告_20261106.docx`。  
渲染/校验脚本按**角色通配**解析（兼容旧名 `04_report.*` 仅作迁移，**新任务禁止再用**）。

默认目录：`/workspace/output/dd/<主体简称>/` 或用户指定路径。

规则：

1. **每步完成先写文件，再进入下一步**；下一步只读上一步文件，不凭聊天记忆改数。
2. JSON **必须符合**对应 schema；每步 JSON 写完即跑数据检查；交稿前跑**完整校验**（含格式）。
3. 黄/红灯 `risk_items` 的 `evidence_ids` 不得为空。
4. 用户只要「口头结论」时，仍至少保留 `01`+`03`，否则无法复核。
5. 重跑某步时覆盖对应可读文件名；在资料清单中记重跑时间。
6. **终稿默认 PDF**；要 Word 再出同构 docx；文件名用 `{简称}_尽职调查报告.*`，**禁止** `04_report`。
7. **对外文面 + 公文式 Word 排版已固化**：见下节定版；`validate_artifacts.py` 未 OK **禁止**交付。
8. **校验失败不得跳过**：修产物后重跑校验直到 OK。

```text
① Document     → {简称}_字段抽取.json     → validate（数据）
② Financial    → {简称}_财务比率.json     → validate（数据）
③ Industry/Legal → {简称}_风险评分.json   → validate（数据）
④ Writer       → {简称}_尽职调查报告.md → pdf/docx（同主名）
⑤ Gate         → validate_artifacts.py --dir … [--docx] 必须 OK
```

读取顺序：本文件 → … → `report-outline.md` → **`output-style.md`** → 出 PDF 读 `output-format-pdf.md`；出 Word 读 **`output-format-gbt9704.md`**（及 `output-format-docx.md`）→ …

---

## 输入期望

向用户确认或从上下文收集：

| 项 | 说明 |
|----|------|
| 目标主体 | 企业全称 / 信用代码 |
| 材料 | 审计报告、年报、章程、股东名册等（知识库或会话附件） |
| 范围 | 财务 / 法律 / 业务 / 全量 |
| 外部数据 | 是否允许/已配置企查查·天眼查·裁判文书等；无则只做「材料内尽调」并标明局限 |

---

## 输出期望

1. **中间文件**（上表 00–03，必出）
2. **底稿** `{简称}_尽职调查报告.md`：符合 **`output-style.md`**
3. **默认终稿 PDF** 同主名；Word 按需同主名 docx
4. **风险汇总**与免责：见 scoring / output-style
5. **文件名**由 Agent 按任务生成；用户指定命名时覆盖推荐表

---

## 脚本

```bash
# 环境（首次 / 换沙箱；WeKnora install 应已跑过 install_deps）
python scripts/install_deps.py --yes --all
python scripts/check_env.py

python scripts/calc_ratios.py --input financials.json --weights-profile default

# 数据检查
python scripts/validate_artifacts.py --dir /workspace/output/dd/<简称>/ --skip-report

# 终稿（自动找目录内 *_尽职调查报告.md，输出同主名 pdf/docx）
python scripts/render_report_pdf.py --dir /workspace/output/dd/<简称>/
python scripts/render_report_docx.py --dir /workspace/output/dd/<简称>/
# 默认按风险 JSON 自动批注；关闭：--no-annotate

# 交稿门禁
python scripts/validate_artifacts.py --dir /workspace/output/dd/<简称>/ --docx
```

### Word 批注（两层）

| 能力 | 脚本 | 谁用 |
|------|------|------|
| **Agent 原语**（任意锚点） | `add_docx_comment.py` | Agent 自己选原文、写批注内容 |
| **风险批量** | `annotate_docx_comments.py` / `render --annotate` | 按黄红灯 JSON 自动挂 |

```bash
# Agent：先 dry-run 看命中，再落批注
python scripts/add_docx_comment.py --docx report.docx --anchor "资产负债率" --dry-run
python scripts/add_docx_comment.py --docx report.docx \
  --anchor "资产负债率" --comment "见年报附注；材料内核查" --out report.docx

# Agent：一次多条
# comments.json = [{"anchor":"…","comment":"…","index":0}, …]
python scripts/add_docx_comment.py --docx report.docx --batch comments.json --out report.docx

# 风险自动（也可 render_report_docx 默认带上）
python scripts/annotate_docx_comments.py --dir /workspace/output/dd/<简称>/
```

依赖 `python-docx≥1.2`。批注在审阅层，OnlyOffice/Word 可见，不进正文版心。

`financials.json` 常用字段：`revenue`, `cost`, `current_assets`, `current_liabilities`, `inventory`, `total_assets`, `total_liabilities`, `net_debt`, `ebitda`, `ebit`, `interest`, `ni`, `cfo`, `accounts_receivable`, `short_term_debt`, `interest_bearing_debt`, `revenue_by_year`（也支持部分中文键名）。

---

## Word 定版结论（GB/T · 必须遵守）

细节以 `references/output-format-gbt9704.md` 为准。这里是不可再拧的结论：

| 项 | 定版 |
|----|------|
| 分页 | **封面第 1 页、目录第 2 页、第 3 页起正文自然连排**；禁止章章分页、禁止附件再插分页 |
| 封面 | **只几栏 → 一页**（密级+文题+至多6键） |
| 落款 | **默认不要** |
| 一、 | 黑体三号，顶格左齐，**不加粗** |
| （一） | 楷体三号，顶格左齐，**不加粗** |
| 1. 条款 | 仿宋三号，**不加粗**；与正文同：**左空二字、回行顶格** |
| 禁止 | 表格冒充 `1.` 列表；悬挂缩进；对数字包 `**`；页眉简称写死客户名 |
| 表 | 必有 `表章-序　题名`；财务表「单位：万元」 |
| 页眉简称 | 通用解析：`short_name` → 证券简称 → 全称去后缀；**禁止**硬编码某一公司 |
| 报告标题 | 取自报告 md 的 `# ` 行；禁止脚本写死 |
| 文件名 | `{简称}_尽职调查报告.*`；禁止新交付 `04_report` |
| Skill 原则 | 脚本=通用引擎；任意公司可跑；事实与文件名由当次任务生成 |

```bash
python scripts/render_report_docx.py --dir <输出目录>
# 打开 {简称}_尽职调查报告.docx：封面 / 目录 / 正文三截
```

---

## 与 OnlyOffice / pptx

- **Word**：由本 skill 的 `render_report_docx.py` **直接写出**合格 docx；版式对错先查脚本与 `output-format-gbt9704.md`。可编辑回写可再配 OnlyOffice。
- **PPT**：可配合 `pptx` skill；勿在幻灯片新增无证据结论。
