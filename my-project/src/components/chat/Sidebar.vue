<script setup>
defineProps({
  collapsed: {
    type: Boolean,
    default: false,
  },
  conversations: {
    type: Array,
    default: () => [],
  },
  activeId: {
    type: String,
    default: null,
  },
})

const emit = defineEmits(['toggle', 'new-conversation', 'select-conversation', 'delete-conversation'])

function formatDate(ts) {
  const d = new Date(ts)
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const yesterday = new Date(today - 86400000)
  const msgDay = new Date(d.getFullYear(), d.getMonth(), d.getDate())

  if (msgDay.getTime() === today.getTime()) return '今天'
  if (msgDay.getTime() === yesterday.getTime()) return '昨天'
  return (d.getMonth() + 1) + '/' + d.getDate()
}
</script>

<template>
  <aside class="sidebar" :class="{ 'sidebar--collapsed': collapsed }">
    <div class="sidebar-header">
      <button class="new-chat-btn" @click="emit('new-conversation')">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.5">
          <path d="M12 5v14M5 12h14" stroke-linecap="round"/>
        </svg>
        <span>新建对话</span>
      </button>
    </div>

    <div class="sidebar-list">
      <div
        v-for="conv in conversations"
        :key="conv.id"
        class="sidebar-item"
        :class="{ 'sidebar-item--active': conv.id === activeId }"
        @click="emit('select-conversation', conv.id)"
      >
        <div class="sidebar-item-icon">
          <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round"
              d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
          </svg>
        </div>
        <span class="sidebar-item-title">{{ conv.title }}</span>
        <span class="sidebar-item-date">{{ formatDate(conv.updatedAt) }}</span>
        <button
          class="sidebar-item-delete"
          title="删除会话"
          @click.stop="emit('delete-conversation', conv.id)"
        >
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" d="M6 6l12 12M18 6L6 18"/>
          </svg>
        </button>
      </div>

      <div v-if="conversations.length === 0" class="sidebar-empty">
        暂无对话记录
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-width);
  min-width: var(--sidebar-width);
  height: 100%;
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border);
  transition: margin-left 0.3s ease, opacity 0.3s ease;
}

.sidebar--collapsed {
  margin-left: calc(var(--sidebar-width) * -1);
  opacity: 0;
}

.sidebar-header {
  padding: 12px;
  border-bottom: 1px solid var(--border);
}

.new-chat-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 16px;
  border: 1px solid var(--primary);
  border-radius: 10px;
  background: var(--primary-light);
  color: var(--primary);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.new-chat-btn:hover {
  background: var(--primary);
  color: #fff;
}

.sidebar-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.sidebar-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.15s;
  position: relative;
  margin-bottom: 2px;
}

.sidebar-item:hover {
  background: var(--sidebar-item-hover);
}

.sidebar-item--active {
  background: var(--sidebar-item-active);
}

.sidebar-item-icon {
  flex-shrink: 0;
  color: var(--text);
  display: flex;
  opacity: 0.5;
}

.sidebar-item-title {
  flex: 1;
  font-size: 14px;
  color: var(--text-h);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-item-date {
  font-size: 11px;
  color: var(--text);
  flex-shrink: 0;
  opacity: 0.6;
}

.sidebar-item-delete {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: none;
  background: transparent;
  color: var(--text);
  cursor: pointer;
  display: none;
  align-items: center;
  justify-content: center;
  transition: all 0.15s;
}

.sidebar-item:hover .sidebar-item-delete {
  display: flex;
}

.sidebar-item:hover .sidebar-item-date {
  display: none;
}

.sidebar-item-delete:hover {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
}

.sidebar-empty {
  text-align: center;
  padding: 32px 16px;
  font-size: 13px;
  color: var(--text);
  opacity: 0.5;
}
</style>
