/** Structured selection handed from the OnlyOffice bridge plugin to chat. */

/** opinion = 用户自写修改意见（不预填 AI 指令）；其余为预设快捷。 */
export type OOSelectionAction = 'opinion' | 'ask' | 'explain' | 'rewrite' | 'extend' | 'translate'

export type OOSelectionPosition = {
  editorType?: string
  startPos?: number | null
  endPos?: number | null
  startPage?: number | null
  endPage?: number | null
  slideIndex?: number | null
  sheetName?: string | null
}

export type OOSelectionRef = {
  action: OOSelectionAction
  selectedText: string
  fileName: string
  fileExt: string
  sessionId: string
  editorType?: string
  position?: OOSelectionPosition
}

export const OO_AI_PLUGIN_GUID = 'asc.{7E8F9A0B-1C2D-4E5F-A6B7-C8D9E0F1A2B3}'
export const OO_AI_PLUGIN_SOURCE = 'weknora-oo-plugin'

/** Actions that replace the document selection with the model output. */
export const OO_WRITEBACK_ACTIONS: ReadonlySet<OOSelectionAction> = new Set([
  'rewrite',
  'extend',
  'translate',
])

const ACTION_LABEL: Record<OOSelectionAction, string> = {
  opinion: '写意见',
  ask: 'AI 搜索',
  explain: '解释',
  rewrite: '润色',
  extend: '扩写',
  translate: '翻译',
}

const ACTION_DEFAULT_PROMPT: Record<OOSelectionAction, string> = {
  // 空串：划词后不预填输入框，等用户自己写修改意见
  opinion: '',
  ask: '请基于下面的文档选区检索知识库并回答：',
  explain: '请解释下面的文档选区：',
  rewrite:
    '请润色下面的文档选区，保持原意与语气。只输出润色后的正文，不要解释、不要加标题、不要用 markdown 代码块或引号包裹。',
  extend:
    '请扩写下面的文档选区，保持风格一致。只输出扩写后的正文，不要解释、不要加标题、不要用 markdown 代码块或引号包裹。',
  translate:
    '请将下面的文档选区翻译成英文（若原文已是英文则译成中文）。只输出译文正文，不要解释、不要加标题、不要用 markdown 代码块或引号包裹。',
}

/** 发送时若用户未填字，opinion 的兜底说明（仅 outbound，不预填到输入框）。 */
export const OO_OPINION_FALLBACK_PROMPT =
  '请根据下面的文档选区给出具体修改意见；若需要改写，请直接给出修订后的正文。'

export function ooActionLabel(action: OOSelectionAction): string {
  return ACTION_LABEL[action] || action
}

export function ooDefaultPrompt(action: OOSelectionAction): string {
  return ACTION_DEFAULT_PROMPT[action] || ACTION_DEFAULT_PROMPT.ask
}

export function isOOWriteBackAction(action: OOSelectionAction): boolean {
  return OO_WRITEBACK_ACTIONS.has(action)
}

export function formatOOSelectionLocation(ref: OOSelectionRef): string {
  const parts: string[] = []
  const pos = ref.position || {}
  if (pos.slideIndex != null && Number.isFinite(Number(pos.slideIndex))) {
    parts.push(`幻灯片第 ${Number(pos.slideIndex) + 1} 页`)
  }
  if (pos.sheetName) parts.push(`工作表「${pos.sheetName}」`)
  if (pos.startPage != null || pos.endPage != null) {
    const a = pos.startPage != null ? pos.startPage : '?'
    const b = pos.endPage != null ? pos.endPage : a
    parts.push(a === b ? `第 ${a} 页` : `第 ${a}–${b} 页`)
  }
  if (pos.startPos != null && pos.endPos != null) {
    parts.push(`字符 ${pos.startPos}–${pos.endPos}`)
  }
  return parts.length ? parts.join('，') : '选中区域'
}

/** Build the text actually sent to the model, including location + quote. */
export function buildOOSelectionPrompt(ref: OOSelectionRef, userText: string): string {
  const quote = ref.selectedText.trim()
  const location = formatOOSelectionLocation(ref)
  const action = ooActionLabel(ref.action)
  let user = userText.trim() || ooDefaultPrompt(ref.action)
  if (!user && ref.action === 'opinion') {
    user = OO_OPINION_FALLBACK_PROMPT
  }
  return [
    `[文档选区 · ${action}]`,
    `文件：${ref.fileName || 'document'}`,
    `位置：${location}`,
    '选中原文：',
    '"""',
    quote,
    '"""',
    '',
    '用户要求：',
    user,
  ].join('\n')
}

/**
 * Pull the body we should paste back into OnlyOffice.
 * Prefer fenced code blocks when the model wraps the rewrite; otherwise strip
 * a few common wrappers and return plain text.
 */
export function extractOOWriteBackText(raw: string): string {
  const src = String(raw || '').trim()
  if (!src) return ''

  const fence = src.match(/```(?:[\w-]+)?\s*\n?([\s\S]*?)```/)
  if (fence && fence[1] && fence[1].trim()) {
    return fence[1].replace(/\n+$/, '').replace(/^\n+/, '')
  }

  let text = src
  // Drop a leading "润色结果：" style label on the first line.
  text = text.replace(/^(?:润色|扩写|翻译|改写)(?:后|结果)?[:：]\s*/u, '')
  // Strip wrapping quotes if the whole answer is quoted.
  if (
    (text.startsWith('"') && text.endsWith('"')) ||
    (text.startsWith('“') && text.endsWith('”')) ||
    (text.startsWith('「') && text.endsWith('」'))
  ) {
    text = text.slice(1, -1).trim()
  }
  return text
}

export function ooPluginConfigUrl(): string {
  // Bust OO plugin cache when version changes (config.json version field).
  return `${window.location.origin}/oo-plugins/weknora-ai-bridge/config.json?v=1.2.0`
}
