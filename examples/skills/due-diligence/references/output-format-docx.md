# Word 引擎说明

> **排版验收以 `output-format-gbt9704.md` 为准**（GB/T 9704-2012）。  
> 文面内容以 `output-style.md` 为准。  
> 定版结论摘要见 `SKILL.md`「Word 定版结论」。  
> docx **由本仓库脚本写出**；排版问题先改 `scripts/render_report_docx.py`。

## 渲染

```bash
python scripts/render_report_docx.py --dir <输出目录>
```

依赖：同一目录下已有符合 `output-style.md` 的 `04_report.md`（含【封面】/【落款】、表题、规范编号）。

## 禁止

- Markdown 管道伪表、雅黑正文、autofit 乱列宽  
- 用表格 / 悬挂缩进排 `1. 2.`  
- 封面放「出具单位」；章章分页；目录与封面粘页  
- 页眉简称 / 报告标题 / 出具单位硬编码某一客户  
- 套红头山寨公文；三级条款整段加粗；数字包 `**`  
- 把真实客户样例写进 `scripts/*.py`（样例只用 `references/examples/` 占位骨架）  

## 自检（打开 docx）

1. 第 1 页 = 封面（无出具单位、无目录）  
2. 第 2 页 = 目录（无正文）  
3. 第 3 页起 = 「一、」起自然连排  
4. 「关键发现」等 `1.`：仿宋、不加粗、左空二字  
5. 每表有表题；页眉简称来自证券简称/short_name，非写死  

对照 `output-format-gbt9704.md` 第八节勾选。  
