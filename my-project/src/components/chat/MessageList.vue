<script setup>
import { ref, watch, nextTick } from 'vue'
import MessageItem from './MessageItem.vue'

const props = defineProps({
  messages: {
    type: Array,
    default: () => [],
  },
  isLoading: {
    type: Boolean,
    default: false,
  },
})

const scrollRef = ref(null)

watch(
  () => props.messages.length,
  async () => {
    await nextTick()
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight
    }
  }
)

// Also scroll when isLoading changes
watch(
  () => props.isLoading,
  async (loading) => {
    await nextTick()
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight
    }
  }
)
</script>

<template>
  <div ref="scrollRef" class="message-list">
    <div v-if="messages.length === 0 && !isLoading" class="empty-state">
      <div class="empty-icon">
        <svg viewBox="0 0 64 64" width="64" height="64" fill="none">
          <circle cx="32" cy="32" r="30" stroke="var(--primary)" stroke-width="2" opacity="0.3"/>
          <path d="M20 28a3 3 0 016 0v4a3 3 0 01-6 0v-4zM38 28a3 3 0 016 0v4a3 3 0 01-6 0v-4z" fill="var(--primary)" opacity="0.5"/>
          <path d="M22 40c2.5 5 7.5 7 10 7s7.5-2 10-7" stroke="var(--primary)" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </div>
      <h2 class="empty-title">开始对话</h2>
      <p class="empty-desc">输入你的问题，AI 助手将为你解答</p>
    </div>

    <div class="msg-inner">
      <MessageItem
        v-for="msg in messages"
        :key="msg.id"
        :message="msg"
      />
    </div>

    <div v-if="isLoading" class="typing-indicator">
      <div class="typing-avatar">
        <svg viewBox="0 0 24 24" fill="none" width="18" height="18">
          <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" fill="var(--primary)"/>
          <path d="M12 14c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3z" fill="#fff"/>
          <path d="M12 16c-2.33 0-4.32 1.05-5.9 2.68C7.72 20.08 9.74 21 12 21s4.28-.92 5.9-2.32C16.32 17.05 14.33 16 12 16z" fill="#fff"/>
        </svg>
      </div>
      <div class="typing-dots">
        <span></span><span></span><span></span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 20px 0;
  scroll-behavior: smooth;
}

.msg-inner {
  max-width: 800px;
  margin: 0 auto;
  padding: 0 24px;
  display: flex;
  flex-direction: column;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 12px;
  opacity: 0.6;
  padding-top: 20vh;
}

.empty-icon {
  margin-bottom: 8px;
}

.empty-title {
  font-size: 20px;
  font-weight: 500;
  color: var(--text-h);
  margin: 0;
}

.empty-desc {
  font-size: 14px;
  color: var(--text);
  margin: 0;
}

.typing-indicator {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 800px;
  margin: 0 auto;
  padding: 0 24px;
}

.typing-avatar {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--message-avatar-bg);
  display: flex;
  align-items: center;
  justify-content: center;
}

.typing-dots {
  display: flex;
  gap: 5px;
  padding: 12px 16px;
  background: var(--message-ai-bg);
  border-radius: var(--message-radius);
  border-bottom-left-radius: 6px;
}

.typing-dots span {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--text);
  animation: bounce 1.4s infinite ease-in-out both;
}

.typing-dots span:nth-child(1) { animation-delay: -0.32s; }
.typing-dots span:nth-child(2) { animation-delay: -0.16s; }
.typing-dots span:nth-child(3) { animation-delay: 0; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}
</style>
