<script setup>
import MessageList from './MessageList.vue'
import ChatInput from './ChatInput.vue'

defineProps({
  conversation: {
    type: Object,
    default: null,
  },
  isLoading: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['toggle-sidebar', 'send-message'])
</script>

<template>
  <div class="chat-main">
    <header class="chat-header">
      <button class="menu-toggle" @click="emit('toggle-sidebar')" title="菜单">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" d="M3 6h18M3 12h18M3 18h18"/>
        </svg>
      </button>
      <h1 class="chat-title">{{ conversation?.title || 'AI 助手' }}</h1>
    </header>

    <MessageList
      :messages="conversation?.messages || []"
      :is-loading="isLoading"
    />

    <ChatInput
      :disabled="isLoading"
      @send="emit('send-message', $event)"
    />
  </div>
</template>

<style scoped>
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--chat-bg);
}

.chat-header {
  height: var(--chat-header-height);
  min-height: var(--chat-header-height);
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 16px;
  border-bottom: 1px solid var(--border);
  background: var(--chat-bg);
}

.menu-toggle {
  display: none;
  width: 36px;
  height: 36px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--text-h);
  cursor: pointer;
  align-items: center;
  justify-content: center;
  transition: background 0.15s;
}

.menu-toggle:hover {
  background: var(--sidebar-item-hover);
}

@media (max-width: 768px) {
  .menu-toggle {
    display: flex;
  }
}

.chat-title {
  font-size: 16px;
  font-weight: 500;
  color: var(--text-h);
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
