import {
  BUILTIN_WEKNORA_ASSISTANT_ID,
  type CustomAgent,
} from '../api/agent'

/** Frontend-only chat entry for the hidden WeKnora assistant builtin. */
export function isWeKnoraAssistantId(id: string | undefined | null): boolean {
  return id === BUILTIN_WEKNORA_ASSISTANT_ID
}

/** Synthetic picker row — not returned by listAgents / GetBuiltinAgentIDs. */
export function weknoraAssistantAgent(displayName: string, description = ''): CustomAgent {
  return {
    id: BUILTIN_WEKNORA_ASSISTANT_ID,
    name: displayName,
    description,
    is_builtin: true,
    // Workspace models + catalog tools are granted by ID on the server; empty
    // model_id here must not trip the ordinary agent-readiness checks.
    config: {
      agent_mode: 'smart-reasoning',
      kb_selection_mode: 'all',
      allowed_tools: [],
    },
  }
}
