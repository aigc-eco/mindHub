# 定位与格式

## 为什么不用「页码」当主键

`.docx` 是流式文档。页码由 Word / OnlyOffice **排版引擎**计算，不写死在 OOXML 里。  
`python-docx`（含 1.2.0）**没有**稳定的「打开第 N 页」API。

因此本 skill 的替换主键是：

1. **选中原文**（必选）
2. 段落上下文 / 命中序号（原文重复时）
3. OO 插件提供的页码（仅提示，写入日志或向用户确认）

## 替换时如何保格式

错误写法：

```python
paragraph.text = new_text  # clear() + 单一 run，粗体/链接等丢失
```

`replace_selection.py` 的策略：

1. 用段落（或单元格）拼出的 `paragraph.text` 做子串匹配
2. 若匹配落在单个 `run` 内：只改该 `run.text`
3. 若跨多个 run：把新文本写入**第一个**参与匹配的 run，清空后续参与 run 的文本（保留其元素，避免破坏结构）；格式近似于首 run

跨超链接、域代码、嵌套内容控件的极端情况可能需人工或下探 XML；脚本会报错而不是静默毁掉文档。

## 表格

`document.tables` **不含**嵌套表。脚本会递归遍历单元格段落。正文 `document.paragraphs` 与表内段落都会搜。

## 批注（1.2.0）

`Document.add_comment(runs, text=..., author=...)` 要求锚在 run 边界上。  
`add_comment.py` 在匹配成功后对涉及的 runs 调用；失败时说明原因，不要强行改 XML。
