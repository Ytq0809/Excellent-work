import { defineStore } from 'pinia'
import { ref } from 'vue'
import { chatApi, knowledgeApi } from '../api'

export const useChatStore = defineStore('chat', () => {
  const sessions = ref<any[]>([])
  const currentSessionId = ref<string>('')
  const messages = ref<any[]>([])
  const loading = ref(false)
  const streaming = ref(false)

  async function loadSessions() {
    try {
      const res = await chatApi.getConversations()
      sessions.value = res.data
    } catch (e) {
      console.error('加载会话列表失败', e)
    }
  }

  async function loadMessages(sessionId: string) {
    currentSessionId.value = sessionId
    loading.value = true
    try {
      const res = await chatApi.getMessages(sessionId)
      messages.value = res.data
    } catch (e) {
      console.error('加载消息失败', e)
      messages.value = []
    } finally {
      loading.value = false
    }
  }

  async function sendMessage(message: string, kbId?: number) {
    if (!message.trim()) return

    // 临时添加用户消息
    messages.value.push({
      role: 'user',
      content: message,
      created_at: new Date().toISOString(),
    })

    loading.value = true
    try {
      const res = await chatApi.sendMessage({
        message,
        session_id: currentSessionId.value || undefined,
        knowledge_base_id: kbId,
      })

      currentSessionId.value = res.data.session_id

      messages.value.push({
        role: 'assistant',
        content: res.data.answer,
        sources: res.data.sources,
        created_at: new Date().toISOString(),
      })

      // 刷新会话列表
      loadSessions()
    } catch (e: any) {
      messages.value.push({
        role: 'assistant',
        content: `❌ 请求失败: ${e.response?.data?.detail || e.message}`,
        created_at: new Date().toISOString(),
      })
    } finally {
      loading.value = false
    }
  }

  function clearMessages() {
    messages.value = []
    currentSessionId.value = ''
  }

  return {
    sessions, currentSessionId, messages, loading, streaming,
    loadSessions, loadMessages, sendMessage, clearMessages,
  }
})

export const useKnowledgeStore = defineStore('knowledge', () => {
  const bases = ref<any[]>([])
  const loading = ref(false)

  async function loadBases() {
    loading.value = true
    try {
      const res = await knowledgeApi.getBases()
      bases.value = res.data
    } catch (e) {
      console.error('加载知识库失败', e)
    } finally {
      loading.value = false
    }
  }

  async function createBase(data: any) {
    const res = await knowledgeApi.createBase(data)
    bases.value.unshift(res.data)
    return res.data
  }

  async function deleteBase(id: number) {
    await knowledgeApi.deleteBase(id)
    bases.value = bases.value.filter(b => b.id !== id)
  }

  return { bases, loading, loadBases, createBase, deleteBase }
})
