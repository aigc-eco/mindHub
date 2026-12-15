import test from 'node:test'
import assert from 'node:assert/strict'
import { BUILTIN_WEKNORA_ASSISTANT_ID } from '../api/agent'
import { isWeKnoraAssistantId, weknoraAssistantAgent } from './weknoraAssistantEntry'

test('isWeKnoraAssistantId matches only the builtin id', () => {
  assert.equal(isWeKnoraAssistantId(BUILTIN_WEKNORA_ASSISTANT_ID), true)
  assert.equal(isWeKnoraAssistantId('builtin-smart-reasoning'), false)
  assert.equal(isWeKnoraAssistantId(''), false)
})

test('weknoraAssistantAgent builds a synthetic smart-reasoning row', () => {
  const agent = weknoraAssistantAgent('智脑助手', 'desc')
  assert.equal(agent.id, BUILTIN_WEKNORA_ASSISTANT_ID)
  assert.equal(agent.name, '智脑助手')
  assert.equal(agent.description, 'desc')
  assert.equal(agent.is_builtin, true)
  assert.equal(agent.config?.agent_mode, 'smart-reasoning')
  assert.equal(agent.config?.kb_selection_mode, 'all')
})
