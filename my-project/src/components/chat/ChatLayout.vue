<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import Sidebar from './Sidebar.vue'
import ChatMain from './ChatMain.vue'

const props = defineProps({
  conversations: { type: Array, default: () => [] },
  activeId: { type: String, default: null },
  activeConversation: { type: Object, default: null },
  isLoading: { type: Boolean, default: false },
})

const emit = defineEmits([
  'toggle-sidebar',
  'new-conversation',
  'select-conversation',
  'delete-conversation',
  'send-message',
])

const sidebarOpen = ref(true)
const isMobile = ref(false)

function checkMobile() {
  isMobile.value = window.innerWidth < 768
  if (isMobile.value) {
    sidebarOpen.value = false
  } else {
    sidebarOpen.value = true
  }
}

onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkMobile)
})

function handleToggle() {
  sidebarOpen.value = !sidebarOpen.value
}

function handleSelect(id) {
  emit('select-conversation', id)
  if (isMobile.value) {
    sidebarOpen.value = false
  }
}

function handleDelete(id) {
  emit('delete-conversation', id)
}
</script>

<template>
  <div class="chat-layout">
    <Sidebar
      :collapsed="!sidebarOpen"
      :conversations="conversations"
      :active-id="activeId"
      @toggle="handleToggle"
      @new-conversation="emit('new-conversation')"
      @select-conversation="handleSelect"
      @delete-conversation="handleDelete"
    />

    <div
      v-if="isMobile && sidebarOpen"
      class="sidebar-backdrop"
      @click="sidebarOpen = false"
    ></div>

    <ChatMain
      :conversation="activeConversation"
      :is-loading="isLoading"
      @toggle-sidebar="handleToggle"
      @send-message="emit('send-message', $event)"
    />
  </div>
</template>

<style scoped>
.chat-layout {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--chat-bg);
}

.sidebar-backdrop {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 9;
}

@media (max-width: 768px) {
  .sidebar-backdrop {
    display: block;
  }

  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    height: 100%;
    z-index: 10;
    box-shadow: 4px 0 20px rgba(0, 0, 0, 0.1);
  }
}
</style>
