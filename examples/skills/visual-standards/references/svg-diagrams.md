# 构图细则与示例

**先读** `SKILL.md` 通则与 `svg-host-styles.md`。本文件把通则落到可执行尺寸，并给少量示例（示例服从通则，不是独立图种说明书）。

---

## 通则细则

### 画布与网格

- 宽固定 **680**；内容区约 x=24–656  
- `H` 由内容决定：`max(底边) + 24`  
- 同行：`Σw + (n-1)×gap ≤ 600`，`gap ≥ 12`  
- 层距 ≥ 36（树状层级建议 ≥ 44）  
- 同级 > 4：分行 / 纵向 / 拆图，禁止硬挤一行  

节点宽高经验：

```
w = clamp(汉字数 × 11 + 20, 56, 120)
单行 h ≈ 30；双行 h ≈ 42；rx = 4
```

### 连线

- 正交（横竖），对接边中点  
- `arr` / `arr-dash` / `leader` 语义见 SKILL  
- 所有 path/line：`fill="none"`  
- defs 里箭头 marker 的 stroke 写死颜色（勿用 `context-stroke`）  

```svg
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
          markerWidth="5" markerHeight="5" orient="auto-start-reverse">
    <path d="M2 1L8 5L2 9" fill="none" stroke="#5c5c5c"
          stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>
  </marker>
</defs>
```

### 节点

`c-*` 挂在**直接包含** `rect` 的 `<g>` 上。

```svg
<g class="node c-teal">
  <rect x="40" y="40" width="72" height="30" rx="4"/>
  <text class="th" x="76" y="55" text-anchor="middle" dominant-baseline="central">提交</text>
</g>
```

### 决策菱形（流程需要时）

约 72×48；出口用 `ts` 标「是/否」等；驳回/返回优先 `arr-dash`。

---

## 示例（通则的应用）

每个示例都假设片段顶部已嵌入 `svg-host-styles.md` 的完整 `<style>`，并包在 `<div data-embed="visualization">` 里。下面只展示 SVG 结构要点。

### 例 A：顺序流程（横向）

通则：同层对齐、间隙均匀、主路径实线。

```svg
<svg width="100%" viewBox="0 0 680 120" role="img">
  <title>三步审批</title>
  <desc>提交 → 复核 → 终审</desc>
  <!-- defs: arrow -->
  <g class="node c-teal">
    <rect x="80" y="40" width="88" height="40" rx="4"/>
    <text class="th" x="124" y="54" text-anchor="middle" dominant-baseline="central">提交</text>
    <text class="ts" x="124" y="68" text-anchor="middle" dominant-baseline="central">填表</text>
  </g>
  <line x1="168" y1="60" x2="236" y2="60" class="arr" marker-end="url(#arrow)"/>
  <g class="node c-purple">
    <rect x="236" y="40" width="88" height="40" rx="4"/>
    <text class="th" x="280" y="54" text-anchor="middle" dominant-baseline="central">复核</text>
    <text class="ts" x="280" y="68" text-anchor="middle" dominant-baseline="central">主管</text>
  </g>
  <line x1="324" y1="60" x2="392" y2="60" class="arr" marker-end="url(#arrow)"/>
  <g class="node c-gray">
    <rect x="392" y="40" width="88" height="40" rx="4"/>
    <text class="th" x="436" y="54" text-anchor="middle" dominant-baseline="central">终审</text>
    <text class="ts" x="436" y="68" text-anchor="middle" dominant-baseline="central">通过/驳回</text>
  </g>
</svg>
```

### 例 B：结构树 / 分类（防重叠）

通则：分层；同级多则分行；横切概念侧置 + 虚线。

```
根居中
一级 5 类 → 上行 3 + 下行 2，不要 5 等分挤一行
叶子挂在各类正下方，统一偏窄、多用 c-gray
「经验知识」这类横切节点：右侧或底层，arr-dash 连到相关类
```

### 例 C：泳道（多角色）

通则：按角色分行（几何分层），步骤落在对应行；跨行正交折线。

```
左列宽 ~60，角色名 tc/ts
每行高 ≥ 56，行间 leader 分隔
同行步骤间隙 ≥ 12；跨泳道用折线，不斜穿文字
```

### 例 D：时序（交互顺序）

通则：参与者同层对齐；时间用纵向位置表达；生命线 leader；请求实线、返回虚线。

```
顶排 actor → 各中心向下 leader
消息自上而下，行距 ≥ 28
请求 arr；返回 arr-dash；方法名用 ts 标在线上方
参与者过多：缩小节点或拆图
```

### 例 E：嵌套结构框

通则：外框包含内块，padding ≥ 12，最多 2–3 层；内外 `rx` 外大内小（如 12 / 4）。

---

## 其它输出

- 循环过程：用 HTML Stepper，不要圆环硬排  
- ER 表关系：可用 mermaid `erDiagram`（字号保持克制）  
- 表 / Chart.js / 地图：见 `tables-charts.md`、`geo-maps.md`，同样遵守「清晰、自包含」  
