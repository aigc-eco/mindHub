---
name: visual-standards
description: >
  可视化构图通则：任意 SVG/HTML 图结构清晰；禁止黑块（每个 rect/ellipse/polygon
  必须带显式 fill 与 stroke，不能只写 class）。适用于流程图、结构树、泳道、时序、
  架构图、审批/生产/业务流。触发：画图、流程图、架构图、泳道、时序、可视化、
  flowchart / diagram / architecture / visualize。对话内联用 data-embed。
---

# Visual standards

目标：任意图种结构清晰。  
**只按本文件出图。**

## 第一优先级：禁止黑块

SVG 默认 `fill` 是**黑色**。只写 `class="node c-teal"`、不写 `fill`/`stroke`，或样式没贴上 → 就是满屏黑块。

**硬性规则（比 class 更优先）：**

1. 每个 `<rect>` / `<ellipse>` / `<polygon>` **属性上**必须有 `fill="..."` 和 `stroke="..."`（以及 `stroke-width="0.5"`）  
2. 每个连接 `<path>` / `<line>` 必须有 `fill="none"` 和 `stroke="..."`  
3. 每个 `<text>` 必须有 `fill="..."`（可同时保留 `class="th"`）  
4. 下面的 `<style>` 仍要粘贴（暗色/统一感），但**不能代替**元素上的 fill/stroke  

调色板（直接抄到属性里）：

| 用途 | fill | stroke | 文字 fill |
|---|---|---|---|
| teal | `#ccfbf1` | `#0d9488` | `#115e59` |
| purple | `#ede9fe` | `#7c3aed` | `#5b21b6` |
| gray | `#f3f4f6` | `#6b7280` | `#374151` |
| blue | `#dbeafe` | `#2563eb` | `#1d4ed8` |
| green | `#dcfce7` | `#16a34a` | `#166534` |
| amber | `#fef3c7` | `#d97706` | `#92400e` |
| coral | `#ffedd5` | `#ea580c` | `#9a3412` |
| 中性底 | `#f5f5f5` | `#e8e8e8` | `#1a1a1a` |
| 线 | — | `#5c5c5c` | — |

## 构图通则

1. 先给每个节点 `(x,y,w,h)`，互不重叠；再 `H = max(y+h)+24`；再 `viewBox="0 0 680 H"`  
2. 字号：标题 11、副文 10、图注 9；单行高约 30，`rx="4"`  
3. 主路径实线；反馈/关联虚线（`stroke-dasharray="4 3"`）  
4. 每图 2–3 色；同级>4 分行或拆图  
5. 对话：一个 `<div data-embed="visualization">` 包住 style + svg  
6. 存 `.svg` 文件：根上绝对宽高（如 `width="680" height="340"`），不要只用 `width="100%"`  

## 每次粘贴的 `<style>`（兜底；仍须元素带 fill）

```html
<style>
svg text { font-family: ui-sans-serif, system-ui, "PingFang SC", "Noto Sans SC", sans-serif; }
svg rect, svg ellipse, svg polygon { fill: #f5f5f5; stroke: #e8e8e8; stroke-width: 0.5; }
svg line, svg polyline, svg .arr, svg .arr-dash { fill: none; stroke: #5c5c5c; stroke-width: 1.25; stroke-linecap: round; stroke-linejoin: round; }
svg .arr-dash { stroke-dasharray: 4 3; stroke-width: 1.1; }
svg .leader { fill: none; stroke: #d0d0d0; stroke-width: 0.5; stroke-dasharray: 3 3; }
</style>
```

## 正确节点写法（属性填色，不可省略）

```svg
<g>
  <rect x="80" y="32" width="88" height="40" rx="4"
        fill="#ccfbf1" stroke="#0d9488" stroke-width="0.5"/>
  <text x="124" y="46" text-anchor="middle" dominant-baseline="central"
        fill="#115e59" font-size="11" font-weight="500">提交</text>
  <text x="124" y="60" text-anchor="middle" dominant-baseline="central"
        fill="#0f766e" font-size="10">填表</text>
</g>
<line x1="168" y1="52" x2="236" y2="52"
      fill="none" stroke="#5c5c5c" stroke-width="1.25" marker-end="url(#arrow)"/>
```

## 最小完整示例

```html
<div data-embed="visualization">
<style>
svg text { font-family: ui-sans-serif, system-ui, "PingFang SC", "Noto Sans SC", sans-serif; }
svg rect, svg ellipse, svg polygon { fill: #f5f5f5; stroke: #e8e8e8; stroke-width: 0.5; }
svg line, svg .arr { fill: none; stroke: #5c5c5c; stroke-width: 1.25; stroke-linecap: round; }
</style>
<svg width="680" height="104" viewBox="0 0 680 104" role="img">
  <title>三步</title>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
            markerWidth="5" markerHeight="5" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="#5c5c5c"
            stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <rect x="80" y="32" width="88" height="40" rx="4" fill="#ccfbf1" stroke="#0d9488" stroke-width="0.5"/>
  <text x="124" y="52" text-anchor="middle" dominant-baseline="central" fill="#115e59" font-size="11" font-weight="500">提交</text>
  <line x1="168" y1="52" x2="236" y2="52" fill="none" stroke="#5c5c5c" stroke-width="1.25" marker-end="url(#arrow)"/>
  <rect x="236" y="32" width="88" height="40" rx="4" fill="#ede9fe" stroke="#7c3aed" stroke-width="0.5"/>
  <text x="280" y="52" text-anchor="middle" dominant-baseline="central" fill="#5b21b6" font-size="11" font-weight="500">复核</text>
  <line x1="324" y1="52" x2="392" y2="52" fill="none" stroke="#5c5c5c" stroke-width="1.25" marker-end="url(#arrow)"/>
  <rect x="392" y="32" width="88" height="40" rx="4" fill="#f3f4f6" stroke="#6b7280" stroke-width="0.5"/>
  <text x="436" y="52" text-anchor="middle" dominant-baseline="central" fill="#374151" font-size="11" font-weight="500">终审</text>
</svg>
</div>
```

## 出图前必问

1. 有没有**任何一个** rect 缺 `fill=`？有 → 会黑块，重写  
2. `H` / 绝对 width/height 是否按内容算过？  
3. 布局有无重叠？  
4. 是否只输出一个 embed？  

## 平台兜底（仍须按上面写 fill）

WeKnora 对话/预览会在渲染时给缺 `fill` 的形状自动补属性，避免产品内再出现黑块。  
导出到站外查看前，可跑：`python scripts/ensure_svg_fills.py -i your.md`  

