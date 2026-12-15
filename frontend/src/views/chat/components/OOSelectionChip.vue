<template>
  <t-tooltip v-if="selection" placement="top" :content="tooltip" :overlay-inner-style="{ maxWidth: '360px' }">
    <span class="oo-selection-chip">
      <span class="oo-selection-chip__icon" aria-hidden="true">📄</span>
      <span class="oo-selection-chip__label">{{ label }}</span>
      <span class="oo-selection-chip__text">{{ excerpt }}</span>
      <span
        class="oo-selection-chip__remove"
        role="button"
        aria-label="移除文档选区"
        @click.stop="clear"
      >×</span>
    </span>
  </t-tooltip>
</template>

<script setup lang="ts">
import { computed, type PropType } from 'vue'
import type { OOEditorPanelContext } from '@/composables/useOOEditorPanel'
import {
  formatOOSelectionLocation,
  ooActionLabel,
  type OOSelectionRef,
} from '@/utils/ooSelectionContext'

const props = defineProps({
  context: {
    type: Object as PropType<OOEditorPanelContext>,
    required: true,
  },
})

const selection = computed<OOSelectionRef | null>(() => props.context.selectionRef.value)

const flat = (text: string) => text.replace(/\s+/g, ' ').trim()

const label = computed(() => {
  const s = selection.value
  if (!s) return ''
  return `${ooActionLabel(s.action)} · ${formatOOSelectionLocation(s)}`
})

const excerpt = computed(() => {
  const text = flat(selection.value?.selectedText || '')
  return text.length > 24 ? `${text.slice(0, 23)}…` : text
})

const tooltip = computed(() => {
  const s = selection.value
  if (!s) return ''
  const text = flat(s.selectedText)
  const body = text.length > 300 ? `${text.slice(0, 299)}…` : text
  return `${s.fileName} · ${formatOOSelectionLocation(s)}\n${body}`
})

function clear() {
  props.context.clearSelectionRef()
}
</script>

<style lang="less" scoped>
@import '@/components/css/chat-resource-chips.less';

.oo-selection-chip {
  .chat-resource-chip-surface();

  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 26px;
  max-width: 100%;
  min-width: 0;
  padding: 3px 6px;
  border-radius: var(--td-radius-medium);
  box-sizing: border-box;
  font-size: var(--app-text-sm);
  line-height: 18px;

  &:hover {
    .chat-resource-chip-hover();
  }
}

.oo-selection-chip__icon {
  flex-shrink: 0;
  font-size: var(--app-text-base);
  line-height: 1;
}

.oo-selection-chip__label {
  flex-shrink: 0;
  font-weight: 500;
  white-space: nowrap;
}

.oo-selection-chip__text {
  min-width: 0;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--td-text-color-secondary);
}

.oo-selection-chip__remove {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  font-size: var(--app-text-base);
  line-height: 1;
  cursor: pointer;
  opacity: 0.5;
  transition: opacity var(--app-motion-fast), background var(--app-motion-fast);

  .oo-selection-chip:hover & {
    opacity: 0.8;
  }

  &:hover {
    opacity: 1;
    background: var(--td-bg-color-component);
  }
}
</style>
