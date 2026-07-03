<script setup>
import { reactive, watch } from 'vue'
import { API } from '../utils/api.js'

const props = defineProps({
  logoutReason: { type: String, default: '' }
})

const emit = defineEmits(['login-success'])

const auth = reactive({
  mode: 'login',
  logoutReason: props.logoutReason,
})

// 保持 logoutReason 与父组件同步
watch(() => props.logoutReason, (v) => { auth.logoutReason = v })

const form = reactive({
  username: '',
  password: '',
  error: '',
  loading: false,
})

async function handleRegister() {
  const u = form.username.trim()
  const p = form.password.trim()
  if (!u || !p) { form.error = '请填写用户名和密码'; return }
  if (p.length < 6) { form.error = '密码至少6位'; return }
  form.loading = true; form.error = ''
  try {
    const res = await fetch(API + '/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p }),
    })
    const text = await res.text()
    const data = text ? JSON.parse(text) : {}
    if (!res.ok) throw new Error(data.detail || '注册失败')
    emit('login-success', { token: data.access_token, user: { id: data.user_id, username: data.username } })
  } catch (e) {
    form.error = e.message === 'Unexpected end of JSON input' ? '服务器繁忙，请稍后重试' : e.message
  } finally {
    form.loading = false
  }
}

async function handleLogin() {
  const u = form.username.trim()
  const p = form.password.trim()
  if (!u || !p) { form.error = '请填写用户名和密码'; return }
  form.loading = true; form.error = ''
  try {
    const res = await fetch(API + '/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: u, password: p }),
    })
    const text = await res.text()
    const data = text ? JSON.parse(text) : {}
    if (!res.ok) throw new Error(data.detail || '登录失败')
    emit('login-success', { token: data.access_token, user: { id: data.user_id, username: data.username } })
  } catch (e) {
    form.error = e.message === 'Unexpected end of JSON input' ? '服务器繁忙，请稍后重试' : (e.message || '网络异常')
  } finally {
    form.loading = false
  }
}

function switchMode() {
  auth.mode = auth.mode === 'login' ? 'register' : 'login'
  form.error = ''
  auth.logoutReason = ''
}
</script>

<template>
  <div class="auth-page">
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

      <div v-if="auth.logoutReason" class="auth-expired">{{ auth.logoutReason }}</div>
      <div v-if="form.error" class="auth-error">{{ form.error }}</div>

      <form @submit.prevent="auth.mode === 'login' ? handleLogin() : handleRegister()" class="auth-form">
        <div class="auth-field">
          <label>用户名</label>
          <input v-model="form.username" type="text" placeholder="请输入用户名" autocomplete="username" />
        </div>
        <div class="auth-field">
          <label>密码</label>
          <input v-model="form.password" type="password" placeholder="请输入密码" autocomplete="current-password" />
        </div>
        <button type="submit" class="auth-btn" :disabled="form.loading">
          {{ form.loading ? '请稍候...' : (auth.mode === 'login' ? '登 录' : '注 册') }}
        </button>
      </form>

      <p class="auth-switch">
        {{ auth.mode === 'login' ? '还没有账号？' : '已有账号？' }}
        <a href="#" @click.prevent="switchMode">
          {{ auth.mode === 'login' ? '立即注册' : '去登录' }}
        </a>
      </p>
    </div>
  </div>
</template>
