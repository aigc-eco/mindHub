# Tables and Chart.js charts

**样式自包含：** HTML 表格/图表片段同样必须在顶部带上 `svg-host-styles.md` 中的 `<style>`（或等价内联样式）。不要假设宿主已定义 CSS 变量或 `.sr-only`。

## HTML tables

### When to use HTML table vs Markdown

| Scenario | Output |
|---|---|
| Simple data, no interaction | Markdown table in reply |
| Sort / filter / highlight / interaction | HTML table widget |
| ER diagram / DB schema | mermaid.js `erDiagram` (see svg-diagrams.md) |

### Table style rules

| Property | Value |
|---|---|
| `border-collapse` | `collapse` |
| Border | `0.5px solid var(--color-border-tertiary)` |
| Header background | `var(--color-background-secondary)` |
| Header font | 11px / 500 / uppercase / `letter-spacing: .06em` |
| Row hover | `var(--color-background-secondary)` |
| Cell padding | `9px 12px` |
| Column overflow | `table-layout: fixed` + explicit widths, or outer `overflow-x: auto` |

### Complete table template

```html
<div style="overflow-x: auto;">
  <h2 class="sr-only">描述表格内容</h2>
  <table style="width:100%; border-collapse:collapse; font-size:13px;">
    <thead>
      <tr>
        <th scope="col"
            style="padding:8px 12px; text-align:left; font-size:11px;
                   font-weight:500; text-transform:uppercase; letter-spacing:.06em;
                   color:var(--color-text-tertiary);
                   background:var(--color-background-secondary);
                   border-bottom:0.5px solid var(--color-border-secondary);">
          Column header
        </th>
      </tr>
    </thead>
    <tbody>
      <tr onmouseover="this.style.background='var(--color-background-secondary)'"
          onmouseout="this.style.background=''">
        <td style="padding:9px 12px;
                   border-bottom:0.5px solid var(--color-border-tertiary);">
          Cell value
        </td>
      </tr>
    </tbody>
  </table>
</div>
```

## Chart.js charts

### Loading

```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
  new Chart(document.getElementById('myChart'), { ... });
</script>
```

Load the UMD bundle first (sets `window.Chart`), then use a plain `<script>` — not `type="module"`. Multiple charts each need unique IDs (`chart1`, `chart2`, ...).

### Canvas container

Height goes on the outer `<div>`, never on `<canvas>` itself:

```html
<div style="position: relative; width: 100%; height: 280px;">
  <canvas id="myChart"
          role="img"
          aria-label="描述图表主要信息">
    Text fallback: Q1: $12M, Q2: $19M
  </canvas>
</div>
```

Horizontal bar height formula: `height = bar_count × 40 + 80` px.

### Chart.js options pattern

```js
options: {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false }  // disable default legend, use HTML custom
  },
  scales: {
    x: {
      ticks: { autoSkip: false, maxRotation: 45 }  // show all labels when ≤12 categories
    },
    y: {
      min: dataMin * 0.9,  // prevent clipping on bubble/scatter
      max: dataMax * 1.1
    }
  }
}
```

### Custom HTML legend (required)

Always replace Chart.js default legend with an HTML legend:

```html
<div style="display:flex; flex-wrap:wrap; gap:16px; font-size:12px;
            margin-bottom:8px; color:var(--color-text-secondary);">
  <span style="display:flex; align-items:center; gap:4px;">
    <span style="width:10px; height:10px; border-radius:2px;
                 background:#3266ad;"></span>
    Revenue 65%
  </span>
  <span style="display:flex; align-items:center; gap:4px;">
    <span style="width:10px; height:10px; border-radius:2px;
                 background:#73726c;"></span>
    Cost 35%
  </span>
</div>
```

### Chart.js color rules

- Canvas can't parse CSS variables — use **hardcoded hex colors** in Chart.js
- Don't rely on color alone to distinguish series — add `borderDash`, point shapes, or fill patterns
- Negative currency formatter: `(v) => (v < 0 ? '-' : '') + '$' + Math.abs(v) + 'M'`

### Complete bar chart example

```html
<div style="display:flex; flex-wrap:wrap; gap:16px; font-size:12px;
            margin-bottom:8px; color:var(--color-text-secondary);">
  <span style="display:flex; align-items:center; gap:4px;">
    <span style="width:10px; height:10px; border-radius:2px; background:#3266ad;"></span>
    Revenue
  </span>
</div>
<div style="position:relative; width:100%; height:280px;">
  <canvas id="chart1" role="img" aria-label="Q1-Q4 revenue bar chart">
    Q1: $12M, Q2: $19M, Q3: $8M, Q4: $15M
  </canvas>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
  new Chart(document.getElementById('chart1'), {
    type: 'bar',
    data: {
      labels: ['Q1','Q2','Q3','Q4'],
      datasets: [{
        label: 'Revenue',
        data: [12, 19, 8, 15],
        backgroundColor: '#3266ad'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { ticks: { autoSkip: false } } }
    }
  });
</script>
```
