import { reactive, computed } from 'vue'
import { api } from '../api/client.js'

const state = reactive({
  conversations: [],
  activeId: null,
  isLoading: false,
  streamText: '', // accumulates streaming text
})

export function useChat() {
  const sortedConversations = computed(() =>
    [...state.conversations].sort((a, b) => b.updatedAt - a.updatedAt)
  )

  const activeConversation = computed(() =>
    state.conversations.find((c) => c.id === state.activeId) || null
  )

  /** Load all conversations from backend */
  async function loadConversations() {
    try {
      const data = await api.get('/conversations')
      state.conversations = data.conversations || []
      if (state.conversations.length > 0 && !state.activeId) {
        state.activeId = state.conversations[0].id
      }
    } catch (e) {
      console.error('Failed to load conversations:', e)
    }
  }

  /** Create a new conversation */
  async function createConversation() {
    try {
      const data = await api.post('/conversations', { title: '新对话' })
      state.conversations.unshift(data.conversation)
      state.activeId = data.conversation.id
      return data.conversation.id
    } catch (e) {
      console.error('Failed to create conversation:', e)
      return null
    }
  }

  /** Delete a conversation */
  async function deleteConversation(id) {
    try {
      await api.delete(`/conversations/${id}`)
      const idx = state.conversations.findIndex((c) => c.id === id)
      if (idx !== -1) state.conversations.splice(idx, 1)
      if (state.activeId === id) {
        state.activeId = state.conversations.length > 0
          ? state.conversations[0].id
          : null
      }
    } catch (e) {
      console.error('Failed to delete conversation:', e)
    }
  }

  /** Select a conversation and load its messages */
  async function selectConversation(id) {
    state.activeId = id
    try {
      const data = await api.get(`/conversations/${id}/messages`)
      const conv = state.conversations.find((c) => c.id === id)
      if (conv) {
        conv.messages = data.messages || []
      }
    } catch (e) {
      console.error('Failed to load messages:', e)
    }
  }

  /** Send a message and stream the AI response */
  async function sendMessage(content) {
    if (!state.activeId) return
    const conv = state.conversations.find((c) => c.id === state.activeId)
    if (!conv) return

    // Add user message locally
    const userMsg = {
      id: 'u_' + Date.now(),
      role: 'user',
      content,
      timestamp: Date.now(),
    }
    conv.messages.push(userMsg)
    conv.updatedAt = Date.now()

    if (conv.title === '新对话') {
      conv.title = content.slice(0, 30) + (content.length > 30 ? '...' : '')
    }

    state.isLoading = true
    state.streamText = ''

    // Prepare assistant message placeholder
    const assistantMsg = {
      id: 'a_' + Date.now(),
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    }
    conv.messages.push(assistantMsg)

    try {
      await api.sendMessageStream(state.activeId, content, (event) => {
        switch (event.type) {
          case 'thinking':
            // Show thinking status
            break
          case 'tool_call':
            // Could show tool call in UI
            if (event.result) {
              // Append tool result as system message
              const toolMsg = {
                id: 't_' + Date.now(),
                role: 'tool',
                content: `[${event.tool}]: ${event.result}`,
                toolName: event.tool,
                toolResult: event.result,
                timestamp: Date.now(),
              }
              conv.messages.push(toolMsg)
            }
            break
          case 'text':
            state.streamText += event.content
            assistantMsg.content = state.streamText
            conv.updatedAt = Date.now()
            break
          case 'done':
            state.isLoading = false
            state.streamText = ''
            break
          case 'error':
            console.error('Agent error:', event.error)
            if (!assistantMsg.content) {
              assistantMsg.content = '抱歉，发生了错误：' + event.error
            }
            state.isLoading = false
            state.streamText = ''
            break
        }
      })
    } catch (e) {
      console.error('Send message failed:', e)
      assistantMsg.content = '抱歉，请求失败：' + e.message + '。请确保后端服务已启动。'
      state.isLoading = false
      state.streamText = ''
    }
  }

  return {
    conversations: sortedConversations,
    activeId: computed(() => state.activeId),
    isLoading: computed(() => state.isLoading),
    streamText: computed(() => state.streamText),
    activeConversation,
    loadConversations,
    createConversation,
    deleteConversation,
    selectConversation,
    sendMessage,
  }
}
