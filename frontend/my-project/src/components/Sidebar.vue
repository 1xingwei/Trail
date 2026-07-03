<script setup>
import { ref, reactive, nextTick } from 'vue'
import { API, authHeaders, parseError } from '../utils/api.js'

const props = defineProps({
  conversations: Array,
  activeId: String,
  sidebarOpen: Boolean,
  username: String,
})

const emit = defineEmits(['select', 'new', 'update:sidebarOpen', 'logout'])

// 右键菜单
const menuConvId = ref(null)
const menuStyle = ref({})

function openMenu(e, conv) {
  e.stopPropagation()
  const rect = e.currentTarget.getBoundingClientRect()
  menuStyle.value = { top: rect.bottom + 4 + 'px', right: (window.innerWidth - rect.right) + 'px' }
  menuConvId.value = conv.id
}
function closeMenu() { menuConvId.value = null }

// 重命名弹窗
const showRenameDialog = ref(false)
const renameDialogId = ref(null)
const renameDialogTitle = ref('')

function startRename(conv) {
  menuConvId.value = null
  renameDialogId.value = conv.id
  renameDialogTitle.value = conv.title
  showRenameDialog.value = true
  nextTick(() => {
    const input = document.querySelector('.dialog-input')
    if (input) { input.focus(); input.select() }
  })
}
function closeRenameDialog() {
  showRenameDialog.value = false
  renameDialogId.value = null
  renameDialogTitle.value = ''
}

async function confirmRename() {
  const id = renameDialogId.value
  const title = renameDialogTitle.value.trim()
  if (!title) { closeRenameDialog(); return }
  try {
    const res = await fetch(API + `/conversations/${id}`, {
      method: 'PATCH',
      headers: authHeaders(),
      body: JSON.stringify({ title }),
    })
    if (res.status === 401) { emit('logout', '登录已失效，请重新登录'); return }
    if (!res.ok) throw new Error(await parseError(res))
    const text = await res.text()
    const data = text ? JSON.parse(text) : {}
    const conv = props.conversations.find(c => c.id === id)
    if (conv) {
      conv.title = data.title
      conv.updatedAt = data.updatedAt
    }
  } catch (e) {
    console.error('confirmRename error:', e)
  }
  closeRenameDialog()
}

async function handleDelete(id) {
  menuConvId.value = null
  if (!confirm('确定删除该对话？')) return
  try {
    const res = await fetch(API + `/conversations/${id}`, { method: 'DELETE', headers: authHeaders() })
    if (res.status === 401) { emit('logout', '登录已失效，请重新登录'); return }
    if (!res.ok) {
      const err = await res.text()
      alert('删除失败：' + (err || '未知错误'))
      return
    }
    // 通知父组件移除
    const idx = props.conversations.findIndex(c => c.id === id)
    if (idx !== -1) props.conversations.splice(idx, 1)
    if (props.activeId === id) {
      emit('select', props.conversations.length > 0 ? props.conversations[0].id : null)
    }
  } catch (e) {
    console.error('deleteConversation:', e)
    alert('删除失败：' + e.message)
  }
}

const sortedConversations = () => [...props.conversations].sort((a, b) => b.updatedAt - a.updatedAt)

function isMobile() { return window.innerWidth < 768 }
function onSelectConv(id) {
  emit('select', id)
  if (isMobile()) emit('update:sidebarOpen', false)
}
</script>

<template>
  <aside class="sidebar" :class="{ closed: !sidebarOpen }">
    <div class="sidebar-header">
      <div class="sidebar-logo">
        <div class="logo-icon">
          <svg viewBox="0 0 40 40" width="34" height="34" fill="none">
            <defs>
              <linearGradient id="logoGrad2" x1="0" y1="0" x2="40" y2="40">
                <stop offset="0%" stop-color="#4A90D9"/>
                <stop offset="50%" stop-color="#5BA0E8"/>
                <stop offset="100%" stop-color="#64B5F6"/>
              </linearGradient>
            </defs>
            <rect width="40" height="40" rx="12" fill="url(#logoGrad2)"/>
            <circle cx="20" cy="16" r="6" fill="white" opacity="0.95"/>
            <path d="M8 30c0-6.6 5.4-12 12-12s12 5.4 12 12" fill="white" opacity="0.85"/>
            <circle cx="24" cy="10" r="2.5" fill="#FFD93D"/>
          </svg>
        </div>
        <span class="sidebar-brand">TripPal</span>
      </div>
      <button class="btn-new" @click="$emit('new')">+ 开始新旅程</button>
    </div>
    <div class="sidebar-list">
      <div
        v-for="c in sortedConversations()"
        :key="c.id"
        class="sidebar-item"
        :class="{ active: c.id === activeId }"
        @click="onSelectConv(c.id)"
      >
        <span class="sidebar-title">{{ c.title }}</span>
        <button class="btn-more" @click="openMenu($event, c)" title="更多操作">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><circle cx="12" cy="5" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="12" cy="19" r="2"/></svg>
        </button>
      </div>
    </div>
    <div class="sidebar-footer">
      <div class="user-info">
        <span class="user-avatar">{{ username?.[0]?.toUpperCase() || '?' }}</span>
        <span class="user-name">{{ username }}</span>
      </div>
      <button class="btn-logout" @click="$emit('logout')" title="退出登录">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
          <polyline points="16 17 21 12 16 7"/>
          <line x1="21" y1="12" x2="9" y2="12"/>
        </svg>
      </button>
    </div>
  </aside>

  <!-- 右键菜单 -->
  <Teleport to="body">
    <div v-if="menuConvId" class="menu-overlay" @click="closeMenu"></div>
    <div v-if="menuConvId" class="context-menu" :style="menuStyle">
      <button class="context-menu-item" @click="startRename(conversations.find(c=>c.id===menuConvId))">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>
        <span>编辑名称</span>
      </button>
      <button class="context-menu-item danger" @click="handleDelete(menuConvId)">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
        <span>删除</span>
      </button>
    </div>
  </Teleport>

  <!-- 重命名弹窗 -->
  <Teleport to="body">
    <div v-if="showRenameDialog" class="dialog-overlay" @click="closeRenameDialog">
      <div class="dialog-box" @click.stop>
        <h3 class="dialog-title">重命名</h3>
        <input
          v-model="renameDialogTitle"
          class="dialog-input"
          placeholder="请输入新名称"
          @keydown.enter.prevent="confirmRename"
          @keydown.escape="closeRenameDialog"
        />
        <div class="dialog-actions">
          <button class="dialog-btn dialog-btn-cancel" @click="closeRenameDialog">取消</button>
          <button class="dialog-btn dialog-btn-confirm" @click="confirmRename">确定</button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
