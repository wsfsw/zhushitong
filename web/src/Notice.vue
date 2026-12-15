<script setup>
import { ref, computed } from 'vue'
import { api } from './api.js'

const props = defineProps({ noticeId: { type: String, default: '' } })
const emit = defineEmits(['close', 'open', 'ask'])
const notice = ref(null)
const error = ref('')
api.request('/notices/' + encodeURIComponent(props.noticeId)).then(result => {
  if (result.ok) notice.value = result.data
  else error.value = result.error
})
const copyMessage = ref('')
const expired = computed(() => {
  const date = Date.parse(`${notice.value?.date || ''}T00:00:00`)
  if (!Number.isFinite(date)) return false
  const expires = new Date(date)
  expires.setFullYear(expires.getFullYear() + 1)
  return Date.now() > expires.getTime()
})

async function copySource() {
  if (!notice.value) return
  const text = [
    `通知：${notice.value.title}`,
    `发布部门：${notice.value.department}`,
    `发布日期：${notice.value.date}`,
    `来源：${notice.value.url || notice.value.department || '待核验'}`,
  ].join('\n')
  if (!navigator.clipboard) {
    copyMessage.value = '无法自动复制，请手动查看通知信息'
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    copyMessage.value = '通知来源已复制'
  } catch {
    copyMessage.value = '复制失败，请手动查看通知信息'
  }
}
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
        <span class="source-tag">{{ notice.demo ? '本地演示通知' : '校园通知' }}</span>
        <h1>{{ notice.title }}</h1>
        <p class="meta">{{ notice.department }} · {{ notice.date }}</p>
        <p v-if="notice.withdrawn" class="expired">该通知已撤回，仅保留标题与日期。</p>
        <p v-if="expired" class="expired">该通知可能已过期</p>
        <p v-if="!notice.withdrawn" class="content">{{ notice.body || '内容待补充' }}</p>
        <p v-if="expired && !notice.guide_id" class="expired">现行规定入口待核验</p>
        <div v-if="!notice.withdrawn && notice.attachments?.length" class="attachments">
          <p>附件</p>
          <span v-for="attachment in notice.attachments" :key="attachment">{{ attachment }}（附件请到原公告查看）</span>
        </div>
        <button v-if="notice.guide_id && !notice.withdrawn" class="related" @click="emit('open', notice.guide_id)">
          <span><small>{{ expired ? '现行规定' : '相关事项' }}</small><strong>在读证明办理</strong></span><span class="arrow">›</span>
        </button>
      </div>
      <footer v-if="!notice.withdrawn" class="notice-actions">
        <p class="copy-message" aria-live="polite">{{ copyMessage }}</p>
        <div class="buttons">
          <button class="copy" @click="copySource">复制来源</button>
          <button class="ask" @click="emit('ask', notice.title)">问智能体</button>
        </div>
      </footer>
    </template>
    <p v-else class="hint">加载中…</p>
  </div>
</template>

<style scoped>
.notice-page { min-height: 100vh; min-height: 100dvh; padding-bottom: 105px; background: #f3f6fb; }
.bar { position: sticky; top: 0; z-index: 5; display: flex; height: 48px; align-items: center; gap: 10px; padding: 0 16px; border-bottom: 1px solid #e8edf4; background: rgba(255,255,255,.96); }
.back { width: 28px; padding: 0; border: 0; background: none; color: #315da7; font-size: 25px; line-height: 1; }
.bar-title { color: #30455f; font-size: 15px; font-weight: 650; flex: 1; }
.tag { padding: 3px 8px; border-radius: 10px; background: #edf3fc; color: #426ba9; font-size: 10px; }
.body { margin: 14px 16px; padding: 18px; border-radius: 17px; background: #fff; box-shadow: 0 7px 20px rgba(42, 69, 108, .06); }
.source-tag { display: inline-block; margin-bottom: 11px; padding: 4px 8px; border-radius: 10px; background: #edf3fc; color: #426ba9; font-size: 10px; }
h1 { margin: 0 0 8px; color: #1d2c43; font-size: 20px; line-height: 1.45; }
.meta { margin: 0 0 15px; color: #8492a7; font-size: 12px; }
.expired { margin: 0 0 12px; padding: 8px 10px; border-radius: 8px; background: #fff4dd; color: #966215; font-size: 12px; }
.content { margin: 0; white-space: pre-wrap; color: #31445e; font-size: 14px; line-height: 1.9; overflow-wrap: anywhere; }
.attachments { margin-top: 16px; padding-top: 12px; border-top: 1px solid #e8edf4; color: #8492a7; font-size: 12px; }
.attachments p { margin: 0 0 5px; color: #344b69; font-weight: 650; }
.attachments span { display: block; margin-top: 4px; }
.related { display: flex; width: 100%; align-items: center; justify-content: space-between; margin-top: 18px; padding: 12px; border: 1px solid #e4ebf5; border-radius: 12px; background: #f7f9fc; text-align: left; }
.related small, .related strong { display: block; }
.related small { color: #8492a7; font-size: 10px; }
.related strong { margin-top: 3px; color: #315da7; font-size: 13px; }
.arrow { color: #8492a7; font-size: 22px; }
.notice-actions { position: fixed; z-index: 8; bottom: 0; left: 50%; width: min(100%, 430px); transform: translateX(-50%); padding: 7px 16px calc(10px + env(safe-area-inset-bottom)); border-top: 1px solid #e5eaf1; background: rgba(255,255,255,.97); }
.copy-message { min-height: 15px; color: #6380a7; font-size: 10px; text-align: center; }
.buttons { display: flex; gap: 10px; }
.buttons button { flex: 1; min-height: 43px; border: 0; border-radius: 13px; font-size: 14px; font-weight: 650; }
.copy { background: #edf2f9; color: #315da7; }
.ask { background: #315da7; color: #fff; }
.hint { padding: 40px 16px; color: #8492a7; text-align: center; }
.error { color: #c83d38; }
@media (min-width: 600px) {
  .notice-page { min-height: 100%; }
}
@media (min-width: 600px) and (min-height: 933px) {
  .notice-actions { bottom: calc((100dvh - 932px) / 2); }
}
</style>