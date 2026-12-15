# 自包含样式

**黑块根因：** SVG 默认 `fill` 为黑。只写 class、元素上没有 `fill`/`stroke`，就会黑块。

## 强制

1. 每个 `rect` / `ellipse` / `polygon` 属性上写 `fill` + `stroke`  
2. 每个 `line` / 连接 `path`：`fill="none"` + `stroke`  
3. 每个 `text`：属性上写 `fill`（可加 font-size）  
4. 仍建议嵌入下方 `<style>` 作兜底，**不能代替**属性填色  

## 兜底样式（可粘贴）

```html
<style>
svg text { font-family: ui-sans-serif, system-ui, "PingFang SC", "Noto Sans SC", sans-serif; }
svg rect, svg ellipse, svg polygon { fill: #f5f5f5; stroke: #e8e8e8; stroke-width: 0.5; }
svg line, svg polyline { fill: none; stroke: #5c5c5c; stroke-width: 1.25; stroke-linecap: round; stroke-linejoin: round; }
</style>
```

调色板与完整规则见 `SKILL.md`。
