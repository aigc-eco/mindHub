import { ensureSvgPresentation } from './ensureSvgPresentation.ts'
import { HTML_REPORT_STYLES } from './htmlReportStyles.ts'

/**
 * Split assistant markdown into plain text and inline visualization embeds.
 *
 * Convention: a complete block looks like
 *   <div data-embed="visualization">…fragment…</div>
 * Incomplete (streaming) opens become a pending skeleton; only closed blocks
 * are handed to an iframe. Embeds inside fenced code or inline backticks are
 * left alone (prose like `` `<div data-embed="visualization">` `` must not
 * become a forever-pending skeleton).
 */

export type EmbeddedVisualizationSegment =
  | { type: 'markdown'; key: string; text: string }
  | { type: 'visualization'; key: string; html: string }
  | { type: 'pending'; key: string }

const FENCE_RE = /```[\s\S]*?```|~~~[\s\S]*?~~~/g
/** Inline `...` spans; skips fenced blocks already covered by FENCE_RE. */
const INLINE_CODE_RE = /`[^`\n]+`/g
const EMBED_ATTR_RE = /\bdata-embed\s*=\s*(["']?)visualization\1/i

/** Ranges that must not be treated as live embeds (fences + inline code). */
function codeFenceRanges(source: string): Array<{ start: number; end: number }> {
  const ranges: Array<{ start: number; end: number }> = []
  FENCE_RE.lastIndex = 0
  let match: RegExpExecArray | null
  while ((match = FENCE_RE.exec(source)) !== null) {
    ranges.push({ start: match.index, end: match.index + match[0].length })
  }
  INLINE_CODE_RE.lastIndex = 0
  while ((match = INLINE_CODE_RE.exec(source)) !== null) {
    const start = match.index
    const end = start + match[0].length
    if (!ranges.some((range) => start >= range.start && end <= range.end)) {
      ranges.push({ start, end })
    }
  }
  return ranges
}

function inRanges(index: number, ranges: Array<{ start: number; end: number }>): boolean {
  return ranges.some((range) => index >= range.start && index < range.end)
}

function findDivOpenBefore(source: string, attrIndex: number, floor: number): number {
  const slice = source.slice(floor, attrIndex + 1)
  const local = slice.toLowerCase().lastIndexOf('<div')
  if (local < 0) return -1
  return floor + local
}

function findTagClose(source: string, from: number): number {
  return source.indexOf('>', from)
}

/**
 * Match a balanced </div> for an open <div…>, counting nested div depth.
 * Returns the index just past the closing tag, or -1 if incomplete.
 */
export function findBalancedDivEnd(source: string, openEnd: number): number {
  let depth = 1
  let i = openEnd + 1
  const lower = source.toLowerCase()
  while (i < source.length && depth > 0) {
    const nextOpen = lower.indexOf('<div', i)
    const nextClose = lower.indexOf('</div', i)
    if (nextClose < 0) return -1
    if (nextOpen >= 0 && nextOpen < nextClose) {
      const openGt = findTagClose(source, nextOpen)
      if (openGt < 0) return -1
      if (source.slice(nextOpen, openGt + 1).endsWith('/>')) {
        i = openGt + 1
        continue
      }
      depth += 1
      i = openGt + 1
      continue
    }
    const closeGt = findTagClose(source, nextClose)
    if (closeGt < 0) return -1
    depth -= 1
    i = closeGt + 1
  }
  return depth === 0 ? i : -1
}

function pushMarkdown(
  segments: EmbeddedVisualizationSegment[],
  text: string,
  key: string,
): void {
  if (!text) return
  segments.push({ type: 'markdown', key, text })
}

/**
 * Split `source` into markdown / visualization / pending segments.
 * Trailing incomplete embed → pending. Complete embeds are extracted raw.
 */
export function splitEmbeddedVisualizations(source: string): EmbeddedVisualizationSegment[] {
  if (!source) return []

  const fences = codeFenceRanges(source)
  const segments: EmbeddedVisualizationSegment[] = []
  let cursor = 0
  let vizIndex = 0
  let searchFrom = 0

  while (searchFrom < source.length) {
    const attrMatch = source.slice(searchFrom).match(EMBED_ATTR_RE)
    if (!attrMatch || attrMatch.index === undefined) break

    const attrIndex = searchFrom + attrMatch.index
    if (inRanges(attrIndex, fences)) {
      searchFrom = attrIndex + attrMatch[0].length
      continue
    }

    const openStart = findDivOpenBefore(source, attrIndex, cursor)
    if (openStart < 0 || openStart < cursor) {
      searchFrom = attrIndex + attrMatch[0].length
      continue
    }

    const openGt = findTagClose(source, openStart)
    if (openGt < 0) {
      pushMarkdown(segments, source.slice(cursor, openStart), `md-${segments.length}`)
      segments.push({ type: 'pending', key: 'viz-pending' })
      return segments
    }
    if (attrIndex > openGt) {
      searchFrom = attrIndex + attrMatch[0].length
      continue
    }

    pushMarkdown(segments, source.slice(cursor, openStart), `md-${segments.length}`)

    const end = findBalancedDivEnd(source, openGt)
    if (end < 0) {
      segments.push({ type: 'pending', key: 'viz-pending' })
      return segments
    }

    const block = source.slice(openStart, end)
    const inner = extractEmbedInnerHtml(block)
    segments.push({
      type: 'visualization',
      key: `viz-${vizIndex++}`,
      html: inner || block,
    })
    cursor = end
    searchFrom = end
  }

  pushMarkdown(segments, source.slice(cursor), `md-${segments.length}`)
  return segments.length > 0 ? segments : [{ type: 'markdown', key: 'md-0', text: source }]
}

/** Strip the outer data-embed wrapper; keep the fragment body. */
export function extractEmbedInnerHtml(block: string): string {
  const openGt = block.indexOf('>')
  if (openGt < 0) return block
  const close = block.toLowerCase().lastIndexOf('</div')
  if (close < 0) return block.slice(openGt + 1)
  return block.slice(openGt + 1, close).trim()
}

export function hasEmbeddedVisualizationMarker(source: string): boolean {
  if (!source || !/\bdata-embed\s*=\s*(["']?)visualization\1/i.test(source)) return false
  return splitEmbeddedVisualizations(source).some(
    (seg) => seg.type === 'visualization' || seg.type === 'pending',
  )
}

const VIZ_RESIZE_SCRIPT = `
<script>
(function () {
  function notify() {
    var h = Math.max(
      document.documentElement ? document.documentElement.scrollHeight : 0,
      document.body ? document.body.scrollHeight : 0
    );
    if (h > 0) {
      try { parent.postMessage({ type: 'weknora-viz-resize', height: h }, '*'); } catch (e) {}
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', notify);
  } else {
    notify();
  }
  window.addEventListener('load', notify);
  if (typeof ResizeObserver !== 'undefined' && document.body) {
    new ResizeObserver(notify).observe(document.body);
  }
  setTimeout(notify, 100);
  setTimeout(notify, 500);
  setTimeout(notify, 1500);
})();
<\/script>
`

const VIZ_BASE_STYLES = `
html, body {
  margin: 0;
  padding: 0;
  background: transparent;
  color: var(--color-text-primary, #1a1a1a);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.5;
}
body { padding: 4px 0; }
*, *::before, *::after { box-sizing: border-box; }
img, svg, canvas { max-width: 100%; height: auto; }
${HTML_REPORT_STYLES}
`

/** Wrap a content fragment for iframe srcdoc (scripts run inside the frame). */
export function buildVisualizationSrcdoc(fragment: string): string {
  const raw = fragment && fragment.trim() ? fragment : '<div></div>'
  // Model may omit fill=; attribute injection is the hard guarantee against black blocks.
  const body = ensureSvgPresentation(raw)
  return `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="color-scheme" content="light dark" />
<style>${VIZ_BASE_STYLES}</style>
</head>
<body>${body}${VIZ_RESIZE_SCRIPT}
</body>
</html>`
}
