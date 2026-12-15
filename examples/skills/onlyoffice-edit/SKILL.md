---
name: onlyoffice-edit
description: >
  产出或修改 Word（docx）。新建正规报告/公文式 Word：本 skill 的 scripts/render_gbt_docx.py（GB/T 9704，lib_gbt9704.py）。
  改已有文件：replace_selection.py 等。OnlyOffice Document Builder 仅在本地脚本不够时用模板兜底。
  用户要调研报告 docx、公文式排版、划词改写、替换原文时使用。
---

# onlyoffice-edit（独立 skill：国标新建 + 定点改稿）

本目录自带 GB/T 9704 渲染（与 gongwen 同源的 `lib_gbt9704.py` 副本），**不依赖**去调别的 skill 才能出正规 docx。

| 意图 | 本 skill 脚本 |
|------|----------------|
| 新建正规 docx（调研/报告/公文式正文） | `scripts/render_gbt_docx.py` |
| 改已有 docx | `scripts/replace_selection.py` 等 |
| 按页 / 面板选区 | `scripts/docbuilder/` 模板 → OO |

禁止 Agent 自写 `render_*.py` 排版；改版式规则先改 `lib_gbt9704.py` 与 `references/format-gbt9704.md`。

---

## 路径 A — 新建正规 docx（主路）

1. 检索、整理，写成 Markdown（可用 `#` 标题、`## 一、`、`一、`、管道表；公文可加 `【版头】`/`【落款】`）
2. 渲染：

```bash
# 调研/分析报告等：只要正文国标，不要红头
python scripts/render_gbt_docx.py \
  -i /workspace/tmp/report.md \
  -o /workspace/output/report.docx \
  --style none

# 正式公文红头/白头
python scripts/render_gbt_docx.py -i draft.md -o out.docx --style hongtou   # 或 baitou
```

3. 脚本按 GB/T 9704 排页边距、仿宋/黑体/楷体层次、首行缩进、页码等；保存后若正文仍残留 `**` / `#` 等 Markdown，**非 0 退出并删除坏文件**。
4. 成功后再把 `/workspace/output/*.docx` 交给用户。

版式细则：`references/format-gbt9704.md`。

---

## 路径 B — 改已有 docx

```bash
python scripts/find_text.py --file … --text "选中原文"
python scripts/replace_selection.py \
  --file … --old … --new … \
  --out /workspace/output/edited.docx [--index N]
```

另有：`insert_after.py` / `delete_selection.py` / `add_comment.py` / `list_outline.py`。  
见 `references/positioning.md`。

---

## 路径 C — OnlyOffice（能力升级）

仅当 A/B 不够（按页、编辑器选区，且有 docbuilder 模板）时：

```bash
curl -sS -X POST "http://onlyoffice/docbuilder/from-file" \
  -F 'params={"async":false}' \
  -F "file=@/path/to/filled_from_template.js"
```

Base：`http://onlyoffice`。见 `references/office-api.md`。

---

## 怎么选

| 用户意图 | 走 |
|----------|----|
| 写报告 / 必须正规 docx | **A** `render_gbt_docx.py` |
| 改已有一段话 | **B** |
| A/B 做不到的选区/按页 | **C** |

依赖：`requirements.txt`（`python-docx`）。结果一律 `/workspace/output/`。
