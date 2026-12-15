<template>
  <AssistantButton v-if="assistant.pageAccess" :label="label" :disabled="disabled" :icon-only="iconOnly"
    :title="iconOnly ? label : name" @click.stop="askAssistant" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAssistantStore, type AssistantPageSelection } from '@/stores/assistant'
import { APP_NAME } from '@/utils/brand'
import AssistantButton from './AssistantButton.vue'

const { t } = useI18n()
const assistant = useAssistantStore()
const props = defineProps<{
  label: string
  query: string
  iconOnly?: boolean
  selection?: AssistantPageSelection
  disabled?: boolean
}>()

const name = computed(() => assistant.displayName || APP_NAME)

function askAssistant() {
  assistant.setPageSelection(props.selection?.text.trim() ? { ...props.selection } : null)
  assistant.restorePageContext()
  assistant.ask(props.query)
}
</script>