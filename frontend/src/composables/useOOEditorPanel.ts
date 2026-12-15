import { inject, provide, ref, type InjectionKey, type Ref } from 'vue'
import { isOfficeFile, officeFileExt } from '@/utils/officeFiles'
import type { OOSelectionRef } from '@/utils/ooSelectionContext'

/** OO — OnlyOffice editor panel state shared across the chat view. */

export type OOEditorState = {
  filePath: string
  fileName: string
  fileExt: string
  sessionId: string
  /** resource:// handle — preferred over filePath when creating access grant */
  handle?: string
  /** Session temporary upload id — server resolves storage path; preferred for user attachments */
  attachmentId?: string
}

/** Minimal artifact/attachment shape for open helpers (avoids duplicating ext checks). */
export type OOOpenableFile = {
  file_name?: string | null
  source_path?: string | null
  handle?: string | null
  url?: string | null
  id?: string | null
}

export type { OOSelectionRef }

export type OOApplyHandler = (text: string, ref?: OOSelectionRef | null) => void

// Panel width persistence, same pattern as sandbox panel.
export const OO_PANEL_MIN_WIDTH = 360
export const OO_PANEL_MAX_WIDTH = 2400
// Ribbon groups (字体/样式/段落…) need ~960px+; 680 collapses most of Home.
export const OO_PANEL_DEFAULT_WIDTH = 1040
const OO_PANEL_WIDTH_KEY = 'oo_editor_panel_width'
/** Leave at least this much room for the chat column while dragging. */
const OO_PANEL_MIN_CHAT_WIDTH = 280

function clampWidth(w: number, allowFull = false): number {
  if (typeof window === 'undefined') return OO_PANEL_DEFAULT_WIDTH
  const dock = Number.parseFloat(
    getComputedStyle(document.documentElement).getPropertyValue('--assistant-dock-width'),
  ) || 0
  const minChat = allowFull ? 0 : OO_PANEL_MIN_CHAT_WIDTH
  const cap = Math.max(OO_PANEL_MIN_WIDTH, window.innerWidth - dock - minChat)
  return Math.min(OO_PANEL_MAX_WIDTH, cap, Math.max(OO_PANEL_MIN_WIDTH, Math.round(w)))
}

function loadWidth(): number {
  try {
    const raw = Number(localStorage.getItem(OO_PANEL_WIDTH_KEY))
    // Old default 680 crushed the ribbon; treat sub-900 as unset.
    if (!Number.isFinite(raw) || raw < 900) return OO_PANEL_DEFAULT_WIDTH
    return clampWidth(raw)
  } catch {
    return OO_PANEL_DEFAULT_WIDTH
  }
}

export type OOEditorPanelContext = {
  visible: Ref<boolean>
  editorState: Ref<OOEditorState | null>
  width: Ref<number>
  maximized: Ref<boolean>
  /** Selection sent from the OO 划词工具栏 / context menu into the chat composer */
  selectionRef: Ref<OOSelectionRef | null>
  /** Kept across send so rewrite/extend/translate can write back after the turn. */
  pendingWriteBack: Ref<OOSelectionRef | null>
  setWidth: (w: number) => void
  setMaximized: (next: boolean) => void
  setSelectionRef: (next: OOSelectionRef | null) => void
  clearSelectionRef: () => void
  setPendingWriteBack: (next: OOSelectionRef | null) => void
  clearPendingWriteBack: () => void
  /** Replace the remembered selection with AI text, then forcesave. */
  applySelectionText: (text: string, ref?: OOSelectionRef | null) => void
  /** OOEditorPanel registers the BroadcastChannel apply implementation. */
  registerApplyHandler: (fn: OOApplyHandler | null) => void
  /** Open a document in the OnlyOffice editor panel */
  open: (state: OOEditorState) => void
  close: () => void
  /** Open an office artifact; returns true if handled (call sites stay thin). */
  tryOpenArtifact: (sessionId: string | undefined | null, file: OOOpenableFile, embeddedMode?: boolean) => boolean
  /** Open a session attachment in OO; returns true if handled. */
  tryOpenAttachment: (sessionId: string | undefined | null, file: OOOpenableFile, embeddedMode?: boolean) => boolean
}

const CHAT_OO_PANEL_KEY: InjectionKey<OOEditorPanelContext> = Symbol('chatOOPanel')

export function provideOOEditorPanel(): OOEditorPanelContext {
  const visible = ref(false)
  const editorState = ref<OOEditorState | null>(null)
  const width = ref(loadWidth())
  const maximized = ref(false)
  const selectionRef = ref<OOSelectionRef | null>(null)
  const pendingWriteBack = ref<OOSelectionRef | null>(null)
  let widthBeforeMaximize = 0
  let applyHandler: OOApplyHandler | null = null

  const setWidth = (next: number) => {
    if (maximized.value) maximized.value = false
    width.value = clampWidth(next)
    try {
      localStorage.setItem(OO_PANEL_WIDTH_KEY, String(width.value))
    } catch { /* noop */ }
  }

  const setMaximized = (next: boolean) => {
    if (next === maximized.value) return
    if (next) {
      widthBeforeMaximize = width.value
      maximized.value = true
      width.value = clampWidth(window.innerWidth, true)
    } else {
      maximized.value = false
      width.value = clampWidth(widthBeforeMaximize || OO_PANEL_DEFAULT_WIDTH)
    }
  }

  const setSelectionRef = (next: OOSelectionRef | null) => {
    selectionRef.value = next
  }

  const clearSelectionRef = () => {
    selectionRef.value = null
  }

  const setPendingWriteBack = (next: OOSelectionRef | null) => {
    pendingWriteBack.value = next
  }

  const clearPendingWriteBack = () => {
    pendingWriteBack.value = null
  }

  const registerApplyHandler = (fn: OOApplyHandler | null) => {
    applyHandler = fn
  }

  const applySelectionText = (text: string, ref?: OOSelectionRef | null) => {
    applyHandler?.(text, ref)
  }

  let warmClearTimer: ReturnType<typeof setTimeout> | null = null
  /** Keep the iframe warm briefly so reopening the same file is instant. */
  const WARM_KEEP_MS = 90_000

  const open = (state: OOEditorState) => {
    if (warmClearTimer) {
      clearTimeout(warmClearTimer)
      warmClearTimer = null
    }
    editorState.value = state
    visible.value = true
  }

  const close = () => {
    visible.value = false
    selectionRef.value = null
    pendingWriteBack.value = null
    if (maximized.value) {
      maximized.value = false
      width.value = clampWidth(widthBeforeMaximize || width.value)
    }
    // Defer clearing editorState so a quick reopen reuses the live DocEditor.
    if (warmClearTimer) clearTimeout(warmClearTimer)
    warmClearTimer = setTimeout(() => {
      warmClearTimer = null
      if (!visible.value) {
        editorState.value = null
      }
    }, WARM_KEEP_MS)
  }

  const tryOpenArtifact = (
    sessionId: string | undefined | null,
    file: OOOpenableFile,
    embeddedMode = false,
  ): boolean => {
    const fileName = file.file_name || ''
    const filePath = file.source_path || file.handle || file.url || ''
    if (embeddedMode || !sessionId || !isOfficeFile(fileName) || !filePath) return false
    open({
      sessionId,
      filePath,
      fileName,
      fileExt: officeFileExt(fileName),
      handle: file.handle || file.url || '',
    })
    return true
  }

  const tryOpenAttachment = (
    sessionId: string | undefined | null,
    file: OOOpenableFile,
    embeddedMode = false,
  ): boolean => {
    const fileName = file.file_name || ''
    if (embeddedMode || !sessionId || !isOfficeFile(fileName) || !file.id) return false
    open({
      sessionId,
      filePath: '',
      fileName,
      fileExt: officeFileExt(fileName),
      attachmentId: String(file.id),
    })
    return true
  }

  const ctx: OOEditorPanelContext = {
    visible,
    editorState,
    width,
    maximized,
    selectionRef,
    pendingWriteBack,
    setWidth,
    setMaximized,
    setSelectionRef,
    clearSelectionRef,
    setPendingWriteBack,
    clearPendingWriteBack,
    applySelectionText,
    registerApplyHandler,
    open,
    close,
    tryOpenArtifact,
    tryOpenAttachment,
  }

  provide(CHAT_OO_PANEL_KEY, ctx)
  return ctx
}

export function useOOEditorPanel(): OOEditorPanelContext | null {
  return inject(CHAT_OO_PANEL_KEY, null)
}
