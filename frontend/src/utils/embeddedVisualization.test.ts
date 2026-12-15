import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildVisualizationSrcdoc,
  extractEmbedInnerHtml,
  findBalancedDivEnd,
  splitEmbeddedVisualizations,
} from './embeddedVisualization.ts'

test('splitEmbeddedVisualizations keeps plain markdown untouched', () => {
  const segs = splitEmbeddedVisualizations('hello **world**')
  assert.equal(segs.length, 1)
  assert.deepEqual(segs[0], { type: 'markdown', key: 'md-0', text: 'hello **world**' })
})

test('splitEmbeddedVisualizations extracts a complete embed and surrounding text', () => {
  const source = [
    '前言',
    '<div data-embed="visualization"><div class="box">图</div></div>',
    '后记',
  ].join('\n')
  const segs = splitEmbeddedVisualizations(source)
  assert.equal(segs.length, 3)
  assert.equal(segs[0].type, 'markdown')
  assert.equal(segs[1].type, 'visualization')
  assert.equal(segs[2].type, 'markdown')
  if (segs[1].type === 'visualization') {
    assert.match(segs[1].html, /class="box"/)
    assert.doesNotMatch(segs[1].html, /data-embed/)
  }
})

test('splitEmbeddedVisualizations yields pending for incomplete streaming open', () => {
  const segs = splitEmbeddedVisualizations('先看图\n<div data-embed="visualization"><div>半截')
  assert.equal(segs[segs.length - 1].type, 'pending')
  assert.equal(segs[0].type, 'markdown')
})

test('splitEmbeddedVisualizations ignores embeds inside fenced code', () => {
  const source = '示例：\n```html\n<div data-embed="visualization">x</div>\n```\n正文'
  const segs = splitEmbeddedVisualizations(source)
  assert.ok(segs.every((s) => s.type === 'markdown'))
  assert.ok(segs.some((s) => s.type === 'markdown' && s.text.includes('data-embed')))
})

test('splitEmbeddedVisualizations ignores embeds inside inline backticks', () => {
  const source =
    '之前的文件以 `<div data-embed="visualization">` 开头，不是合法 svg。\n\n' +
    '| 版本 | 格式 |\n| --- | --- |\n| 旧 | `<div data-embed>...<svg></svg></div>` |\n'
  const segs = splitEmbeddedVisualizations(source)
  assert.ok(segs.every((s) => s.type === 'markdown'), JSON.stringify(segs.map((s) => s.type)))
})

test('findBalancedDivEnd handles nested divs', () => {
  const open = '<div data-embed="visualization">'
  const body = '<div><div>a</div></div>'
  const close = '</div>'
  const source = open + body + close
  const openEnd = source.indexOf('>')
  const end = findBalancedDivEnd(source, openEnd)
  assert.equal(end, source.length)
})

test('extractEmbedInnerHtml strips wrapper', () => {
  const inner = extractEmbedInnerHtml(
    '<div data-embed="visualization">\n  <svg></svg>\n</div>',
  )
  assert.equal(inner, '<svg></svg>')
})

test('buildVisualizationSrcdoc wraps fragment and includes resize hook', () => {
  const doc = buildVisualizationSrcdoc('<canvas id="c"></canvas>')
  assert.match(doc, /<!DOCTYPE html>/)
  assert.match(doc, /<canvas id="c"><\/canvas>/)
  assert.match(doc, /weknora-viz-resize/)
})

test('buildVisualizationSrcdoc injects html-report SVG host classes', () => {
  const doc = buildVisualizationSrcdoc('<svg><text class="th">标题</text></svg>')
  assert.match(doc, /svg text\.th/)
  assert.match(doc, /\.c-teal > rect/)
  assert.match(doc, /\.node > rect/)
})
