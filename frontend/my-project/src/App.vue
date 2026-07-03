<script setup>
import { reactive, ref, onMounted } from 'vue'
import { API, authHeaders, parseError, friendlyError } from './utils/api.js'
import AuthPage from './components/AuthPage.vue'
import Sidebar from './components/Sidebar.vue'
import ChatArea from './components/ChatArea.vue'
import InputBar from './components/InputBar.vue'

// ========== 认证状态 ==========
const auth = reactive({
  user: null,
  token: localStorage.getItem('trippal_token') || '',
  logoutReason: '',
})

// ========== 状态 ==========
const s = reactive({
  conversations: [],
  activeId: null,
  loading: false,
})

const chatAreaRef = ref(null)
const inputBarRef = ref(null)

// ========== 认证回调 ==========
function onLoginSuccess({ token, user }) {
  console.log('[App] onLoginSuccess 被调用, token:', token, 'user:', user)
  auth.token = token
  auth.user = user
  auth.logoutReason = ''
  localStorage.setItem('trippal_token', token)
  loadConversations().then(() => {
    if (!s.activeId) newConversation()
  })
}

function handleLogout(reason) {
  auth.token = ''
  auth.user = null
  localStorage.removeItem('trippal_token')
  s.conversations = []
  s.activeId = null
  if (reason) auth.logoutReason = reason
}

// ========== 对话管理 ==========
async function loadConversations() {
  try {
    const res = await fetch(API + '/conversations', { headers: authHeaders() })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    if (!res.ok) { console.error('loadConversations status:', res.status); return }
    const text = await res.text()
    if (!text) { console.error('loadConversations: empty response'); return }
    const data = JSON.parse(text)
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
    if (!res.ok) { console.error('newConversation status:', res.status); return }
    const text = await res.text()
    if (!text) { console.error('newConversation: empty response'); return }
    const data = JSON.parse(text)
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
  if (!id) { s.activeId = null; return }
  s.activeId = id
  try {
    const res = await fetch(API + `/conversations/${id}/messages`, { headers: authHeaders() })
    if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
    if (!res.ok) { console.error('selectConversation status:', res.status); return }
    const text = await res.text()
    if (!text) { console.error('selectConversation: empty response'); return }
    const data = JSON.parse(text)
    const conv = s.conversations.find(c => c.id === id)
    if (conv) conv.messages = data.messages || []
  } catch (e) {
    console.error('selectConversation:', e)
  }
}

// ========== 发送消息 + SSE 流式接收 ==========
async function sendMessage({ text, attachmentPayloads }) {
  if (s.loading) return

  if (!s.activeId) await newConversation()
  const conv = s.conversations.find(c => c.id === s.activeId)
  if (!conv) return
  if (!conv.messages) conv.messages = []

  let content = text
  if (attachmentPayloads.length > 0) {
    const fileNames = attachmentPayloads.map(a => a.name).join('、')
    content = (text ? text + '\n' : '') + '[附件: ' + fileNames + ']'
  }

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

  const aiMsg = { id: 'a_' + Date.now(), role: 'assistant', content: '', timestamp: Date.now() }
  conv.messages.push(aiMsg)

  s.loading = true
  chatAreaRef.value?.scrollBottom()

  try {
    const body = { content: text }
    if (attachmentPayloads.length > 0) body.attachments = attachmentPayloads
    const res = await fetch(API + `/conversations/${conv.id}/messages`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify(body),
    })
    if (!res.ok) {
      if (res.status === 401) { handleLogout('登录已失效，请重新登录'); return }
      throw new Error(await parseError(res))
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
            chatAreaRef.value?.scrollBottom()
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
      aiMsg.content = friendlyError(e.message || '网络异常')
    }
  } finally {
    s.loading = false
    chatAreaRef.value?.scrollBottom()
  }
}

function quickSend(text) {
  if (inputBarRef.value) {
    inputBarRef.value.inputText = text
  }
  sendMessage({ text, attachmentPayloads: [] })
}

// ========== 移动端侧栏 ==========
const sidebarOpen = ref(true)
const isMobile = ref(false)

function checkMobile() { isMobile.value = window.innerWidth < 768; sidebarOpen.value = !isMobile.value }
onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
})

// ========== 初始化 ==========
onMounted(async () => {
  if (auth.token) {
    try {
      const res = await fetch(API + '/auth/me', {
        headers: { 'Authorization': 'Bearer ' + auth.token }
      })
      if (res.ok) {
        const text = await res.text()
        if (!text) { console.error('auth/me: empty response'); return }
        const data = JSON.parse(text)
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

const activeConv = () => s.conversations.find(c => c.id === s.activeId)
</script>

<template>
  <AuthPage v-if="!auth.user" :logoutReason="auth.logoutReason" @login-success="onLoginSuccess" />

  <div v-else class="app">
    <Sidebar
      :conversations="s.conversations"
      :activeId="s.activeId"
      :sidebarOpen="sidebarOpen"
      :username="auth.user?.username"
      @select="selectConversation"
      @new="newConversation"
      @update:sidebarOpen="(v) => sidebarOpen = v"
      @logout="handleLogout"
    />

    <div v-if="sidebarOpen && isMobile" class="overlay" @click="sidebarOpen = false"></div>

    <div class="main">
      <header class="topbar">
        <button class="btn-menu" @click="sidebarOpen = !sidebarOpen">☰</button>
        <span class="topbar-title">{{ activeConv()?.title || 'TripPal 旅游助手' }}</span>
        <span v-if="s.loading" class="topbar-badge">● 回复中</span>
        <button class="btn-collapse" @click="sidebarOpen = !sidebarOpen" :title="sidebarOpen ? '收起侧边栏' : '展开侧边栏'">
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

      <ChatArea
        ref="chatAreaRef"
        :conversation="activeConv()"
        :loading="s.loading"
        @quick-send="quickSend"
      />

      <InputBar
        ref="inputBarRef"
        :loading="s.loading"
        @send="sendMessage"
      />
    </div>
  </div>
</template>

<style>
/* ========== 全局变量 ========== */
::root {
  --primary: #4A90D9;
  --primary-dark: #3A7BC8;
  --primary-light: #EBF4FD;
  --accent: #5BA0E8;
  --accent-light: #EDF5FC;
  --sky: #64B5F6;
  --sky-light: #E8F4FD;
  --bg: #F4F8FC;
  --sidebar-bg: #F8FAFD;
  --chat-bg: #F8FAFD;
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
.dialog-input::placeholder { color: #9ca3af; }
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
.dialog-btn-cancel { background: #f3f4f6; color: #4b5563; }
.dialog-btn-cancel:hover { background: #e5e7eb; }
.dialog-btn-confirm { background: var(--primary); color: white; }
.dialog-btn-confirm:hover { background: #4f46e5; }

/* ========== 右键菜单 ========== */
.menu-overlay { position: fixed; inset: 0; z-index: 999; }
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
  background: linear-gradient(180deg, #FFFFFF, #F8FAFD);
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
.btn-collapse:hover { background: var(--bg); color: var(--primary); }
.btn-collapse svg { transition: transform 0.3s ease; }
@media (max-width: 768px) { .btn-collapse { display: none; } }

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
.topbar-title::before { content: '🌍'; font-size: 18px; }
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
  background: #F8FAFD;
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
.msg-assistant .msg-warning strong { color: #6D5200; }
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
.markdown-body { white-space: normal; }
.markdown-body h1, .markdown-body h2, .markdown-body h3, .markdown-body h4 {
  margin: 16px 0 8px;
  font-weight: 700;
  line-height: 1.4;
}
.markdown-body h1 { font-size: 1.5em; border-bottom: 2px solid #C5D9F0; padding-bottom: 6px; }
.markdown-body h2 { font-size: 1.3em; border-bottom: 1px solid #D6E4F0; padding-bottom: 4px; }
.markdown-body h3 { font-size: 1.15em; }
.markdown-body h4 { font-size: 1.05em; }
.markdown-body p { margin: 8px 0; }
.markdown-body ul, .markdown-body ol { padding-left: 24px; margin: 8px 0; }
.markdown-body li { margin: 4px 0; }
.markdown-body strong { font-weight: 700; color: #2A6DB5; }
.markdown-body em { font-style: italic; color: #5A8FBF; }
.markdown-body a { color: #4A90D9; text-decoration: underline; text-underline-offset: 2px; }
.markdown-body a:hover { color: #3A7BC8; }
.markdown-body blockquote {
  margin: 12px 0;
  padding: 8px 16px;
  border-left: 4px solid #4A90D9;
  background: rgba(74,144,217,0.06);
  border-radius: 0 8px 8px 0;
  color: #5A7A9A;
}
.markdown-body blockquote p { margin: 4px 0; }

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

.markdown-body table {
  width: 100%;
  margin: 12px 0;
  border-collapse: collapse;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,0.05);
}
.markdown-body th, .markdown-body td {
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
.markdown-body tr:nth-child(even) td { background: #F4F8FC; }
.markdown-body hr { margin: 16px 0; border: none; border-top: 1px solid #D6E4F0; }
.markdown-body img { max-width: 100%; border-radius: 10px; margin: 8px 0; }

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
  background: #F8FAFD;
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
.attachment-item.upload-error { background: #fef2f2; border-color: #fecaca; }
.attachment-img-wrap {
  position: relative;
  width: 48px; height: 48px;
  border-radius: 8px;
  overflow: hidden;
}
.attachment-img { width: 100%; height: 100%; object-fit: cover; }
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
.attachment-file-wrap { display: flex; align-items: center; gap: 6px; }
.attachment-file-name {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text);
  font-size: 13px;
}
.attachment-status { font-size: 11px; color: #94a3b8; flex-shrink: 0; }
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
.input-tools-left { display: flex; gap: 2px; padding-left: 4px; }
.tool-btn {
  width: 38px; height: 38px;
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
.tool-btn:hover { background: #EBF4FD; color: #4A90D9; }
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
.btn-send:hover:not(:disabled) { transform: scale(1.06); box-shadow: 0 6px 20px rgba(74,144,217,0.4); }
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
.auth-desc { color: #8FA3B5; font-size: 14px; margin-bottom: 28px; }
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
.auth-expired::before { content: '⏳'; flex-shrink: 0; font-size: 16px; }
.auth-form { display: flex; flex-direction: column; gap: 16px; }
.auth-field { text-align: left; }
.auth-field label { display: block; font-size: 13px; font-weight: 600; color: #5A7A9A; margin-bottom: 6px; }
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
.auth-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 6px 24px rgba(74,144,217,0.35); }
.auth-btn:disabled { opacity: 0.6; cursor: not-allowed; }
.auth-switch { margin-top: 20px; font-size: 14px; color: #8FA3B5; }
.auth-switch a { color: #4A90D9; font-weight: 600; text-decoration: none; margin-left: 4px; }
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
.user-info { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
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
.btn-logout:hover { background: #FEF2F2; color: #EF4444; }
</style>
