<script setup>
import { ref, nextTick, watch } from 'vue'
import { renderMarkdown } from '../utils/markdown.js'
import { formatTime, isWarningMsg } from '../utils/time.js'

const props = defineProps({
  conversation: Object,
  loading: Boolean,
})

const scrollRef = ref(null)

function scrollBottom() {
  nextTick(() => {
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight
    }
  })
}

watch(() => props.conversation?.messages?.length, scrollBottom)
watch(() => props.loading, (v) => { if (v) scrollBottom() })

defineExpose({ scrollBottom })
</script>

<template>
  <div ref="scrollRef" class="msg-area">
    <template v-if="conversation">
      <!-- 空状态 -->
      <div v-if="!conversation.messages.length && !loading" class="empty">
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
          <button @click="$emit('quick-send', '推荐几个适合夏天去的国内旅游景点')">🏖️ 夏日旅行推荐</button>
          <button @click="$emit('quick-send', '帮我规划一个3天的成都美食之旅')">🍜 美食之旅</button>
          <button @click="$emit('quick-send', '推荐适合亲子游的目的地和行程安排')">👨‍👩‍👧 亲子出游</button>
          <button @click="$emit('quick-send', '一个人去云南旅行，有什么建议吗')">🎒 独自旅行</button>
          <button @click="$emit('quick-send', '推荐几个性价比高的出国旅游目的地')">✈️ 出国旅行</button>
          <button @click="$emit('quick-send', '周末两天能去哪里玩，推荐一下')">🌿 周末短途</button>
        </div>
      </div>
      <!-- 消息列表 -->
      <div v-for="m in conversation.messages" :key="m.id" class="msg" :class="'msg-' + m.role">
        <div class="msg-bubble">
          <div v-if="m.role === 'assistant'" class="msg-text markdown-body" :class="{ 'msg-warning': isWarningMsg(m.content) }" v-html="renderMarkdown(m.content) || '思考中...'"></div>
          <div v-else class="msg-text">{{ m.content || (loading && m.role === 'assistant' ? '思考中...' : '') }}</div>
          <div class="msg-time">{{ formatTime(m.timestamp) }}</div>
        </div>
      </div>
    </template>
    <!-- 无对话 -->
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
</template>
