<script setup>
import { ref } from 'vue'
import { API } from '../utils/api.js'

const props = defineProps({
  loading: Boolean,
})

const emit = defineEmits(['send'])

const inputText = ref('')
const imageInput = ref(null)
const fileInput = ref(null)
const attachments = ref([])
const isRecording = ref(false)

// 附件管理
function triggerImageUpload() { imageInput.value?.click() }
function triggerFileUpload() { fileInput.value?.click() }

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
    attachments.value.push({ type: 'image', name: file.name, preview, file, uploading: true })
    validFiles.push(file)
  }
  e.target.value = ''
  if (validFiles.length > 0) await uploadToServer(validFiles, 'images')
}

async function handleFileUpload(e) {
  const files = e.target.files
  if (!files) return
  const validFiles = []
  for (const file of files) {
    attachments.value.push({ type: 'file', name: file.name, file, uploading: true })
    validFiles.push(file)
  }
  e.target.value = ''
  if (validFiles.length > 0) await uploadToServer(validFiles, 'documents')
}

async function uploadToServer(files, type) {
  const token = localStorage.getItem('trippal_token') || ''
  const formData = new FormData()
  files.forEach(f => formData.append('files', f))
  try {
    const res = await fetch(API + '/files/' + type, {
      method: 'POST',
      headers: token ? { 'Authorization': 'Bearer ' + token } : {},
      body: formData,
    })
    if (!res.ok) throw new Error(await res.text())
    const text = await res.text()
    const data = text ? JSON.parse(text) : {}
    if (data.files) {
      data.files.forEach((uploaded, i) => {
        const att = attachments.value.find(a => a.file && a.name === uploaded.originalName && a.uploading)
        if (att) { att.url = uploaded.url; att.uploading = false }
      })
    }
  } catch (e) {
    console.error('Upload failed:', e)
    attachments.value.forEach(a => { if (a.uploading) a.uploadError = true })
  }
}

function removeAttachment(index) { attachments.value.splice(index, 1) }

// 语音输入
function toggleVoiceInput() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    alert('您的浏览器不支持语音输入'); return
  }
  isRecording.value ? stopVoiceInput() : startVoiceInput()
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
  if (recognition) { recognition.stop(); recognition = null }
}

// 发送消息
function handleSend() {
  const text = inputText.value.trim()
  const hasAttachments = attachments.value.length > 0
  if ((!text && !hasAttachments) || props.loading) return

  const attachmentPayloads = []
  if (hasAttachments) {
    attachments.value.forEach(a => {
      const payload = { type: a.type, name: a.name }
      if (a.url) payload.url = a.url
      if (a.type === 'image' && a.preview) payload.base64 = a.preview
      attachmentPayloads.push(payload)
    })
  }

  emit('send', { text, attachmentPayloads })
  inputText.value = ''
  attachments.value = []
}

defineExpose({ inputText })
</script>

<template>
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
    <form @submit.prevent="handleSend" class="input-form">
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
        :disabled="loading"
        class="input-field"
        autofocus
      />
      <input ref="imageInput" type="file" accept="image/*" multiple class="file-hidden" @change="handleImageUpload" />
      <input ref="fileInput" type="file" accept=".pdf,.doc,.docx,.txt,.md,.csv,.xlsx,.pptx" multiple class="file-hidden" @change="handleFileUpload" />
      <button type="button" class="tool-btn voice-btn" title="语音输入" @click="toggleVoiceInput" :class="{ recording: isRecording }">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.3-3c0 3-2.54 5.1-5.3 5.1S6.7 14 6.7 11H5c0 3.42 2.72 6.23 6 6.72V21h2v-3.28c3.28-.49 6-3.3 6-6.72h-1.7z"/></svg>
      </button>
      <button type="submit" :disabled="loading || (!inputText.trim() && attachments.length === 0)" class="btn-send">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M2 21l21-9L2 3v7l15 2-15 2v7z"/></svg>
      </button>
    </form>
  </div>
</template>
