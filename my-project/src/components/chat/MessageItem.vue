<script setup>
defineProps({
  message: {
    type: Object,
    required: true,
  },
})

function formatTime(ts) {
  const d = new Date(ts)
  const now = new Date()
  const diff = now - d
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前'
  if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前'
  const pad = (n) => String(n).padStart(2, '0')
  return pad(d.getMonth() + 1) + '/' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes())
}
</script>

<template>
  <!-- Tool result message -->
  <div v-if="message.role === 'tool'" class="message-item message--tool">
    <div class="message-avatar">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="var(--accent)" stroke-width="2">
        <path stroke-linecap="round" d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z"/>
      </svg>
    </div>
    <div class="message-body">
      <div class="message-content">{{ message.content }}</div>
    </div>
  </div>

  <!-- User / Assistant message -->
  <div
    v-else
    class="message-item"
    :class="message.role === 'user' ? 'message--user' : 'message--ai'"
  >
    <div v-if="message.role === 'assistant'" class="message-avatar">
      <svg viewBox="0 0 24 24" fill="none" width="18" height="18">
        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" fill="var(--primary)"/>
        <path d="M12 14c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3z" fill="#fff"/>
        <path d="M12 16c-2.33 0-4.32 1.05-5.9 2.68C7.72 20.08 9.74 21 12 21s4.28-.92 5.9-2.32C16.32 17.05 14.33 16 12 16z" fill="#fff"/>
      </svg>
    </div>
    <div class="message-body">
      <div class="message-content">{{ message.content }}</div>
      <div class="message-time">{{ formatTime(message.timestamp) }}</div>
    </div>
  </div>
</template>

<style scoped>
.message-item {
  display: flex;
  gap: 10px;
  max-width: 80%;
  margin-bottom: 16px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}

.message--user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.message--ai {
  align-self: flex-start;
}

.message--tool {
  align-self: center;
  max-width: 90%;
}

.message--tool .message-content {
  background: var(--accent-bg);
  color: var(--accent);
  font-size: 13px;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid var(--accent-border);
}

.message--tool .message-avatar {
  background: transparent;
}

.message-avatar {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--message-avatar-bg);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 2px;
}

.message-body {
  display: flex;
  flex-direction: column;
}

.message--user .message-body {
  align-items: flex-end;
}

.message-content {
  padding: 10px 16px;
  border-radius: var(--message-radius);
  font-size: 15px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.message--user .message-content {
  background: var(--message-user-bg);
  color: var(--message-user-text);
  border-bottom-right-radius: 6px;
}

.message--ai .message-content {
  background: var(--message-ai-bg);
  color: var(--message-ai-text);
  border-bottom-left-radius: 6px;
}

.message-time {
  font-size: 12px;
  color: var(--text);
  margin-top: 4px;
  padding: 0 4px;
}
</style>
