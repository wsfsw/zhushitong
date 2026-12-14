<script setup>
import { ref, onMounted } from 'vue'
import { createClient } from './client.mjs'

const props = defineProps({ noticeId: { type: String, default: '' } })
const emit = defineEmits(['close', 'open'])
const api = createClient('http://127.0.0.1:8766')
const notice = ref(null)
const error = ref('')

onMounted(async () => {
  const r = await api.request('/notices/' + encodeURIComponent(props.noticeId))
  if (r.ok) notice.value = r.data
  else error.value = r.error || '加载失败'
})
</script>

<template>
  <div class="notice-page">
    <header class="bar">
      <button class="back" @click="emit('close')">←</button>
      <span class="bar-title">通知</span>
      <span v-if="notice?.demo" class="tag">演示数据</span>
    </header>

    <p v-if="error" class="hint error">{{ error }}</p>
    <template v-else-if="notice">
      <div class="body">
        <h2>{{ notice.title }}</h2>
        <p class="meta">{{ notice.department }} · {{ notice.date }}</p>
        <p class="content">{{ notice.body }}</p>
        <button v-if="notice.guide_id" class="open" @click="emit('open', notice.guide_id)">查看相关指南</button>
      </div>
    </template>
    <p v-else class="hint">加载中…</p>
  </div>
</template>

<style scoped>
.notice-page { min-height: 100vh; background: #f7f8fa; }
.bar { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 8px; background: #fff; padding: 12px 16px; border-bottom: 1px solid #f2f3f5; }
.back { border: 0; background: none; font-size: 20px; line-height: 1; padding: 0 4px; }
.bar-title { font-weight: 600; font-size: 16px; flex: 1; }
.tag { font-size: 10px; color: #969799; background: #f2f3f5; border-radius: 8px; padding: 2px 6px; }
.body { background: #fff; margin: 12px 16px; border-radius: 12px; padding: 16px; }
h2 { font-size: 18px; margin: 0 0 6px; color: #323233; }
.meta { font-size: 12px; color: #969799; margin: 0 0 12px; }
.content { font-size: 14px; color: #323233; line-height: 1.8; margin: 0 0 16px; }
.open { border: 0; background: #1989fa; color: #fff; border-radius: 20px; padding: 10px 20px; font-size: 14px; }
.hint { text-align: center; color: #969799; padding: 40px 0; }
.error { color: #ee0a24; }
</style>