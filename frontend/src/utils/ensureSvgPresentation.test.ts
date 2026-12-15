import assert from 'node:assert/strict'
import test from 'node:test'
import { ensureSvgPresentation } from './ensureSvgPresentation.ts'
import { buildVisualizationSrcdoc } from './embeddedVisualization.ts'
import { normalizeSvgForImgPreview } from './filePreview.ts'

test('ensureSvgPresentation injects fill/stroke on bare rect', () => {
  const src = '<svg viewBox="0 0 100 40"><rect x="0" y="0" width="80" height="30" rx="4"/></svg>'
  const out = ensureSvgPresentation(src)
  assert.match(out, /fill:\s*#f5f5f5\s*!important/)
  assert.match(out, /stroke:\s*#e8e8e8\s*!important/)
  assert.match(out, /fill="#f5f5f5"/)
})

test('ensureSvgPresentation infers c-teal from nearby class', () => {
  const src =
    '<svg><g class="node c-teal"><rect x="0" y="0" width="40" height="20"/></g></svg>'
  const out = ensureSvgPresentation(src)
  assert.match(out, /fill:\s*#ccfbf1\s*!important/)
  assert.match(out, /stroke:\s*#0d9488\s*!important/)
})

test('ensureSvgPresentation inline style beats class CSS var that would go black', () => {
  const src = `<div><style>
svg .node > rect { fill: var(--missing); }
</style>
<svg><g class="node c-gray"><rect x="0" y="0" width="40" height="20"/></g></svg></div>`
  const out = ensureSvgPresentation(src)
  assert.match(out, /style="[^"]*fill:\s*#f3f4f6\s*!important/)
})

test('ensureSvgPresentation keeps non-black existing fill via style', () => {
  const src = '<svg><rect fill="#fff" stroke="#000" x="0" y="0" width="1" height="1"/></svg>'
  const out = ensureSvgPresentation(src)
  assert.match(out, /fill:\s*#fff\s*!important/)
  assert.doesNotMatch(out, /fill:\s*#f5f5f5/)
})

test('ensureSvgPresentation fills bare text and lines', () => {
  const src =
    '<svg><text x="1" y="2">A</text><line x1="0" y1="0" x2="10" y2="0"/></svg>'
  const out = ensureSvgPresentation(src)
  assert.match(out, /<text[^>]*fill:\s*#1a1a1a\s*!important/)
  assert.match(out, /<line[^>]*fill:\s*none\s*!important/)
  assert.match(out, /<line[^>]*stroke:\s*#5c5c5c\s*!important/)
})

test('buildVisualizationSrcdoc always patches bare shapes', () => {
  const doc = buildVisualizationSrcdoc(
    '<svg viewBox="0 0 10 10"><rect width="10" height="10"/></svg>',
  )
  assert.match(doc, /fill:\s*#f5f5f5\s*!important/)
})

test('normalizeSvgForImgPreview patches fills even when size already absolute', () => {
  const src =
    '<svg width="100" height="40" viewBox="0 0 100 40"><rect x="0" y="0" width="80" height="30"/></svg>'
  const out = normalizeSvgForImgPreview(src)
  assert.match(out, /fill:\s*#f5f5f5\s*!important/)
})
