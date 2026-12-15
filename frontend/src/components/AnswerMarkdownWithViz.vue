<template>
  <div class="answer-markdown-with-viz">
    <template v-for="seg in segments" :key="seg.key">
      <div
        v-if="seg.type === 'markdown'"
        class="ai-markdown-template markdown-content markdown-body"
        v-stable-html="renderMarkdown(seg.text)"
      />
      <div v-else-if="seg.type === 'pending'" class="embedded-viz-pending" aria-busy="true">
        <div class="embedded-viz-pending__skeleton" />
        <span class="embedded-viz-pending__label">{{ pendingLabel }}</span>
      </div>
      <EmbeddedVisualization v-else :html="seg.html" />
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import EmbeddedVisualization from '@/components/EmbeddedVisualization.vue'
import { vStableHtml } from '@/directives/stableHtml'
import { splitEmbeddedVisualizations } from '@/utils/embeddedVisualization'

const props = defineProps<{
  content: string
  renderMarkdown: (markdown: string) => string
}>()

const { t } = useI18n()

const segments = computed(() => splitEmbeddedVisualizations(props.content || ''))

const pendingLabel = computed(() => {
  try {
    return t('chat.visualizationRendering')
  } catch {
    return '可视化生成中…'
  }
})
</script>

<style scoped>
.answer-markdown-with-viz {
  width: 100%;
}

.embedded-viz-pending {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 12px 0;
  padding: 16px;
  border-radius: 8px;
  background: var(--td-bg-color-secondarycontainer, #f5f5f5);
}

.embedded-viz-pending__skeleton {
  height: 160px;
  border-radius: 6px;
  background: linear-gradient(
    90deg,
    rgba(0, 0, 0, 0.04) 25%,
    rgba(0, 0, 0, 0.08) 37%,
    rgba(0, 0, 0, 0.04) 63%
  );
  background-size: 400% 100%;
  animation: embedded-viz-shimmer 1.4s ease infinite;
}

.embedded-viz-pending__label {
  font-size: 12px;
  color: var(--td-text-color-secondary, #888);
}

@keyframes embedded-viz-shimmer {
  0% { background-position: 100% 0; }
  100% { background-position: 0 0; }
}
</style>
