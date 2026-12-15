# 新建 vs 改稿

- **新建正规 docx**：必须用本 skill 的 `render_gbt_docx.py` + `lib_gbt9704.py`（GB/T 9704），不是临场 python-docx 手写排版。
- **改已有文件**：`replace_selection.py` 等定点脚本可以（也是 python-docx），因为不负责定版。

已删除的简易 `render_md_docx.py` 不要再恢复。
