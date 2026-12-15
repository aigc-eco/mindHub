/**
 * Host stylesheet for html-report-standards SVG/HTML widgets.
 *
 * The skill emits class names (t/ts/th/box/node/arr/c-*) that Claude Artifacts
 * hosts normally provide. WeKnora must inject the same rules into sandboxed
 * iframes (chat embeds + document preview), otherwise first-pass SVGs render
 * as solid black rects (SVG default fill) with unstyled text.
 */

export const HTML_REPORT_STYLES = `
/* --- html-report-standards host theme --- */
:root {
  --color-text-primary: #1a1a1a;
  --color-text-secondary: #5c5c5c;
  --color-text-tertiary: #8c8c8c;
  --color-text-info: #2563eb;
  --color-text-danger: #dc2626;
  --color-text-success: #16a34a;
  --color-text-warning: #d97706;
  --color-background-primary: #ffffff;
  --color-background-secondary: #f5f5f5;
  --color-background-tertiary: #fafafa;
  --color-border-primary: #1a1a1a;
  --color-border-secondary: #d0d0d0;
  --color-border-tertiary: #e8e8e8;
  --color-border-info: #93c5fd;
  --color-border-danger: #fca5a5;
  --color-border-success: #86efac;
  --color-border-warning: #fcd34d;
  --border-radius-md: 8px;
  --border-radius-lg: 12px;
  --font-sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", "PingFang SC", "Noto Sans SC", sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

@media (prefers-color-scheme: dark) {
  :root {
    --color-text-primary: #f0f0f0;
    --color-text-secondary: #b0b0b0;
    --color-text-tertiary: #888888;
    --color-text-info: #93c5fd;
    --color-text-danger: #fca5a5;
    --color-text-success: #86efac;
    --color-text-warning: #fcd34d;
    --color-background-primary: #1e1e1e;
    --color-background-secondary: #2a2a2a;
    --color-background-tertiary: #141414;
    --color-border-primary: #f0f0f0;
    --color-border-secondary: #555555;
    --color-border-tertiary: #3a3a3a;
  }
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

/* SVG text */
svg text.t,
svg .t {
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 400;
  fill: var(--color-text-primary);
}
svg text.ts,
svg .ts {
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 400;
  fill: var(--color-text-secondary);
}
svg text.th,
svg .th {
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 500;
  fill: var(--color-text-primary);
}

/* Bare shapes: use hex (not var) — invalid var() computes to black and
   overrides presentation attributes. Inline !important from ensureSvg wins. */
svg rect,
svg ellipse,
svg polygon {
  fill: #f5f5f5;
  stroke: #e8e8e8;
  stroke-width: 0.5;
}

/* Neutral frame / clickable node */
svg .box,
svg .node > rect,
svg .node > ellipse,
svg .node > path.shape {
  fill: #f5f5f5;
  stroke: #e8e8e8;
  stroke-width: 0.5;
}
svg .node {
  cursor: pointer;
}
svg .node:hover > rect,
svg .node:hover > ellipse {
  filter: brightness(0.96);
}

/* Arrows / leaders */
svg .arr {
  fill: none;
  stroke: var(--color-text-secondary);
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}
svg .leader {
  fill: none;
  stroke: var(--color-border-secondary);
  stroke-width: 0.5;
  stroke-dasharray: 3 3;
}

/* Color families — pastel fills + matching strokes (light) */
svg .c-purple > rect,
svg .c-purple > ellipse { fill: #ede9fe; stroke: #7c3aed; }
svg .c-teal > rect,
svg .c-teal > ellipse { fill: #ccfbf1; stroke: #0d9488; }
svg .c-coral > rect,
svg .c-coral > ellipse { fill: #ffedd5; stroke: #ea580c; }
svg .c-pink > rect,
svg .c-pink > ellipse { fill: #fce7f3; stroke: #db2777; }
svg .c-gray > rect,
svg .c-gray > ellipse { fill: #f3f4f6; stroke: #6b7280; }
svg .c-blue > rect,
svg .c-blue > ellipse { fill: #dbeafe; stroke: #2563eb; }
svg .c-green > rect,
svg .c-green > ellipse { fill: #dcfce7; stroke: #16a34a; }
svg .c-amber > rect,
svg .c-amber > ellipse { fill: #fef3c7; stroke: #d97706; }
svg .c-red > rect,
svg .c-red > ellipse { fill: #fee2e2; stroke: #dc2626; }

svg .c-purple .th,
svg .c-purple .t { fill: #5b21b6; }
svg .c-teal .th,
svg .c-teal .t { fill: #115e59; }
svg .c-coral .th,
svg .c-coral .t { fill: #9a3412; }
svg .c-pink .th,
svg .c-pink .t { fill: #9d174d; }
svg .c-gray .th,
svg .c-gray .t { fill: #374151; }
svg .c-blue .th,
svg .c-blue .t { fill: #1d4ed8; }
svg .c-green .th,
svg .c-green .t { fill: #166534; }
svg .c-amber .th,
svg .c-amber .t { fill: #92400e; }
svg .c-red .th,
svg .c-red .t { fill: #991b1b; }

svg .c-purple .ts { fill: #7c3aed; }
svg .c-teal .ts { fill: #0f766e; }
svg .c-coral .ts { fill: #c2410c; }
svg .c-pink .ts { fill: #be185d; }
svg .c-gray .ts { fill: #6b7280; }
svg .c-blue .ts { fill: #2563eb; }
svg .c-green .ts { fill: #16a34a; }
svg .c-amber .ts { fill: #d97706; }
svg .c-red .ts { fill: #dc2626; }

svg .c-purple .arr { stroke: #7c3aed; }
svg .c-teal .arr { stroke: #0d9488; }
svg .c-coral .arr { stroke: #ea580c; }
svg .c-pink .arr { stroke: #db2777; }
svg .c-gray .arr { stroke: #6b7280; }
svg .c-blue .arr { stroke: #2563eb; }
svg .c-green .arr { stroke: #16a34a; }
svg .c-amber .arr { stroke: #d97706; }
svg .c-red .arr { stroke: #dc2626; }

@media (prefers-color-scheme: dark) {
  svg .box,
  svg .node > rect,
  svg .node > ellipse {
    fill: #2a2a2a;
    stroke: #555555;
  }
  svg .c-purple > rect,
  svg .c-purple > ellipse { fill: #2e1065; stroke: #a78bfa; }
  svg .c-teal > rect,
  svg .c-teal > ellipse { fill: #134e4a; stroke: #2dd4bf; }
  svg .c-coral > rect,
  svg .c-coral > ellipse { fill: #7c2d12; stroke: #fb923c; }
  svg .c-pink > rect,
  svg .c-pink > ellipse { fill: #831843; stroke: #f472b6; }
  svg .c-gray > rect,
  svg .c-gray > ellipse { fill: #374151; stroke: #9ca3af; }
  svg .c-blue > rect,
  svg .c-blue > ellipse { fill: #1e3a8a; stroke: #60a5fa; }
  svg .c-green > rect,
  svg .c-green > ellipse { fill: #14532d; stroke: #4ade80; }
  svg .c-amber > rect,
  svg .c-amber > ellipse { fill: #78350f; stroke: #fbbf24; }
  svg .c-red > rect,
  svg .c-red > ellipse { fill: #7f1d1d; stroke: #f87171; }

  svg .c-purple .th, svg .c-purple .t { fill: #ddd6fe; }
  svg .c-teal .th, svg .c-teal .t { fill: #99f6e4; }
  svg .c-coral .th, svg .c-coral .t { fill: #fed7aa; }
  svg .c-pink .th, svg .c-pink .t { fill: #fbcfe8; }
  svg .c-gray .th, svg .c-gray .t { fill: #e5e7eb; }
  svg .c-blue .th, svg .c-blue .t { fill: #bfdbfe; }
  svg .c-green .th, svg .c-green .t { fill: #bbf7d0; }
  svg .c-amber .th, svg .c-amber .t { fill: #fde68a; }
  svg .c-red .th, svg .c-red .t { fill: #fecaca; }
}
`
