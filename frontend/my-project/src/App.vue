<script setup>
import { reactive, nextTick, onMounted, ref, computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

// ========== Markdown 渲染器 ==========
const md = new MarkdownIt({
  html: false,
  linkify: true,
  typographer: true,
  breaks: true,
  highlight(str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang, ignoreIllegals: true }).value}</code></pre>`
      } catch (_) {}
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`
  },
})

function renderMarkdown(text) {
  if (!text) return ''
  return md.render(text)
}

// ========== 认证状态 ==========
const auth = reactive({
  user: null,        // { id, username }
  token: localStorage.getItem('trippal_token') || '',
  mode: 'login',     // 'login' | 'register'
  logoutReason: '',  // session 过期提示
})

// ========== 状态 ==========
const s = reactive({
  conversations: [],
  activeId: null,
  loading: false,
})

const scrollRef = ref(null)
const inputText = ref('')

// ========== 附件管理 ==========
const imageInput = ref(null)
const fileInput = ref(null)
const attachments = ref([]) // { type: 'image'|'file', name, preview?, file }
const isRecording = ref(false)

function triggerImageUpload() {
  imageInput.value?.click()
}
function triggerFileUpload() {
  fileInput.value?.click()
}

async function handleImageUpload(e) {
  const files = e.target.files
  if (!files) return
  const validFiles = []
  for (const file of files) {
    if (!file.type.startsWith('image/')) continue
    const reader = new FileReader()
    const previewPromise = new Promise((resolve) => {
      reader.onload = (ev) => resolve(ev.target.result)
    })
    reader.readAsDataURL(file)
    const preview = await previewPromise
    attachments.value.push({
      type: 'image',
      name: file.name,
      preview,
      file,
      uploading: true,
    })
    validFiles.push(file)
  }
  e.target.value = ''
  if (validFiles.length > 0) {
    await uploadToServer(validFiles, 'images')
  }
}

async function handleFileUpload(e) {
  const files = e.target.files
  if (!files) return
  const validFiles = []
  for (const file of files) {
    attachments.value.push({
      type: 'file',
      name: file.name,
      file,
      uploading: true,
    })
    validFiles.push(file)
  }
  e.target.value = ''
  if (validFiles.length > 0) {
    await uploadToServer(validFiles, 'documents')
  }
}

async function uploadToServer(files, type) {
  const formData = new FormData()
  files.forEach(f => formData.append('files', f))
  try {
    const res = await fetch(API + '/files/' + type, {
      method: 'POST',
      body: formData,
    })
    if (!res.ok) throw new Error(await res.text())
    const data = await res.json()
    // 更新附件 URL
    if (data.files) {
      data.files.forEach((uploaded, i) => {
        const att = attachments.value.find(a => a.file && a.name === uploaded.originalName && a.uploading)
        if (att) {
          att.url = uploaded.url
          att.uploading = false
        }
      })
    }
  } catch (e) {
    console.error('Upload failed:', e)
    // 标记上传失败
    attachments.value.forEach(a => { if (a.uploading) a.uploadError = true })
  }
}

function removeAttachment(index) {
  attachments.value.splice(index, 1)
}

function toggleVoiceInput() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    alert('您的浏览器不支持语音输入')
    return
  }
  if (isRecording.value) {
    stopVoiceInput()
  } else {
    startVoiceInput()
  }
}

let recognition = null
function startVoiceInput() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  recognition = new SR()
  recognition.lang = 'zh-CN'
  recognition.interimResults = true
  recognition.continuous = false
  isRecording.value = true
  recognition.onresult = (event) => {
    let transcript = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript
    }
    inputText.value = transcript
  }
  recognition.onerror = () => { stopVoiceInput() }
  recognition.onend = () => { stopVoiceInput() }
  recognition.start()
}

function stopVoiceInput() {
  isRecording.value = false
  if (recognition) {
    recognition.stop()
    recognition = null
  }
}

// ========== API 方法 ==========
const API = '/api'

function authHeaders() {
  const h = { 'Content-Type': 'application/json' }
  if (auth.token) h['Authorization'] = 'Bearer ' + auth.token
  return h
}

// ========== 认证方法 ==========
async function handleRegister() {
  const u = authForm.username.trim()
  const p = authForm.password.trim()
  if (!u || !p) { authForm.error = '请填写用户名和密码'; return }
  if (p.length < 6) { authForm.error = '密码至少6位'; return }
  authForm.loading = true; authForm.error = ''
  try {
    const res = await fetch(API + '/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p }),
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || '注册失败')
    auth.token = data.access_token
    auth.user = { id: data.user_id, username: data.username }
    localStorage.setItem('trippal_token', auth.token)
    await loadConversations()
    if (!s.activeId) await newConversation()
  } catch (e) {
    authForm.error = e.message
  } finally {
    authForm.loading = false
  }
}

async function handleLogin() {
  const u = authForm.username.trim()
  const p = authForm.password.trim()
  if (!u || !p) { authForm.error = '请填写用户名和密码'; return }
  authForm.loading = true; authForm.error = ''
  try {
    const res = await fetch(API + '/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p }),
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || '登录失败')
    auth.token = data.access_token
    auth.user = { id: data.user_id, username: data.username }
    localStorage.setItem('trippal_token', auth.token)
    await loadConversations()
    if (!s.activeId) await newConversation()
  } catch (e) {
    authForm.error = e.message
  } finally {
    authForm.loading = false
  }
}

function handleLogout(reason) {
  auth.token = ''
  auth.user = null
  localStorage.removeItem('trippal_token')
  s.conversations = []
  s.activeId = null
  if (reason) {
    auth.logoutReason = reason
  }
}

// 登录/注册表单
const authForm = reactive({ username: '', password: '', error: '', loading: false })

async function loadConversations() {
  try {
    const res = await fetch(API + '/conversations', { headers: authHeaders() })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    const data = await res.json()
    s.conversations = (data.conversations || []).map(c => ({
      id: c.id,
      title: c.title || '新对话',
      updatedAt: c.updatedAt || Date.now(),
      messages: c.messages || [],
    }))
    if (s.conversations.length > 0 && !s.activeId) {
      s.activeId = s.conversations[0].id
    }
  } catch (e) {
    console.error('loadConversations:', e)
  }
}

async function newConversation() {
  try {
    const res = await fetch(API + '/conversations', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ title: '新对话' }),
    })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    const data = await res.json()
    const conv = {
      id: data.conversation.id,
      title: data.conversation.title || '新对话',
      updatedAt: Date.now(),
      messages: [],
    }
    s.conversations.unshift(conv)
    s.activeId = conv.id
  } catch (e) {
    console.error('newConversation:', e)
  }
}

async function selectConversation(id) {
  s.activeId = id
  try {
    const res = await fetch(API + `/conversations/${id}/messages`, { headers: authHeaders() })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    const data = await res.json()
    const conv = s.conversations.find(c => c.id === id)
    if (conv) conv.messages = data.messages || []
  } catch (e) {
    console.error('selectConversation:', e)
  }
}

async function deleteConversation(id) {
  try {
    const res = await fetch(API + `/conversations/${id}`, { method: 'DELETE', headers: authHeaders() })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    if (!res.ok) {
      const err = await res.text()
      console.error('deleteConversation failed:', res.status, err)
      alert('删除失败：' + (err || '未知错误'))
      return
    }
    const idx = s.conversations.findIndex(c => c.id === id)
    if (idx !== -1) s.conversations.splice(idx, 1)
    if (s.activeId === id) {
      s.activeId = s.conversations.length > 0 ? s.conversations[0].id : null
    }
  } catch (e) {
    console.error('deleteConversation:', e)
    alert('删除失败：' + e.message)
  }
}

// ========== 右键菜单 ==========
const menuConvId = ref(null)
const menuStyle = ref({})

function openMenu(e, conv) {
  e.stopPropagation()
  const rect = e.currentTarget.getBoundingClientRect()
  menuStyle.value = { top: rect.bottom + 4 + 'px', right: (window.innerWidth - rect.right) + 'px' }
  menuConvId.value = conv.id
}

function closeMenu() { menuConvId.value = null }

// ========== 重命名弹窗 ==========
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
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    if (!res.ok) throw new Error(await res.text())
    const data = await res.json()
    const conv = s.conversations.find(c => c.id === id)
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
  if (confirm('确定删除该对话？')) await deleteConversation(id)
}

// ========== 发送消息 + SSE 流式接收 ==========
async function sendMessage() {
  const text = inputText.value.trim()
  const hasAttachments = attachments.value.length > 0
  if (!text && !hasAttachments || s.loading) return
  inputText.value = ''

  // 自动创建对话
  if (!s.activeId) await newConversation()
  const conv = s.conversations.find(c => c.id === s.activeId)
  if (!conv) return
  if (!conv.messages) conv.messages = []

  // 构建用户消息内容（含附件）
  let content = text
  const attachmentPayloads = []
  if (hasAttachments) {
    const fileNames = attachments.value.map(a => {
      const payload = {
        type: a.type,
        name: a.name,
      }
      if (a.url) payload.url = a.url
      // 图片类型带上 base64 数据，让后端可以传给多模态大模型
      if (a.type === 'image' && a.preview) {
        payload.base64 = a.preview
      }
      attachmentPayloads.push(payload)
      return a.name
    }).join('、')
    content = (text ? text + '\n' : '') + '[附件: ' + fileNames + ']'
  }

  // 用户消息
  const userMsg = { id: 'u_' + Date.now(), role: 'user', content, timestamp: Date.now() }
  conv.messages.push(userMsg)
  if (conv.title === '新对话') {
    const newTitle = text.slice(0, 15) + (text.length > 15 ? '...' : '')
    conv.title = newTitle
    fetch(API + `/conversations/${conv.id}`, {
      method: 'PATCH',
      headers: authHeaders(),
      body: JSON.stringify({ title: newTitle }),
    }).catch(e => console.error('sync title:', e))
  }
  conv.updatedAt = Date.now()

  // 清除附件
  attachments.value = []

  // AI 占位消息
  const aiMsg = { id: 'a_' + Date.now(), role: 'assistant', content: '', timestamp: Date.now() }
  conv.messages.push(aiMsg)

  s.loading = true
  scrollBottom()

  try {
    const body = { content }
    if (attachmentPayloads.length > 0) {
      body.attachments = attachmentPayloads
    }
    const res = await fetch(API + `/conversations/${conv.id}/messages`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify(body),
    })
    if (!res.ok) {
      if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
      const errText = await res.text()
      let errMsg = errText
      try {
        const errJson = JSON.parse(errText)
        errMsg = errJson.detail || errJson.message || errText
      } catch (_) {}
      throw new Error(errMsg)
    }
    if (!res.body) throw new Error('No response body')

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buf = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      const lines = buf.split('\n')
      buf = lines.pop() || ''
      for (const line of lines) {
        const t = line.trim()
        if (!t.startsWith('data:')) continue
        const json = t.startsWith('data: ') ? t.slice(6) : t.slice(5)
        try {
          const ev = JSON.parse(json)
          if (ev.type === 'text') {
            aiMsg.content += ev.content || ''
            conv.updatedAt = Date.now()
            scrollBottom()
          } else if (ev.type === 'done') {
            // done
          } else if (ev.type === 'error') {
            if (!aiMsg.content) aiMsg.content = '错误：' + ev.error
          }
        } catch (_) {}
      }
    }
  } catch (e) {
    if (!aiMsg.content) {
      const msg = e.message || '网络异常'
      // 避免展示原始 JSON 或技术性错误信息
      if (msg.includes('{') && msg.includes('}')) {
        try {
          const parsed = JSON.parse(msg)
          aiMsg.content = '抱歉，请求遇到问题：' + (parsed.detail || parsed.message || '请稍后重试')
        } catch (_) {
          aiMsg.content = '抱歉，服务暂不可用，请稍后重试'
        }
      } else {
        aiMsg.content = '抱歉，' + msg
      }
    }
  } finally {
    s.loading = false
    scrollBottom()
  }
}

function scrollBottom() {
  nextTick(() => {
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight
    }
  })
}

// ========== 辅助 ==========
function formatTime(ts) {
  const d = new Date(ts), now = new Date(), diff = now - d
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前'
  if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前'
  return [d.getMonth()+1, d.getDate()].join('/') + ' ' + [d.getHours(), d.getMinutes()].map(n=>String(n).padStart(2,'0')).join(':')
}

function isWarningMsg(content) {
  if (!content) return false
  return /搜索失败|搜索.*超时|搜索.*不可用|搜索遇到问题|请求失败|请求超时|服务暂不可用|timed\s*out/i.test(content)
}

const activeConv = () => s.conversations.find(c => c.id === s.activeId)

// ========== 初始化 ==========
onMounted(async () => {
  // 如果有 token，尝试获取用户信息
  if (auth.token) {
    try {
      const res = await fetch(API + '/auth/me', {
        headers: { 'Authorization': 'Bearer ' + auth.token }
      })
      if (res.ok) {
        const data = await res.json()
        auth.user = { id: data.id, username: data.username }
        await loadConversations()
        if (!s.activeId) await newConversation()
      } else {
        handleLogout('登录已失效，请重新登录')
      }
    } catch (e) {
      console.error('auth check failed:', e)
    }
  }
})

// ========== 移动端侧栏 ==========
const sidebarOpen = ref(true)
const isMobile = () => window.innerWidth < 768
function checkMobile() { sidebarOpen.value = !isMobile() }
function toggleSidebar() { sidebarOpen.value = !sidebarOpen.value }
function onSelectConv(id) { selectConversation(id); if (isMobile()) sidebarOpen.value = false }
onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
})
</script>

<template>
  <!-- ========== 登录/注册页 ========== -->
  <div v-if="!auth.user" class="auth-page">
    <div class="auth-card">
      <div class="auth-logo">
        <svg viewBox="0 0 40 40" width="44" height="44" fill="none">
          <defs>
            <linearGradient id="logoGrad" x1="0" y1="0" x2="40" y2="40">
              <stop offset="0%" stop-color="#4A90D9"/>
              <stop offset="50%" stop-color="#5BA0E8"/>
              <stop offset="100%" stop-color="#64B5F6"/>
            </linearGradient>
          </defs>
          <rect width="40" height="40" rx="12" fill="url(#logoGrad)"/>
          <circle cx="20" cy="16" r="6" fill="white" opacity="0.95"/>
          <path d="M8 30c0-6.6 5.4-12 12-12s12 5.4 12 12" fill="white" opacity="0.85"/>
          <circle cx="24" cy="10" r="2.5" fill="#FFD93D"/>
        </svg>
        <span class="auth-brand">TripPal</span>
      </div>
      <p class="auth-desc">你的智能旅行伙伴，AI 驱动的旅游推荐助手</p>

      <!-- Session 过期提示 -->
      <div v-if="auth.logoutReason" class="auth-expired">{{ auth.logoutReason }}</div>
      <!-- 错误提示 -->
      <div v-if="authForm.error" class="auth-error">{{ authForm.error }}</div>

      <form @submit.prevent="auth.mode === 'login' ? handleLogin() : handleRegister()" class="auth-form">
        <div class="auth-field">
          <label>用户名</label>
          <input v-model="authForm.username" type="text" placeholder="请输入用户名" autocomplete="username" />
        </div>
        <div class="auth-field">
          <label>密码</label>
          <input v-model="authForm.password" type="password" placeholder="请输入密码" autocomplete="current-password" />
        </div>
        <button type="submit" class="auth-btn" :disabled="authForm.loading">
          {{ authForm.loading ? '请稍候...' : (auth.mode === 'login' ? '登 录' : '注 册') }}
        </button>
      </form>

      <p class="auth-switch">
        {{ auth.mode === 'login' ? '还没有账号？' : '已有账号？' }}
        <a href="#" @click.prevent="auth.mode = auth.mode === 'login' ? 'register' : 'login'; authForm.error = ''; auth.logoutReason = ''">
          {{ auth.mode === 'login' ? '立即注册' : '去登录' }}
        </a>
      </p>
    </div>
  </div>

  <!-- ========== 主应用 ========== -->
  <div v-else class="app">
    <!-- 侧边栏 -->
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
        <button class="btn-new" @click="newConversation">+ 开始新旅程</button>
      </div>
      <div class="sidebar-list">
        <div
          v-for="c in [...s.conversations].sort((a,b) => b.updatedAt - a.updatedAt)"
          :key="c.id"
          class="sidebar-item"
          :class="{ active: c.id === s.activeId }"
          @click="onSelectConv(c.id)"
        >
          <span class="sidebar-title">{{ c.title }}</span>
          <button class="btn-more" @click="openMenu($event, c)" title="更多操作">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><circle cx="12" cy="5" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="12" cy="19" r="2"/></svg>
          </button>
        </div>
      </div>
      <!-- 用户信息 & 退出 -->
      <div class="sidebar-footer">
        <div class="user-info">
          <span class="user-avatar">{{ auth.user?.username?.[0]?.toUpperCase() || '?' }}</span>
          <span class="user-name">{{ auth.user?.username }}</span>
        </div>
        <button class="btn-logout" @click="handleLogout" title="退出登录">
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
        <button class="context-menu-item" @click="startRename(s.conversations.find(c=>c.id===menuConvId))">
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

    <!-- 遮罩 -->
    <div v-if="sidebarOpen && isMobile()" class="overlay" @click="sidebarOpen = false"></div>

    <!-- 主聊天区 -->
    <div class="main">
      <!-- 顶栏 -->
      <header class="topbar">
        <button class="btn-menu" @click="toggleSidebar">☰</button>
        <span class="topbar-title">{{ activeConv()?.title || 'TripPal 旅游助手' }}</span>
        <span v-if="s.loading" class="topbar-badge">● 回复中</span>
        <button class="btn-collapse" @click="toggleSidebar" :title="sidebarOpen ? '收起侧边栏' : '展开侧边栏'">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <template v-if="sidebarOpen">
              <polyline points="11 17 6 12 11 7"/>
              <polyline points="18 17 13 12 18 7"/>
            </template>
            <template v-else>
              <polyline points="13 17 18 12 13 7"/>
              <polyline points="6 17 11 12 6 7"/>
            </template>
          </svg>
        </button>
      </header>

      <!-- 消息区 -->
      <div ref="scrollRef" class="msg-area">
        <template v-if="activeConv()">
          <div v-if="!activeConv().messages.length && !s.loading" class="empty">
            <div class="empty-illustration">
              <svg viewBox="0 0 200 140" width="180" height="126" fill="none">
                <circle cx="100" cy="70" r="55" fill="url(#globeGrad)" opacity="0.15"/>
                <defs>
                  <radialGradient id="globeGrad">
                    <stop offset="0%" stop-color="#5BA0E8"/>
                    <stop offset="100%" stop-color="#4A90D9"/>
                  </radialGradient>
                </defs>
                <ellipse cx="100" cy="70" rx="45" ry="38" stroke="#5BA0E8" stroke-width="2" fill="none" opacity="0.3"/>
                <ellipse cx="100" cy="70" rx="18" ry="38" stroke="#5BA0E8" stroke-width="1.5" fill="none" opacity="0.2"/>
                <line x1="55" y1="70" x2="145" y2="70" stroke="#5BA0E8" stroke-width="1.5" opacity="0.2"/>
                <path d="M70 35 Q100 25 130 35" stroke="#4A90D9" stroke-width="2" fill="none" opacity="0.3"/>
                <circle cx="85" cy="55" r="3" fill="#5BA0E8" opacity="0.4"/>
                <circle cx="115" cy="60" r="2" fill="#64B5F6" opacity="0.5"/>
                <circle cx="100" cy="85" r="2.5" fill="#5BA0E8" opacity="0.3"/>
                <path d="M140 50 L155 35" stroke="#64B5F6" stroke-width="2.5" stroke-linecap="round"/>
                <path d="M150 38 L158 38 M154 34 L154 42" stroke="#FFD93D" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </div>
            <h2>准备好探索世界了吗？</h2>
            <p>告诉我你想去哪儿，我来帮你规划完美旅程</p>
            <div class="quick-btns">
              <button @click="inputText='推荐几个适合夏天去的国内旅游景点'; sendMessage()">🏖️ 夏日旅行推荐</button>
              <button @click="inputText='帮我规划一个3天的成都美食之旅'; sendMessage()">🍜 美食之旅</button>
              <button @click="inputText='推荐适合亲子游的目的地和行程安排'; sendMessage()">👨‍👩‍👧 亲子出游</button>
              <button @click="inputText='一个人去云南旅行，有什么建议吗'; sendMessage()">🎒 独自旅行</button>
              <button @click="inputText='推荐几个性价比高的出国旅游目的地'; sendMessage()">✈️ 出国旅行</button>
              <button @click="inputText='周末两天能去哪里玩，推荐一下'; sendMessage()">🌿 周末短途</button>
            </div>
          </div>
          <div v-for="m in activeConv().messages" :key="m.id" class="msg" :class="'msg-' + m.role">
            <div class="msg-bubble">
              <div v-if="m.role === 'assistant'" class="msg-text markdown-body" :class="{ 'msg-warning': isWarningMsg(m.content) }" v-html="renderMarkdown(m.content) || '思考中...'"></div>
              <div v-else class="msg-text">{{ m.content || (s.loading && m.role === 'assistant' ? '思考中...' : '') }}</div>
              <div class="msg-time">{{ formatTime(m.timestamp) }}</div>
            </div>
          </div>
        </template>
        <div v-else class="empty">
          <div class="empty-illustration">
            <svg viewBox="0 0 200 140" width="180" height="126" fill="none">
              <circle cx="100" cy="70" r="55" fill="url(#globeGrad)" opacity="0.08"/>
              <path d="M140 50 L155 35" stroke="#64B5F6" stroke-width="2.5" stroke-linecap="round"/>
              <path d="M150 38 L158 38 M154 34 L154 42" stroke="#FFD93D" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </div>
          <h2>开启你的旅行规划</h2>
          <p>点击左侧 "+ 开始新旅程" 开始对话</p>
        </div>
      </div>

      <!-- 输入框 -->
      <div class="input-bar">
        <!-- 附件预览 -->
        <div v-if="attachments.length > 0" class="attachments-preview">
          <div v-for="(att, i) in attachments" :key="i" class="attachment-item" :class="{ 'upload-error': att.uploadError }">
            <div v-if="att.type === 'image'" class="attachment-img-wrap">
              <img :src="att.preview" class="attachment-img" />
              <div v-if="att.uploading" class="attachment-loading">⏳</div>
              <div v-if="att.uploadError" class="attachment-error">❌</div>
            </div>
            <div v-else class="attachment-file-wrap">
              <svg viewBox="0 0 24 24" width="20" height="20" :fill="att.uploadError ? '#ef4444' : '#6366f1'"><path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zM6 20V4h7v5h5v11H6z"/></svg>
              <span class="attachment-file-name">{{ att.name }}</span>
              <span v-if="att.uploading" class="attachment-status">上传中...</span>
              <span v-if="att.uploadError" class="attachment-status error">上传失败</span>
              <span v-if="!att.uploading && !att.uploadError && att.url" class="attachment-status success">✓</span>
            </div>
            <button class="attachment-remove" @click="removeAttachment(i)" title="移除">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>
            </button>
          </div>
        </div>
        <form @submit.prevent="sendMessage" class="input-form">
          <!-- 左侧工具按钮 -->
          <div class="input-tools-left">
            <button type="button" class="tool-btn" title="上传图片" @click="triggerImageUpload">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z"/></svg>
            </button>
            <button type="button" class="tool-btn" title="上传文件" @click="triggerFileUpload">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm4 18H6V4h7v5h5v11zm-6-7l-4 4h8l-4-4z"/></svg>
            </button>
          </div>
          <input
            v-model="inputText"
            type="text"
            placeholder="想去哪儿玩？告诉我你的需求..."
            :disabled="s.loading"
            class="input-field"
            autofocus
          />
          <!-- 隐藏的文件上传input -->
          <input ref="imageInput" type="file" accept="image/*" multiple class="file-hidden" @change="handleImageUpload" />
          <input ref="fileInput" type="file" accept=".pdf,.doc,.docx,.txt,.md,.csv,.xlsx,.pptx" multiple class="file-hidden" @change="handleFileUpload" />
          <!-- 语音按钮 -->
          <button type="button" class="tool-btn voice-btn" title="语音输入" @click="toggleVoiceInput" :class="{ recording: isRecording }">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.3-3c0 3-2.54 5.1-5.3 5.1S6.7 14 6.7 11H5c0 3.42 2.72 6.23 6 6.72V21h2v-3.28c3.28-.49 6-3.3 6-6.72h-1.7z"/></svg>
          </button>
          <!-- 发送按钮 -->
          <button type="submit" :disabled="s.loading || (!inputText.trim() && attachments.length === 0)" class="btn-send">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M2 21l21-9L2 3v7l15 2-15 2v7z"/></svg>
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<style>
/* ========== 全局变量 ========== */
:root {
  --primary: #4A90D9;
  --primary-dark: #3A7BC8;
  --primary-light: #EBF4FD;
  --accent: #5BA0E8;
  --accent-light: #EDF5FC;
  --sky: #64B5F6;
  --sky-light: #E8F4FD;
  --bg: #F4F8FC;
  --sidebar-bg: #FFFFFF;
  --chat-bg: #FFFFFF;
  --border: #D6E4F0;
  --text: #3A4A5A;
  --text-secondary: #8FA3B5;
  --text-heading: #1E3040;
  --user-bg: linear-gradient(135deg, #4A90D9, #5BA0E8);
  --user-text: #FFFFFF;
  --ai-bg: #F0F5FB;
  --ai-text: #3A4A5A;
  --radius: 16px;
  --radius-sm: 10px;
  --shadow: 0 1px 3px rgba(0,0,0,.06);
  --transition: 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  --sidebar-width: 280px;
  --topbar-height: 56px;
  --input-height: 68px;
}

* { margin: 0; padding: 0; box-sizing: border-box; }

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: var(--bg);
  color: var(--text);
  font-size: 15px;
  line-height: 1.6;
  overflow: hidden;
}

/* ========== 布局 ========== */
.app { display: flex; height: 100vh; width: 100vw; overflow: hidden; }

/* ========== 侧边栏 ========== */
.sidebar {
  width: var(--sidebar-width);
  min-width: var(--sidebar-width);
  background: var(--sidebar-bg);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  transition: margin var(--transition), opacity var(--transition);
  z-index: 10;
}
.sidebar.closed { margin-left: calc(-1 * var(--sidebar-width)); opacity: 0; pointer-events: none; }

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.sidebar-logo {
  display: flex;
  align-items: center;
  gap: 12px;
}
.logo-icon {
  width: 40px; height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(74,144,217,0.25);
}
.sidebar-brand {
  font-size: 20px;
  font-weight: 800;
  color: var(--text-heading);
  letter-spacing: -0.5px;
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.btn-new {
  width: 100%;
  padding: 11px;
  border: 1.5px solid #D6E4F0;
  border-radius: 12px;
  background: linear-gradient(135deg, #F4F8FC, #EBF4FD);
  color: #4A90D9;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all .25s ease;
  box-shadow: 0 2px 8px rgba(74,144,217,0.08);
}
.btn-new:hover { background: linear-gradient(135deg, #4A90D9, #5BA0E8); color: white; border-color: transparent; transform: translateY(-1px); box-shadow: 0 4px 16px rgba(74,144,217,0.25); }

.sidebar-list { flex: 1; overflow-y: auto; padding: 8px; }
.sidebar-item {
  display: flex;
  align-items: center;
  padding: 11px 14px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition);
  gap: 8px;
  position: relative;
}
.sidebar-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 0;
  background: linear-gradient(180deg, #4A90D9, #5BA0E8);
  border-radius: 0 3px 3px 0;
  transition: height 0.25s ease;
}
.sidebar-item:hover { background: #F0F5FB; }
.sidebar-item.active { background: var(--primary-light); color: var(--primary); }
.sidebar-item.active::before { height: 60%; }
.sidebar-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 500;
}
.sidebar-item.active .sidebar-title { font-weight: 600; }
.btn-more {
  width: 28px; height: 28px;
  border: none; background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  border-radius: 6px;
  display: flex; align-items: center; justify-content: center;
  opacity: 0; transition: opacity var(--transition), background var(--transition);
  flex-shrink: 0;
}
.sidebar-item:hover .btn-more { opacity: 1; }
.btn-more:hover { background: #e2e8f0; color: var(--text); }

/* ========== 重命名弹窗 ========== */
.dialog-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(2px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  animation: fadeIn .2s ease;
}
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
.dialog-box {
  background: white;
  border-radius: 16px;
  padding: 28px 32px;
  width: 400px;
  max-width: 90vw;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  animation: dialogIn .25s ease;
}
@keyframes dialogIn {
  from { opacity: 0; transform: scale(0.9) translateY(10px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.dialog-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-heading);
  margin-bottom: 20px;
}
.dialog-input {
  width: 100%;
  padding: 12px 16px;
  border: 1.5px solid #d1d5db;
  border-radius: 10px;
  font-size: 15px;
  font-family: inherit;
  color: var(--text);
  outline: none;
  transition: border-color .2s ease, box-shadow .2s ease;
  box-sizing: border-box;
}
.dialog-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(74, 144, 217, 0.15);
}
.dialog-input::placeholder {
  color: #9ca3af;
}
.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}
.dialog-btn {
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all .2s ease;
  border: none;
}
.dialog-btn-cancel {
  background: #f3f4f6;
  color: #4b5563;
}
.dialog-btn-cancel:hover {
  background: #e5e7eb;
}
.dialog-btn-confirm {
  background: var(--primary);
  color: white;
}
.dialog-btn-confirm:hover {
  background: #4f46e5;
}

/* ========== 右键菜单 ========== */
.menu-overlay {
  position: fixed; inset: 0; z-index: 999;
}
.context-menu {
  position: fixed; z-index: 1000;
  background: white;
  border-radius: 10px;
  box-shadow: 0 4px 24px rgba(0,0,0,.12), 0 0 0 1px rgba(0,0,0,.05);
  padding: 6px;
  min-width: 150px;
  animation: menuIn .15s ease;
}
@keyframes menuIn {
  from { opacity: 0; transform: scale(.95) translateY(-4px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.context-menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 9px 12px;
  border: none;
  background: transparent;
  font-size: 14px;
  color: var(--text);
  cursor: pointer;
  border-radius: 6px;
  font-family: inherit;
  transition: background var(--transition);
}
.context-menu-item:hover { background: var(--bg); }
.context-menu-item.danger { color: #ef4444; }
.context-menu-item.danger:hover { background: #fee2e2; }

/* ========== 遮罩 ========== */
.overlay {
  display: none;
  position: fixed; inset: 0;
  background: rgba(0,0,0,.4);
  z-index: 9;
}
@media (max-width: 768px) {
  .overlay { display: block; }
  .sidebar { position: fixed; left: 0; top: 0; height: 100%; box-shadow: 4px 0 20px rgba(0,0,0,.1); }
  .sidebar.closed { margin-left: calc(-1 * var(--sidebar-width)); }
}

/* ========== 主区 ========== */
.main { flex: 1; display: flex; flex-direction: column; min-width: 0; background: var(--chat-bg); }

.topbar {
  height: var(--topbar-height);
  min-height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 24px;
  border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, #F4F8FC, #FFFFFF);
}
.btn-menu {
  width: 36px; height: 36px;
  border: none; background: transparent;
  font-size: 18px; cursor: pointer;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-secondary);
  transition: all .15s ease;
}
.btn-menu:hover { background: var(--bg); color: var(--text); }
@media (min-width: 769px) { .btn-menu { display: none; } }

/* 右上角收缩侧边栏按钮 */
.btn-collapse {
  width: 36px; height: 36px;
  border: none; background: transparent;
  cursor: pointer;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-secondary);
  transition: all 0.2s ease;
  flex-shrink: 0;
}
.btn-collapse:hover {
  background: var(--bg);
  color: var(--primary);
}
.btn-collapse svg {
  transition: transform 0.3s ease;
}
@media (max-width: 768px) {
  .btn-collapse { display: none; }
}

.topbar-title {
  flex: 1;
  font-size: 16px;
  font-weight: 700;
  color: var(--text-heading);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 8px;
}
.topbar-title::before {
  content: '🌍';
  font-size: 18px;
}
.topbar-badge {
  font-size: 12px;
  color: #4A90D9;
  font-weight: 600;
  background: var(--primary-light);
  padding: 5px 12px;
  border-radius: 999px;
  animation: badgePulse 2s ease-in-out infinite;
}
@keyframes badgePulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

/* ========== 消息区 ========== */
.msg-area {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px;
  display: flex;
  flex-direction: column;
  gap: 18px;
  background: linear-gradient(180deg, #F4F8FC 0%, #FFFFFF 30%);
}

.msg {
  display: flex;
  max-width: 75%;
  animation: fadeIn .3s ease;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.msg-user { align-self: flex-end; }
.msg-assistant { align-self: flex-start; }
.msg-tool { align-self: center; max-width: 90%; }

.msg-bubble {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.msg-user .msg-bubble { align-items: flex-end; }
.msg-assistant .msg-bubble { align-items: flex-start; }

.msg-text {
  padding: 14px 20px;
  border-radius: var(--radius);
  font-size: 15px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}
.msg-user .msg-text {
  background: var(--user-bg);
  color: var(--user-text);
  border-bottom-right-radius: 6px;
  box-shadow: 0 4px 16px rgba(74,144,217,0.2);
}
.msg-assistant .msg-text {
  background: var(--ai-bg);
  color: var(--ai-text);
  border-bottom-left-radius: 6px;
  border: 1px solid #D6E4F0;
}
.msg-assistant .msg-warning {
  background: linear-gradient(135deg, #FFF8E1, #FFF3CD);
  border: 1px solid #FFE082;
  color: #8D6E00;
}
.msg-assistant .msg-warning strong {
  color: #6D5200;
}
.msg-assistant .msg-warning blockquote {
  border-left-color: #FFC107;
  background: rgba(255,193,7,0.08);
  color: #8D6E00;
}
.msg-tool .msg-text {
  background: linear-gradient(135deg, #EBF4FD, #E3F0FA);
  color: #3A7BC8;
  font-size: 13px;
  font-family: 'SF Mono', 'Fira Code', monospace;
  border: 1px solid #C5D9F0;
  border-radius: 10px;
}

/* ========== Markdown 渲染样式 ========== */
.markdown-body {
  white-space: normal;
}
.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4 {
  margin: 16px 0 8px;
  font-weight: 700;
  line-height: 1.4;
}
.markdown-body h1 { font-size: 1.5em; border-bottom: 2px solid #C5D9F0; padding-bottom: 6px; }
.markdown-body h2 { font-size: 1.3em; border-bottom: 1px solid #D6E4F0; padding-bottom: 4px; }
.markdown-body h3 { font-size: 1.15em; }
.markdown-body h4 { font-size: 1.05em; }

.markdown-body p {
  margin: 8px 0;
}
.markdown-body ul,
.markdown-body ol {
  padding-left: 24px;
  margin: 8px 0;
}
.markdown-body li {
  margin: 4px 0;
}
.markdown-body strong {
  font-weight: 700;
  color: #2A6DB5;
}
.markdown-body em {
  font-style: italic;
  color: #5A8FBF;
}
.markdown-body a {
  color: #4A90D9;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.markdown-body a:hover {
  color: #3A7BC8;
}
.markdown-body blockquote {
  margin: 12px 0;
  padding: 8px 16px;
  border-left: 4px solid #4A90D9;
  background: rgba(74,144,217,0.06);
  border-radius: 0 8px 8px 0;
  color: #5A7A9A;
}
.markdown-body blockquote p {
  margin: 4px 0;
}

/* 代码块 */
.markdown-body pre.hljs {
  margin: 12px 0;
  padding: 14px 18px;
  border-radius: 12px;
  background: #1E1E2E;
  color: #CDD6F4;
  font-size: 13px;
  line-height: 1.6;
  overflow-x: auto;
  border: 1px solid #313244;
}
.markdown-body pre.hljs code {
  font-family: 'Cascadia Code', 'Fira Code', 'SF Mono', 'Consolas', monospace;
  background: none;
  padding: 0;
  font-size: 13px;
}
.markdown-body code {
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(74,144,217,0.1);
  color: #2A6DB5;
  font-family: 'Cascadia Code', 'Fira Code', 'SF Mono', 'Consolas', monospace;
  font-size: 0.9em;
}

/* 表格 */
.markdown-body table {
  width: 100%;
  margin: 12px 0;
  border-collapse: collapse;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,0.05);
}
.markdown-body th,
.markdown-body td {
  padding: 10px 14px;
  border: 1px solid #D6E4F0;
  text-align: left;
  font-size: 14px;
}
.markdown-body th {
  background: linear-gradient(135deg, #E8F2FB, #DEEAFA);
  font-weight: 700;
  color: #2A5A8A;
}
.markdown-body tr:nth-child(even) td {
  background: #F4F8FC;
}

/* 分割线 */
.markdown-body hr {
  margin: 16px 0;
  border: none;
  border-top: 1px solid #D6E4F0;
}

/* 图片 */
.markdown-body img {
  max-width: 100%;
  border-radius: 10px;
  margin: 8px 0;
}

.msg-time {
  font-size: 11px;
  color: var(--text-secondary);
  padding: 0 6px;
}

/* ========== 空状态 ========== */
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 10px;
  color: var(--text-secondary);
  padding: 40px 20px;
}
.empty-illustration {
  margin-bottom: 16px;
  animation: floatGlobe 4s ease-in-out infinite;
}
@keyframes floatGlobe {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-10px); }
}
.empty h2 {
  font-size: 24px;
  font-weight: 800;
  color: var(--text-heading);
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.empty p {
  font-size: 15px;
  color: #8FA3B5;
  margin-bottom: 4px;
}
.quick-btns {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
  justify-content: center;
  max-width: 500px;
}
.quick-btns button {
  padding: 10px 20px;
  border: 1.5px solid #D6E4F0;
  border-radius: 999px;
  background: white;
  font-size: 14px;
  cursor: pointer;
  color: var(--text);
  transition: all var(--transition);
  font-weight: 500;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.quick-btns button:hover {
  border-color: #4A90D9;
  background: linear-gradient(135deg, #EBF4FD, #E8F4FD);
  color: #4A90D9;
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(74,144,217,0.15);
}

/* ========== 输入栏 ========== */
.input-bar {
  padding: 12px 20px 20px;
  background: var(--chat-bg);
  border-top: 1px solid var(--border);
}
.attachments-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
  padding: 0 4px;
}
.attachment-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  background: #f1f5f9;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  font-size: 13px;
}
.attachment-item.upload-error {
  background: #fef2f2;
  border-color: #fecaca;
}
.attachment-img-wrap {
  position: relative;
  width: 48px; height: 48px;
  border-radius: 8px;
  overflow: hidden;
}
.attachment-img {
  width: 100%; height: 100%;
  object-fit: cover;
}
.attachment-loading, .attachment-error {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0,0,0,.3);
  font-size: 18px;
  color: white;
}
.attachment-file-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
}
.attachment-file-name {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text);
  font-size: 13px;
}
.attachment-status {
  font-size: 11px;
  color: #94a3b8;
  flex-shrink: 0;
}
.attachment-status.error { color: #ef4444; }
.attachment-status.success { color: #22c55e; font-weight: 700; }
.attachment-remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: none;
  background: #ef4444;
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  transition: transform .15s ease;
}
.attachment-remove:hover { transform: scale(1.15); }

.input-form {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #F4F8FC;
  border: 1.5px solid #D6E4F0;
  border-radius: 20px;
  padding: 6px 8px;
  transition: border-color .25s ease, box-shadow .25s ease;
  box-shadow: 0 2px 12px rgba(0,0,0,0.03);
}
.input-form:focus-within {
  border-color: #4A90D9;
  box-shadow: 0 0 0 4px rgba(74,144,217,0.08), 0 4px 16px rgba(74,144,217,0.06);
}

/* 左侧工具按钮 */
.input-tools-left {
  display: flex;
  gap: 2px;
  padding-left: 4px;
}
.tool-btn {
  width: 38px;
  height: 38px;
  border: none;
  background: transparent;
  color: #C4B5A5;
  border-radius: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all .2s ease;
  flex-shrink: 0;
}
.tool-btn:hover {
  background: #EBF4FD;
  color: #4A90D9;
}

/* 语音按钮 */
.voice-btn.recording {
  background: #fef2f2;
  color: #ef4444;
  animation: pulse 1.2s infinite;
}
@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.3); }
  50% { box-shadow: 0 0 0 8px rgba(239, 68, 68, 0); }
}

.input-field {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 15px;
  padding: 10px 4px;
  outline: none;
  color: var(--text);
  font-family: inherit;
  min-width: 0;
}
.input-field::placeholder { color: #C4B5A5; }

/* 隐藏文件input */
.file-hidden { display: none; }

.btn-send {
  width: 42px; height: 42px;
  border: none;
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  color: white;
  border-radius: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all .25s ease;
  flex-shrink: 0;
  box-shadow: 0 4px 14px rgba(74,144,217,0.3);
}
.btn-send:hover:not(:disabled) {
  transform: scale(1.06);
  box-shadow: 0 6px 20px rgba(74,144,217,0.4);
}
.btn-send:disabled { opacity: 0.35; cursor: not-allowed; box-shadow: none; }

/* ========== 滚动条 ========== */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #C5D9F0; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #A8C5E0; }

/* ========== 登录/注册页 ========== */
.auth-page {
  width: 100vw; height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #E8F4FD 0%, #F4F8FC 40%, #FFFFFF 100%);
}
.auth-card {
  background: white;
  border-radius: 20px;
  padding: 48px 40px;
  width: 420px;
  max-width: 92vw;
  box-shadow: 0 20px 60px rgba(74,144,217,0.12), 0 0 0 1px rgba(74,144,217,0.06);
  text-align: center;
  animation: authIn 0.5s ease;
}
@keyframes authIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.auth-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-bottom: 8px;
}
.auth-brand {
  font-size: 28px;
  font-weight: 800;
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.auth-desc {
  color: #8FA3B5;
  font-size: 14px;
  margin-bottom: 28px;
}
.auth-error {
  background: #FFF2F0;
  border: 1px solid #FFCCC7;
  border-radius: 10px;
  padding: 10px 16px;
  color: #CF1322;
  font-size: 13px;
  margin-bottom: 16px;
  text-align: left;
}
.auth-expired {
  background: #FFF8E6;
  border: 1px solid #FFD591;
  border-radius: 10px;
  padding: 12px 16px;
  color: #AD6800;
  font-size: 13px;
  margin-bottom: 16px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  text-align: left;
  line-height: 1.6;
}
.auth-expired::before {
  content: '⏳';
  flex-shrink: 0;
  font-size: 16px;
}
.auth-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.auth-field {
  text-align: left;
}
.auth-field label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: #5A7A9A;
  margin-bottom: 6px;
}
.auth-field input {
  width: 100%;
  padding: 12px 16px;
  border: 1.5px solid #D6E4F0;
  border-radius: 12px;
  font-size: 15px;
  font-family: inherit;
  color: var(--text);
  outline: none;
  transition: border-color .25s ease, box-shadow .25s ease;
  box-sizing: border-box;
}
.auth-field input:focus {
  border-color: #4A90D9;
  box-shadow: 0 0 0 3px rgba(74,144,217,0.1);
}
.auth-field input::placeholder { color: #C4B5A5; }
.auth-btn {
  width: 100%;
  padding: 13px;
  border: none;
  border-radius: 12px;
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  color: white;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: all .25s ease;
  margin-top: 8px;
  box-shadow: 0 4px 16px rgba(74,144,217,0.25);
}
.auth-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 6px 24px rgba(74,144,217,0.35);
}
.auth-btn:disabled { opacity: 0.6; cursor: not-allowed; }
.auth-switch {
  margin-top: 20px;
  font-size: 14px;
  color: #8FA3B5;
}
.auth-switch a {
  color: #4A90D9;
  font-weight: 600;
  text-decoration: none;
  margin-left: 4px;
}
.auth-switch a:hover { text-decoration: underline; }

/* ========== 侧边栏底部用户信息 ========== */
.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}
.user-avatar {
  width: 32px; height: 32px;
  border-radius: 10px;
  background: linear-gradient(135deg, #4A90D9, #5BA0E8);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  flex-shrink: 0;
}
.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.btn-logout {
  width: 32px; height: 32px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all .2s ease;
  flex-shrink: 0;
}
.btn-logout:hover {
  background: #FEF2F2;
  color: #EF4444;
}
</style>
