/**
 * Deterministic SVG presentation fix: bare shapes default to black fill.
 * Class-only CSS cannot be trusted in MD preview / sandboxed iframes.
 *
 * Presentation attributes lose to stylesheets; invalid `fill: var(--x)`
 * computes to initial black and overrides attributes. Inline
 * `style="fill:… !important"` wins over embed/host CSS.
 */

const NEUTRAL = { fill: '#f5f5f5', stroke: '#e8e8e8', text: '#1a1a1a' }
const LINE = { stroke: '#5c5c5c' }

const COLOR_BY_CLASS: Record<string, { fill: string; stroke: string; text: string }> = {
  'c-teal': { fill: '#ccfbf1', stroke: '#0d9488', text: '#115e59' },
  'c-purple': { fill: '#ede9fe', stroke: '#7c3aed', text: '#5b21b6' },
  'c-coral': { fill: '#ffedd5', stroke: '#ea580c', text: '#9a3412' },
  'c-pink': { fill: '#fce7f3', stroke: '#db2777', text: '#9d174d' },
  'c-gray': { fill: '#f3f4f6', stroke: '#6b7280', text: '#374151' },
  'c-blue': { fill: '#dbeafe', stroke: '#2563eb', text: '#1d4ed8' },
  'c-green': { fill: '#dcfce7', stroke: '#16a34a', text: '#166534' },
  'c-amber': { fill: '#fef3c7', stroke: '#d97706', text: '#92400e' },
  'c-red': { fill: '#fee2e2', stroke: '#dc2626', text: '#991b1b' },
}

const SHAPE_RE = /<(rect|ellipse|polygon|circle)(\s[^>]*?)(\s*\/?)>/gi
const LINE_RE = /<(line|polyline)(\s[^>]*?)(\s*\/?)>/gi
const PATH_RE = /<path(\s[^>]*?)(\s*\/?)>/gi
const TEXT_RE = /<text(\s[^>]*?)>/gi
const CLASS_COLOR_RE = /\b(c-(?:teal|purple|coral|pink|gray|blue|green|amber|red))\b/gi

function getAttr(attrs: string, name: string): string | null {
  const m = attrs.match(new RegExp(`\\b${name}\\s*=\\s*["']([^"']*)["']`, 'i'))
  return m ? m[1] : null
}

function isMissingOrBlackFill(fill: string | null): boolean {
  if (fill == null || fill.trim() === '') return true
  const v = fill.trim().toLowerCase()
  return v === '#000' || v === '#000000' || v === 'black' || v === 'currentcolor'
}

function inferColor(html: string, index: number): { fill: string; stroke: string; text: string } {
  const window = html.slice(Math.max(0, index - 500), index)
  let last: string | null = null
  CLASS_COLOR_RE.lastIndex = 0
  let m: RegExpExecArray | null
  while ((m = CLASS_COLOR_RE.exec(window))) {
    last = m[1].toLowerCase()
  }
  if (last && COLOR_BY_CLASS[last]) return COLOR_BY_CLASS[last]
  return NEUTRAL
}

function setAttr(attrs: string, name: string, value: string): string {
  const re = new RegExp(`\\s*\\b${name}\\s*=\\s*["'][^"']*["']`, 'i')
  if (re.test(attrs)) return attrs.replace(re, ` ${name}="${value}"`)
  return `${attrs} ${name}="${value}"`
}

/** Merge paint into style= so it beats stylesheets (including broken var()). */
function withPaintStyle(
  attrs: string,
  paint: { fill?: string; stroke?: string; strokeWidth?: string },
): string {
  let next = attrs || ''
  const styleMatch = next.match(/\sstyle\s*=\s*["']([^"']*)["']/i)
  const existing = styleMatch ? styleMatch[1] : ''
  const parts = existing
    .split(';')
    .map((s) => s.trim())
    .filter(Boolean)
    .filter((s) => !/^(fill|stroke|stroke-width)\s*:/i.test(s))

  if (paint.fill != null) parts.push(`fill: ${paint.fill} !important`)
  if (paint.stroke != null) parts.push(`stroke: ${paint.stroke} !important`)
  if (paint.strokeWidth != null) parts.push(`stroke-width: ${paint.strokeWidth} !important`)

  const styleValue = parts.join('; ')
  if (styleMatch) {
    next = next.replace(/\sstyle\s*=\s*["'][^"']*["']/i, ` style="${styleValue}"`)
  } else {
    next += ` style="${styleValue}"`
  }

  if (paint.fill != null) next = setAttr(next, 'fill', paint.fill)
  if (paint.stroke != null) next = setAttr(next, 'stroke', paint.stroke)
  if (paint.strokeWidth != null) next = setAttr(next, 'stroke-width', paint.strokeWidth)
  return next
}

/**
 * Ensure SVG shapes/text/lines never render as solid black when host CSS or
 * class-only &lt;style&gt; fails (common in MD preview / sandboxed iframes).
 */
export function ensureSvgPresentation(html: string): string {
  if (!html || !/<svg[\s>]/i.test(html)) return html

  let out = html.replace(SHAPE_RE, (_full, tag: string, attrs: string, close: string, offset: number) => {
    const color = inferColor(html, offset)
    const existingFill = getAttr(attrs, 'fill')
    const fill = isMissingOrBlackFill(existingFill) ? color.fill : (existingFill as string)
    const stroke = getAttr(attrs, 'stroke') || color.stroke
    const strokeWidth = getAttr(attrs, 'stroke-width') || '0.5'
    return `<${tag}${withPaintStyle(attrs, { fill, stroke, strokeWidth })}${close}>`
  })

  out = out.replace(LINE_RE, (_full, tag: string, attrs: string, close: string) => {
    return `<${tag}${withPaintStyle(attrs, {
      fill: 'none',
      stroke: getAttr(attrs, 'stroke') || LINE.stroke,
      strokeWidth: getAttr(attrs, 'stroke-width') || '1.25',
    })}${close}>`
  })

  out = out.replace(PATH_RE, (full, attrs: string, close: string, offset: number) => {
    const existingFill = getAttr(attrs, 'fill')
    const existingStroke = getAttr(attrs, 'stroke')
    const needsFill = existingFill == null
    const needsStroke = existingStroke == null
    if (!needsFill && !needsStroke) return full
    const color = inferColor(html, offset)
    return `<path${withPaintStyle(attrs, {
      fill: needsFill ? 'none' : undefined,
      stroke: needsStroke
        ? color.stroke === NEUTRAL.stroke
          ? LINE.stroke
          : color.stroke
        : undefined,
      strokeWidth: needsStroke ? '1.25' : undefined,
    })}${close}>`
  })

  out = out.replace(TEXT_RE, (_full, attrs: string, offset: number) => {
    const color = inferColor(html, offset)
    const existingFill = getAttr(attrs, 'fill')
    const fill = isMissingOrBlackFill(existingFill) ? color.text : (existingFill as string)
    return `<text${withPaintStyle(attrs, { fill })}>`
  })

  return out
}
