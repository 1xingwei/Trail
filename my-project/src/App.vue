<script setup>
import { onMounted } from 'vue'
import ChatLayout from './components/chat/ChatLayout.vue'
import { useChat } from './composables/useChat.js'

const chat = useChat()

onMounted(async () => {
  try {
    await chat.loadConversations()
  } catch (e) {
    console.error('Load failed:', e)
  }
  if (!chat.activeId.value) {
    try { await chat.createConversation() } catch (e) {}
  }
})
</script>

<template>
  <ChatLayout
    :conversations="chat.conversations.value"
    :active-id="chat.activeId.value"
    :active-conversation="chat.activeConversation.value"
    :is-loading="chat.isLoading.value"
    @new-conversation="chat.createConversation"
    @select-conversation="chat.selectConversation"
    @delete-conversation="chat.deleteConversation"
    @send-message="chat.sendMessage"
  />
</template>
