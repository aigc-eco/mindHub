<template>
  <div class="oo-editor-panel-clip">
    <aside
      class="oo-editor-panel"
      :class="{
        'is-loading': loading,
        'is-error': error !== null,
        'is-resizing': resizing,
        'is-fullscreen': context?.maximized.value,
      }"
      :style="{ width: panelWidthStyle }"
      role="complementary"
      :aria-label="editorState?.fileName || 'Document'"
    >
      <PanelResizeHandle
        v-if="context && !context.maximized.value"
        edge="left"
        :label="t('knowledgeStages.resizeDrawer')"
        :value="context.width.value"
        :min="OO_PANEL_MIN_WIDTH"
        :max="OO_PANEL_MAX_WIDTH"
        @start="startResize"
        @resize="resizePanel"
        @end="endResize"
      />

      <!-- Header -->
      <div class="oo-editor-panel__header">
        <div class="oo-editor-panel__title">
          <span class="oo-editor-panel__icon">📄</span>
          <span class="oo-editor-panel__filename">{{ editorState?.fileName || 'Document' }}</span>
          <span v-if="saving" class="oo-editor-panel__saving">保存中…</span>
        </div>
        <div class="oo-editor-panel__actions">
          <button
            type="button"
            class="oo-editor-panel__text-btn"
            :disabled="loading || !!error || saving"
            title="立即保存到服务器（另有约 3 秒自动保存）"
            @click="requestForceSave"
          >
            {{ saving ? '保存中…' : '保存' }}
          </button>
          <button
            type="button"
            class="oo-editor-panel__icon-btn"
            :title="context?.maximized.value ? t('common.exitFullscreen') : t('common.fullscreen')"
            :aria-label="context?.maximized.value ? t('common.exitFullscreen') : t('common.fullscreen')"
            :aria-pressed="!!context?.maximized.value"
            @click="toggleMaximize"
          >
            <t-icon :name="context?.maximized.value ? 'fullscreen-exit' : 'fullscreen'" size="16px" />
          </button>
          <button
            type="button"
            class="oo-editor-panel__icon-btn"
            :aria-label="t('common.close')"
            @click="handleClose"
          >
            <t-icon name="close" size="16px" />
          </button>
        </div>
      </div>

      <!-- Loading state -->
      <div v-if="loading" class="oo-editor-panel__status">
        <div class="oo-editor-panel__spinner" />
        <p class="oo-editor-panel__status-text">正在加载编辑器…</p>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="oo-editor-panel__status oo-editor-panel__status--error">
        <p class="oo-editor-panel__status-text">编辑器加载失败</p>
        <p class="oo-editor-panel__error-detail">{{ error }}</p>
        <button type="button" class="oo-editor-panel__retry-btn" @click="initEditor">重试</button>
      </div>

      <!-- OnlyOffice mounts an iframe inside this div -->
      <div class="oo-editor-panel__editor-wrap">
        <div
          ref="editorContainer"
          class="oo-editor-panel__editor"
        />
        <!-- 划词工具栏：浅色智脑风；主路径「写意见」= 自填修改意见 -->
        <div
          v-show="selBarVisible"
          class="oo-sel-bar"
          @mousedown.prevent
        >
          <button type="button" class="oo-sel-bar__btn oo-sel-bar__btn--main" @click="onSelAction('opinion')">
            写意见
          </button>
          <span class="oo-sel-bar__sp" aria-hidden="true" />
          <button type="button" class="oo-sel-bar__btn" @click="onSelAction('rewrite')">
            润色
          </button>
          <button type="button" class="oo-sel-bar__btn" @click="onSelAction('extend')">
            扩写
          </button>
          <button type="button" class="oo-sel-bar__btn" @click="onSelAction('translate')">
            翻译
          </button>
          <span class="oo-sel-bar__sp" aria-hidden="true" />
          <button type="button" class="oo-sel-bar__btn" @click="onSelAction('explain')">
            解释
          </button>
          <button type="button" class="oo-sel-bar__btn" @click="onSelAction('ask')">
            AI 搜索
          </button>
        </div>
      </div>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount, watch, nextTick, type PropType } from 'vue'
import { useI18n } from 'vue-i18n'
import { MessagePlugin } from 'tdesign-vue-next'
import { fetchOOConfig } from '@/api/oo'
import { preloadOOApiScript, resolveOOServerUrl } from '@/utils/ooPreload'
import PanelResizeHandle from '@/components/PanelResizeHandle.vue'
import {
  OO_PANEL_MAX_WIDTH,
  OO_PANEL_MIN_WIDTH,
  type OOEditorState,
  type OOEditorPanelContext,
} from '@/composables/useOOEditorPanel'
import {
  OO_AI_PLUGIN_GUID,
  OO_AI_PLUGIN_SOURCE,
  ooDefaultPrompt,
  ooPluginConfigUrl,
  type OOSelectionAction,
  type OOSelectionPosition,
} from '@/utils/ooSelectionContext'

const props = defineProps({
  editorState: {
    type: Object as PropType<OOEditorState | null>,
    default: null,
  },
  context: {
    type: Object as PropType<OOEditorPanelContext | null>,
    default: null,
  },
  /**
   * Browser-reachable Document Server origin or same-origin path prefix.
   * Prefer empty (defaults to `/onlyoffice` via nginx → Docker service `onlyoffice`).
   * Override only when OO is on a separate public host.
   */
  ooServerUrl: {
    type: String,
    default: '',
  },
})

const emit = defineEmits<{
  (e: 'close'): void
}>()

const { t } = useI18n()
const loading = ref(false)
const error = ref<string | null>(null)
const saving = ref(false)
const applying = ref(false)
const resizing = ref(false)
const editorContainer = ref<HTMLDivElement | null>(null)
const selBarVisible = ref(false)
const liveSelectedText = ref('')
const livePosition = ref<OOSelectionPosition | null>(null)
const liveEditorType = ref('')

let ooEditorInstance: any = null
let resizeStartWidth = 0
let ooChannel: BroadcastChannel | null = null
let saveResetTimer: ReturnType<typeof setTimeout> | null = null
let clearBarTimer: ReturnType<typeof setTimeout> | null = null
/** Skip destroy/recreate when reopening the same document. */
let loadedDocIdentity = ''

function ensureOOChannel() {
  if (ooChannel || typeof BroadcastChannel === 'undefined') return ooChannel
  try {
    ooChannel = new BroadcastChannel('weknora-oo')
  } catch {
    ooChannel = null
  }
  return ooChannel
}

/** BroadcastChannel structured-clone rejects Vue reactive Proxies. */
function toPlain<T>(value: T): T {
  if (value == null || typeof value !== 'object') return value
  try {
    return JSON.parse(JSON.stringify(value)) as T
  } catch {
    return value
  }
}

function postToPlugin(payload: Record<string, unknown>) {
  const ch = ensureOOChannel()
  if (!ch) return false
  try {
    ch.postMessage(toPlain({ source: 'weknora-host', ...payload }))
    return true
  } catch (err) {
    console.error('[OO] BroadcastChannel post failed:', err)
    return false
  }
}

function requestForceSave() {
  if (loading.value || error.value || saving.value) return
  saving.value = true
  if (saveResetTimer) clearTimeout(saveResetTimer)
  // Fallback clear if plugin never ACKs (method missing / not loaded yet).
  saveResetTimer = setTimeout(() => {
    if (saving.value) {
      saving.value = false
      MessagePlugin.info('已请求保存；若未生效请用编辑器工具栏保存或 Ctrl+S（约 3 秒也会自动保存）')
    }
  }, 2500)

  if (postToPlugin({ type: 'forcesave' })) return
  MessagePlugin.warning('当前浏览器不支持手动保存通道，请用编辑器工具栏保存或 Ctrl+S')
  saving.value = false
}

function applySelectionText(text: string, ref?: { position?: OOSelectionPosition | null } | null) {
  const body = String(text || '').trim()
  if (!body) {
    MessagePlugin.warning('AI 未返回可回写的正文')
    return
  }
  applying.value = true
  // Strip Vue Proxy — pendingWriteBack.position is reactive and breaks postMessage.
  const position = toPlain(ref?.position || livePosition.value || null)
  if (!postToPlugin({ type: 'apply-text', text: body, position })) {
    applying.value = false
    MessagePlugin.warning('无法回写到编辑器，请刷新后重试')
  }
}

function commitSelection(action: OOSelectionAction, selectedText: string, position?: OOSelectionPosition | null, editorType?: string) {
  const state = props.editorState
  const selected = String(selectedText || '').trim()
  if (!state || !selected) {
    MessagePlugin.warning('请先选中一段文字')
    return
  }

  props.context?.setSelectionRef({
    action,
    selectedText: selected,
    fileName: state.fileName,
    fileExt: state.fileExt,
    sessionId: state.sessionId,
    editorType: editorType || liveEditorType.value || '',
    position: position || livePosition.value || {},
  })

  selBarVisible.value = false
  if (props.context?.maximized.value) {
    props.context.setMaximized(false)
  }

  window.dispatchEvent(new CustomEvent('weknora-oo-selection', {
    detail: { action, defaultPrompt: ooDefaultPrompt(action) },
  }))
}

function onSelAction(action: OOSelectionAction) {
  // Use cached live selection — clicking the host toolbar blurs OO and drops the native selection.
  commitSelection(action, liveSelectedText.value, livePosition.value, liveEditorType.value)
}

const panelWidthStyle = computed(() => {
  if (props.context?.maximized.value) return '100%'
  return `${props.context?.width.value ?? 680}px`
})

function startResize() {
  if (!props.context) return
  resizeStartWidth = props.context.width.value
  resizing.value = true
}

function resizePanel(delta: number) {
  props.context?.setWidth(resizeStartWidth - delta)
}

function endResize() {
  resizing.value = false
  notifyEditorResize()
}

function toggleMaximize() {
  if (!props.context) return
  props.context.setMaximized(!props.context.maximized.value)
  nextTick(() => notifyEditorResize())
}

/** OnlyOffice listens to window resize; panel drag does not fire it. */
function notifyEditorResize() {
  try {
    window.dispatchEvent(new Event('resize'))
  } catch { /* noop */ }
}

function docIdentity(state: OOEditorState): string {
  return [
    state.sessionId,
    state.attachmentId || '',
    state.handle || '',
    state.filePath || '',
    state.fileName || '',
  ].join('|')
}

function destroyEditorInstance() {
  if (ooEditorInstance && typeof ooEditorInstance.destroyEditor === 'function') {
    try {
      ooEditorInstance.destroyEditor()
    } catch (e) {
      console.warn('[OO] Error destroying editor:', e)
    }
  }
  ooEditorInstance = null
  loadedDocIdentity = ''
  if (editorContainer.value) {
    editorContainer.value.innerHTML = ''
  }
}

// ========== Editor init ==========

async function initEditor() {
  const state = props.editorState
  if (!state || !editorContainer.value) return

  const identity = docIdentity(state)
  // Warm reopen of the same doc: keep the live iframe.
  if (ooEditorInstance && loadedDocIdentity === identity) {
    loading.value = false
    error.value = null
    nextTick(() => notifyEditorResize())
    return
  }

  loading.value = true
  error.value = null

  try {
    // Prefer attachment_id (server resolves storage). Else resource handle /
    // bare path for skill artifacts.
    const refPath = state.handle || state.filePath
    const configReq = {
      file_path: state.attachmentId ? undefined : refPath,
      attachment_id: state.attachmentId || undefined,
      file_name: state.fileName,
      file_ext: state.fileExt,
      mode: 'edit' as const,
      lang: 'zh-CN',
    }

    // Script + config in parallel — script is often already preloaded on chat enter.
    const [, config] = await Promise.all([
      preloadOOApiScript(props.ooServerUrl),
      fetchOOConfig(state.sessionId, configReq),
    ])

    const DocsAPI = (window as any).DocsAPI
    if (!DocsAPI) {
      throw new Error(
        `OnlyOffice API not available after script load (${resolveOOServerUrl(props.ooServerUrl)})`,
      )
    }

    destroyEditorInstance()

    const editorConfig = {
      ...(config.editorConfig || {}),
      // Community Edition: load our selection bridge plugin (no Developer license).
      plugins: {
        autostart: [OO_AI_PLUGIN_GUID],
        pluginsData: [ooPluginConfigUrl()],
      },
    }

    const fullConfig: any = {
      ...config,
      editorConfig,
      width: '100%',
      height: '100%',
      // desktop keeps the ribbon. embedded is a compact viewer and hides it.
      type: 'desktop',
      events: {
        onAppReady: () => {
          console.log('[OO] App ready')
        },
        onDocumentReady: () => {
          loading.value = false
          loadedDocIdentity = identity
          console.log('[OO] Editor ready')
          notifyEditorResize()
        },
        onDocumentStateChange: () => {
          // document has unsaved changes — can show indicator if needed
        },
        onError: (err: any) => {
          console.error('[OO] Error:', err)
          loading.value = false
          error.value = err?.message || JSON.stringify(err)
        },
        onRequestSaveAs: () => {
          // not supported
        },
      },
    }

    ooEditorInstance = new DocsAPI.DocEditor(editorContainer.value.id || 'oo-editor', fullConfig)
  } catch (err: any) {
    console.error('[OO] Init failed:', err)
    loading.value = false
    error.value = err?.message || 'Unknown error'
  }
}

function onPluginMessage(event: MessageEvent) {
  const data = event.data
  if (!data || data.source !== OO_AI_PLUGIN_SOURCE) return

  if (data.type === 'forcesave-started') {
    saving.value = true
    return
  }
  if (data.type === 'forcesave-done') {
    if (saveResetTimer) clearTimeout(saveResetTimer)
    saving.value = false
    if (applying.value) {
      applying.value = false
      MessagePlugin.success('已回写并保存到文件')
    } else {
      MessagePlugin.success('已保存')
    }
    return
  }
  if (data.type === 'forcesave-failed') {
    if (saveResetTimer) clearTimeout(saveResetTimer)
    saving.value = false
    MessagePlugin.warning('手动保存未成功，请用编辑器工具栏或 Ctrl+S（约 3 秒也会自动保存）')
    return
  }

  if (data.type === 'apply-started') {
    applying.value = true
    return
  }
  if (data.type === 'apply-done') {
    // Wait for subsequent forcesave toast; keep applying until then.
    return
  }
  if (data.type === 'apply-failed') {
    applying.value = false
    MessagePlugin.error('回写文档失败：' + (data.error || '未知错误'))
    return
  }

  if (data.type === 'selection-live') {
    const selectedText = String(data.selectedText || '').trim()
    if (!selectedText) return
    if (clearBarTimer) {
      clearTimeout(clearBarTimer)
      clearBarTimer = null
    }
    liveSelectedText.value = selectedText
    livePosition.value = data.position || {}
    liveEditorType.value = data.editorType || data.position?.editorType || ''
    selBarVisible.value = true
    return
  }

  if (data.type === 'selection-cleared') {
    // Delay hide so a click on the floating bar can still fire.
    if (clearBarTimer) clearTimeout(clearBarTimer)
    clearBarTimer = setTimeout(() => {
      selBarVisible.value = false
      clearBarTimer = null
    }, 220)
    return
  }

  if (data.type === 'selection-empty') {
    MessagePlugin.warning('请先选中一段文字')
    return
  }
  if (data.type !== 'selection') return

  const action = (data.action || 'ask') as OOSelectionAction
  commitSelection(
    action,
    String(data.selectedText || ''),
    data.position || {},
    data.editorType || data.position?.editorType || '',
  )
}

// ========== Lifecycle ==========

onMounted(() => {
  window.addEventListener('message', onPluginMessage)
  props.context?.registerApplyHandler(applySelectionText)
  if (editorContainer.value) {
    // Give the editor container a unique id
    editorContainer.value.id = 'oo-editor-' + Math.random().toString(36).slice(2, 8)
  }
  nextTick(() => {
    if (props.editorState) {
      initEditor()
    }
  })
})

onBeforeUnmount(() => {
  window.removeEventListener('message', onPluginMessage)
  props.context?.registerApplyHandler(null)
  if (saveResetTimer) clearTimeout(saveResetTimer)
  if (clearBarTimer) clearTimeout(clearBarTimer)
  if (ooChannel) {
    try { ooChannel.close() } catch { /* noop */ }
    ooChannel = null
  }
  destroyEditorInstance()
})

// Re-init when editorState changes (e.g. opening a different document).
// Same-document reopen is a no-op inside initEditor (keeps the warm iframe).
watch(
  () => props.editorState,
  (newState) => {
    if (newState && editorContainer.value) {
      nextTick(() => initEditor())
    }
  },
)

function handleClose() {
  emit('close')
  props.context?.close()
}
</script>

<style scoped>
/* Outer clip: overlays the viewport with fixed positioning (same pattern as SandboxSidePanel).
   pointer-events: none allows clicks to pass through to elements behind the clip. */
.oo-editor-panel-clip {
  position: fixed;
  inset: 0 var(--assistant-dock-width, 0px) 0 0;
  z-index: 1202;
  overflow: hidden;
  pointer-events: none;
}

/* Inner panel: absolutely positioned at right edge, pointer-events re-enabled. */
.oo-editor-panel {
  pointer-events: auto;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  background: var(--td-bg-color-container, #fff);
  border-left: 1px solid var(--td-component-stroke, #e7e7e7);
  box-shadow: -8px 0 24px rgba(0, 0, 0, 0.06);
  overflow: hidden;
  max-width: 100%;
  transition: width var(--app-motion-slow, 0.24s) cubic-bezier(0.22, 0.61, 0.36, 1);
}

.oo-editor-panel.is-resizing {
  transition: none;
}

.oo-editor-panel.is-fullscreen {
  border-left: none;
  box-shadow: none;
}

.oo-editor-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 8px 0 12px;
  height: 40px;
  border-bottom: 1px solid var(--td-component-stroke, #e7e7e7);
  background: var(--td-bg-color-container, #fafafa);
  flex-shrink: 0;
  gap: 8px;
}

.oo-editor-panel__title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--td-text-color-primary, #1d2129);
  min-width: 0;
  overflow: hidden;
}

.oo-editor-panel__icon {
  font-size: 16px;
  flex-shrink: 0;
}

.oo-editor-panel__filename {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
}

.oo-editor-panel__saving {
  font-size: 11px;
  color: var(--td-text-color-placeholder, #999);
  margin-left: 8px;
  animation: oo-pulse 1.5s infinite;
}

@keyframes oo-pulse {
  0%, 100% { opacity: 0.4; }
  50% { opacity: 1; }
}

.oo-editor-panel__actions {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.oo-editor-panel__text-btn {
  height: 28px;
  padding: 0 10px;
  border: 1px solid var(--td-component-stroke, #e7e7e7);
  border-radius: 4px;
  background: var(--td-bg-color-container, #fff);
  color: var(--td-text-color-primary, #1d2129);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}
.oo-editor-panel__text-btn:hover:not(:disabled) {
  background: var(--td-bg-color-component-hover, #f0f0f0);
}
.oo-editor-panel__text-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.oo-editor-panel__icon-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  color: var(--td-text-color-secondary, #666);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: background 0.15s, color 0.15s;
}
.oo-editor-panel__icon-btn:hover {
  background: var(--td-bg-color-component-hover, #f0f0f0);
  color: var(--td-text-color-primary, #1d2129);
}

.oo-editor-panel__status {
  position: absolute;
  top: 40px;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 24px;
  background: #f9f9fb;
}

.oo-editor-panel__status--error {
  background: #fff5f5;
}

.oo-editor-panel__spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #e5e5e5;
  border-top-color: var(--td-brand-color, #0052d9);
  border-radius: 50%;
  animation: oo-spin 0.8s linear infinite;
}

@keyframes oo-spin {
  to { transform: rotate(360deg); }
}

.oo-editor-panel__status-text {
  font-size: 13px;
  color: var(--td-text-color-secondary, #666);
  margin: 0;
}

.oo-editor-panel__error-detail {
  font-size: 11px;
  color: var(--td-error-color, #e34d59);
  margin: 0;
  max-width: 80%;
  text-align: center;
  word-break: break-word;
}

.oo-editor-panel__retry-btn {
  margin-top: 4px;
  padding: 4px 16px;
  border: 1px solid var(--td-brand-color, #0052d9);
  background: transparent;
  color: var(--td-brand-color, #0052d9);
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  font-family: inherit;
}
.oo-editor-panel__retry-btn:hover {
  background: var(--td-brand-color-light, #ecf2fe);
}

.oo-editor-panel__editor-wrap {
  position: relative;
  flex: 1;
  overflow: hidden;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.oo-editor-panel__editor {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

/* OnlyOffice iframe fills the editor container */
.oo-editor-panel__editor :deep(iframe) {
  width: 100% !important;
  height: 100% !important;
  border: none !important;
}

/* 划词工具栏 — 浅色，对齐 OO 编辑区 + 智脑青绿主色 */
.oo-sel-bar {
  position: absolute;
  top: 10px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 5;
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 5px;
  border-radius: 10px;
  border: 1px solid rgba(15, 23, 42, 0.1);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.1);
  backdrop-filter: blur(8px);
  pointer-events: auto;
}

.oo-sel-bar__btn {
  padding: 6px 10px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: #475569;
  font-size: 12px;
  font-weight: 500;
  font-family: inherit;
  white-space: nowrap;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  transition: background 0.12s ease, color 0.12s ease;
}
.oo-sel-bar__btn:hover {
  background: rgba(32, 165, 168, 0.1);
  color: #0f766e;
}
.oo-sel-bar__btn--main {
  background: #20a5a8;
  color: #fff;
  font-weight: 600;
  padding: 6px 12px;
}
.oo-sel-bar__btn--main:hover {
  background: #1a8f92;
  color: #fff;
}
.oo-sel-bar__sp {
  width: 1px;
  align-self: stretch;
  margin: 4px 3px;
  background: rgba(15, 23, 42, 0.1);
}
</style>
