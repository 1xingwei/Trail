<script setup>
import { ref, nextTick } from 'vue'

const props = defineProps({
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['send'])

const text = ref('')
const textareaRef = ref(null)

function autoResize() {
  const el = textareaRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}

function onKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    doSend()
  }
}

function doSend() {
  const trimmed = text.value.trim()
  if (!trimmed || props.disabled) return
  emit('send', trimmed)
  text.value = ''
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.style.height = 'auto'
    }
  })
}

function focus() {
  textareaRef.value?.focus()
}

defineExpose({ focus })
</script>

<template>
  <div class="chat-input-wrap">
    <div class="chat-input-inner">
      <textarea
        ref="textareaRef"
        v-model="text"
        class="chat-textarea"
        placeholder="输入你的问题..."
        :disabled="disabled"
        rows="1"
        @input="autoResize"
        @keydown="onKeydown"
      ></textarea>
      <button
        class="send-btn"
        :class="{ 'send-btn--active': text.trim() && !disabled }"
        :disabled="!text.trim() || disabled"
        @click="doSend"
        title="发送 (Enter)"
      >
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none">
          <path
            d="M3 12l18-9-4 18-6-3-4 2 2-6z"
            fill="currentColor"
          />
        </svg>
      </button>
    </div>
    <p class="input-hint">Enter 发送，Shift+Enter 换行</p>
  </div>
</template>

<style scoped>
.chat-input-wrap {
  border-top: 1px solid var(--input-border);
  background: var(--input-area-bg);
  padding: 12px 16px 8px;
}

.chat-input-inner {
  max-width: 800px;
  margin: 0 auto;
  position: relative;
  display: flex;
  align-items: flex-end;
}

.chat-textarea {
  flex: 1;
  resize: none;
  border: 1px solid var(--input-border);
  border-radius: var(--input-radius);
  background: var(--input-bg);
  color: var(--text-h);
  font-size: 15px;
  line-height: 1.5;
  padding: 10px 48px 10px 16px;
  font-family: inherit;
  outline: none;
  transition: border-color 0.2s;
  max-height: 200px;
  overflow-y: auto;
}

.chat-textarea:focus {
  border-color: var(--input-focus-border);
}

.chat-textarea::placeholder {
  color: var(--text);
}

.chat-textarea:disabled {
  opacity: 0.6;
}

.send-btn {
  position: absolute;
  right: 8px;
  bottom: 8px;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: none;
  background: var(--input-border);
  color: #999;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.send-btn--active {
  background: var(--primary);
  color: #fff;
}

.send-btn--active:hover {
  background: var(--primary-hover);
}

.send-btn:disabled {
  cursor: not-allowed;
}

.input-hint {
  max-width: 800px;
  margin: 6px auto 0;
  font-size: 12px;
  color: var(--text);
  text-align: center;
  opacity: 0.6;
}
</style>
