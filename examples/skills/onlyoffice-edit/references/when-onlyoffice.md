# 何时用哪条路径

| 目标 | 路径 |
|------|------|
| 新建正规 docx | **A** `render_gbt_docx.py`（本目录 `lib_gbt9704.py`） |
| 改已有原文 | **B** `replace_selection.py` 等 |
| 按页 / 面板选区 | **C** Document Builder 模板 |

不要为了「出 Word」去 curl OnlyOffice CreateFile，也不要自写排版脚本。
