# Skills 示例

本目录包含 Agent Skills 功能的示例。

## 目录结构

```
skills/
├── README.md              # 本文件
├── pptx.zip               # pptx 技能安装包（可直接上传）
├── pdf-processing/        # PDF 处理技能示例
│   ├── SKILL.md
│   ├── FORMS.md
│   └── scripts/
├── onlyoffice-edit/       # 独立：GB/T 新建 docx（render_gbt_docx）+ 划词改稿 + OO 兜底
│   ├── SKILL.md
│   ├── requirements.txt
│   ├── references/        # format-gbt9704.md 等
│   ├── scripts/           # lib_gbt9704 / render_gbt_docx / replace_*
│   └── evals/
├── pptx/                  # PPT 生成 / 编辑（pptxgenjs + check_bounds）
│   ├── SKILL.md
│   ├── package.json       # pptxgenjs
│   └── scripts/           # check_bounds / add_slide / clean
├── due-diligence/         # 企业尽调报告（字段/评分/证据链）
│   ├── SKILL.md
│   ├── requirements.txt   # pip（skill.install → uv pip）
│   ├── evals/
│   ├── references/        # fonts/：install_deps 下载 Noto；Word 开端另配
│   └── scripts/           # install_deps.py（install 钩子）/ check_env / render…
├── doc-proofread/         # 中文校对审查（GB/T 15834 + 文案排版指北）
│   ├── SKILL.md
│   ├── requirements.txt   # python-docx≥1.2（可选 Word 批注）
│   ├── evals/
│   ├── references/        # 规则速查 / 严重度
│   └── scripts/           # apply_findings_comments.py
├── gongwen-writing/       # 中国公文写作（文种 + 共用 GB/T 版式）
│   ├── SKILL.md
│   ├── evals/
│   └── references/        # wen-zhong / yongyu / format / genres/*
└── deep-research/         # 多源深度调研（web_search + web_fetch，BrowserSkill 兜底）
    ├── SKILL.md
    └── agents/
```

## 快速开始

### 运行 Demo

```bash
go run ./cmd/skills-demo/main.go
```

### 创建新 Skill

1. 在本目录创建新文件夹：

```bash
mkdir my-new-skill
```

2. 创建 `SKILL.md`：

```markdown
---
name: my-new-skill
description: Description of what this skill does and when to use it.
---

# My New Skill

Instructions for the agent...
```

3. 添加脚本（可选）：

```bash
mkdir my-new-skill/scripts
# 添加你的脚本
```

## 详细文档

完整文档请参阅：[Agent Skills 文档](../../website-docs/03-features/22-skills-sandbox.md)

## 示例：pdf-processing

这是一个功能完整的示例技能，展示了：

- **SKILL.md**: 包含 YAML frontmatter 的主文件
- **FORMS.md**: 补充参考文档
- **scripts/**: 可在沙箱中执行的 Python 脚本

### 技能描述

```yaml
name: pdf-processing
description: Extract text and tables from PDF files, fill forms, merge documents.
```

### 包含的脚本

| 脚本 | 功能 |
|------|------|
| `analyze_form.py` | 分析 PDF 表单字段 |
| `extract_text.py` | 从 PDF 提取文本 |

### 使用示例

Agent 会根据用户请求自动调用：

```
用户: "分析一下这个 PDF 表单有哪些字段"

Agent: 
  1. 识别匹配 pdf-processing 技能
  2. 调用 read_file(path="skill://pdf-processing/SKILL.md") 加载技能内容
  3. 调用 shell_exec(skill_name="pdf-processing", command=...) 执行 analyze_form.py
  4. 返回表单字段分析结果
```
