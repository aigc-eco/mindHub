<template>
  <div class="embedded-visualization" :style="{ minHeight: frameHeight + 'px' }">
    <iframe
      ref="frameRef"
      class="embedded-visualization__frame"
      :srcdoc="srcdoc"
      :title="title"
      :style="{ height: frameHeight + 'px' }"
      sandbox="allow-scripts"
      referrerpolicy="no-referrer"
      loading="lazy"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { buildVisualizationSrcdoc } from '@/utils/embeddedVisualization'

const props = withDefaults(
  defineProps<{
    html: string
    title?: string
  }>(),
  {
    title: 'visualization',
  },
)

const frameRef = ref<HTMLIFrameElement | null>(null)
const frameHeight = ref(200)

const srcdoc = computed(() => buildVisualizationSrcdoc(props.html || ''))

function onMessage(event: MessageEvent) {
  if (event.source !== frameRef.value?.contentWindow) return
  const data = event.data
  if (!data || data.type !== 'weknora-viz-resize') return
  const next = Number(data.height)
  if (!Number.isFinite(next) || next <= 0) return
  frameHeight.value = Math.min(Math.max(Math.ceil(next), 80), 4000)
}

onMounted(() => {
  window.addEventListener('message', onMessage)
})

onBeforeUnmount(() => {
  window.removeEventListener('message', onMessage)
})

watch(
  () => props.html,
  () => {
    frameHeight.value = 200
  },
)
</script>

<style scoped>
.embedded-visualization {
  width: 100%;
  margin: 12px 0;
  border-radius: 8px;
  overflow: hidden;
}

.embedded-visualization__frame {
  display: block;
  width: 100%;
  border: 0;
  background: transparent;
}
</style>
