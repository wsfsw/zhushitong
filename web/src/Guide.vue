<script setup>
import { ref, computed, onMounted } from 'vue'
import { createClient } from './client.mjs'

const emit = defineEmits(['close', 'ask'])
const api = createClient('http://127.0.0.1:8766')
const guide = ref(null)
const error = ref('')
const loading = ref(true)
const done = ref([])
const checklistError = ref('')
const copyMessage = ref('')
const sourceSection = computed(() => guide.value?.sections.find(section => section.title === '信息来源'))

onMounted(async () => {
  const r = await api.guide()
  if (r.ok) {
    guide.value = r.data
    const saved = await api.checklist(guide.value)
    if (saved.ok && saved.data.materials) {
      done.value = Object.entries(saved.data.materials)
        .filter(([, state]) => state === '已准备')
        .map(([key]) => key)
    } else if (saved.ok) {
      checklistError.value = saved.data.status || '清单状态需要重新核验'
    } else if (!saved.ok) {
      checklistError.value = '清单状态暂未同步，请稍后重试'
    }
  } else error.value = r.error || '加载失败'
  loading.value = false
})

async function toggle(key, checked) {
  const updated = checked
    ? [...new Set([...done.value, key])]
    : done.value.filter(item => item !== key)
  done.value = updated
  const result = await api.checklist(guide.value, updated)
  checklistError.value = result.ok
    ? result.data.materials ? '' : result.data.status || '清单状态需要重新核验'
    : '清单状态暂未同步，请稍后重试'
}

async function copySource() {
  const source = sourceSection.value
  const content = source?.content || {}
  const text = [
    content.title && `文件：${content.title}`,
    content.clause && `条款：${content.clause}`,
    source?.updated && `更新时间：${source.updated}`,
    content.url && `原文链接：${content.url}`,
    content.quote && `原文摘录：${content.quote}`,
    source?.contact && `兜底窗口：${source.contact}`,
  ].filter(Boolean).join('\n')

  if (!text || !navigator.clipboard) {
    copyMessage.value = '无法自动复制，请手动查看来源信息'
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    copyMessage.value = '来源信息已复制'
  } catch {
    copyMessage.value = '复制失败，请手动查看来源信息'
  }
}

function materialList(section) {
  return Object.entries(section.content).map(([key, m]) => ({ key, ...m }))
}
</script>

<template>
  <div class="guide">
    <header class="bar">
      <button class="back" @click="emit('close')">←</button>
      <span class="bar-title">事项详情</span>
      <span class="bar-space"></span>
    </header>

    <p v-if="loading" class="hint">加载中…</p>
    <p v-else-if="error" class="hint error">{{ error }}</p>

    <template v-else-if="guide">
      <section class="guide-head">
        <h1>{{ guide.item || '在读证明办理' }}</h1>
        <div class="guide-meta">
          <span>{{ guide.department || '主管部门待核验' }}</span>
          <span>更新于 {{ guide.updated || '待核验' }}</span>
          <span class="status" :class="{ invalid: guide.status !== '有效' }">{{ guide.status || '待核验' }}</span>
        </div>
        <p v-if="guide.notice" class="notice-banner" :class="{ warning: guide.status !== '有效' }">{{ guide.notice }}</p>
      </section>

      <div v-for="(sec, i) in guide.sections" :key="i" class="sec">
        <h2><span class="number">{{ i + 1 }}</span>{{ sec.title }}</h2>

        <template v-if="sec.title === '材料清单'">
          <div class="material-table">
            <div class="material-head"><span>材料</span><span>份数 / 形式</span><span>获取方式</span></div>
            <label v-for="m in materialList(sec)" :key="m.key" class="mat">
              <span class="mat-name"><input type="checkbox" :checked="done.includes(m.key)" @change="toggle(m.key, $event.target.checked)" /><span>{{ m.name || '该字段待核验' }}</span></span>
              <span>{{ m.quantity || '待核验' }}<small>{{ m.form && m.form !== m.quantity ? ` · ${m.form}` : '' }}</small></span>
              <span>{{ m.obtain || '待核验' }}</span>
              <span class="mat-required" :class="{ optional: m.required === false }">
                {{ m.required === true ? '必需' : m.required === false ? '可选' : '待核验' }}
              </span>
            </label>
          </div>
          <p v-if="checklistError" class="inline-note">{{ checklistError }}</p>
        </template>

        <template v-else-if="Array.isArray(sec.content)">
          <p v-for="(line, j) in sec.content" :key="j" class="line">
            <span v-if="sec.title === '办理流程'" class="step-number">{{ j + 1 }}</span>{{ line || '该字段待核验' }}
          </p>
        </template>

        <template v-else>
          <div class="source-box">
            <p><strong>文件</strong>{{ sec.content?.title || '待核验' }}</p>
            <p><strong>条款</strong>{{ sec.content?.clause || '待核验' }}</p>
            <p><strong>发布日期</strong>{{ sec.content?.published || '待核验' }}</p>
            <p><strong>更新时间</strong>{{ sec.updated || '待核验' }}</p>
            <p><strong>兜底窗口</strong>{{ sec.contact || guide.contact || '待核验' }}</p>
            <p v-if="sec.content?.url"><strong>链接占位</strong>{{ sec.content.url }}</p>
          </div>
          <p class="quote">{{ sec.content?.quote || '来源原文待核验' }}</p>
          <p class="statement">{{ sec.statement || '内容整理自公开指南，最终以窗口答复为准' }}</p>
        </template>
      </div>

      <footer class="guide-footer">
        <p class="copy-message" aria-live="polite">{{ copyMessage }}</p>
        <div class="guide-actions">
          <button class="copy" @click="copySource">复制来源</button>
          <button class="ask" @click="emit('ask')">问智能体</button>
        </div>
        <p class="footer-statement">内容整理自公开指南，最终以窗口答复为准</p>
      </footer>
    </template>
  </div>
</template>

<style scoped>
.guide { min-height: 100vh; min-height: 100dvh; padding-bottom: 132px; background: #f3f6fb; }
.bar { position: sticky; top: 0; z-index: 3; display: flex; height: 48px; align-items: center; gap: 10px; padding: 0 16px; border-bottom: 1px solid #e8edf4; background: rgba(255,255,255,.96); }
.back { width: 28px; padding: 0; border: 0; background: transparent; color: #315da7; font-size: 25px; line-height: 1; }
.bar-title { color: #30455f; font-size: 15px; font-weight: 650; }
.bar-space { flex: 1; }
.guide-head { padding: 20px 18px 16px; background: #fff; }
.guide-head h1 { margin: 0 0 9px; color: #1c2c43; font-size: 21px; line-height: 1.35; }
.guide-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; color: #8492a7; font-size: 11px; }
.status { padding: 3px 9px; border-radius: 12px; background: #eaf5ee; color: #318454; font-size: 10px; font-weight: 650; }
.status.invalid { background: #fff3dc; color: #a56a12; }
.notice-banner { margin-top: 12px; padding: 9px 11px; border-radius: 9px; background: #edf4fe; color: #426ba9; font-size: 12px; line-height: 1.5; }
.notice-banner.warning { background: #fff4dd; color: #966215; }
.sec { margin: 12px 16px; padding: 15px; border-radius: 17px; background: #fff; box-shadow: 0 7px 20px rgba(42, 69, 108, .06); }
.sec h2 { display: flex; align-items: center; gap: 9px; margin: 0 0 12px; color: #315da7; font-size: 15px; font-weight: 700; }
.number { display: grid; width: 21px; height: 21px; place-items: center; border-radius: 6px; background: #315da7; color: #fff; font-size: 12px; }
.material-table { overflow-x: auto; }
.material-head, .mat { display: grid; grid-template-columns: minmax(100px, 1.15fr) minmax(85px, .9fr) minmax(80px, .9fr); gap: 8px; align-items: center; min-width: 290px; }
.material-head { padding: 0 0 8px; color: #8392a8; font-size: 11px; }
.mat { position: relative; min-height: 48px; padding: 8px 0; border-top: 1px solid #e8edf4; color: #31445e; font-size: 12px; line-height: 1.45; }
.mat-name { display: flex; align-items: center; gap: 6px; }
.mat input { width: 15px; height: 15px; margin: 0; accent-color: #315da7; }
.mat small { display: block; color: #8b98aa; font-size: 10px; }
.mat-required { position: absolute; right: 0; bottom: 1px; color: #8b98aa; font-size: 9px; }
.mat-required.optional { color: #6880a2; }
.line { display: flex; align-items: flex-start; gap: 9px; margin: 8px 0; color: #31445e; font-size: 13px; line-height: 1.65; }
.line:last-child { margin-bottom: 0; }
.step-number { display: grid; flex: 0 0 20px; width: 20px; height: 20px; place-items: center; margin-top: 1px; border-radius: 50%; background: #edf3fc; color: #315da7; font-size: 11px; font-weight: 700; }
.source-box { padding: 11px 12px; border-radius: 12px; background: #f5f8fc; }
.source-box p { display: flex; gap: 8px; margin: 5px 0; color: #60738e; font-size: 12px; line-height: 1.5; overflow-wrap: anywhere; }
.source-box strong { flex: 0 0 58px; color: #344b69; font-weight: 650; }
.source-box a { color: #315da7; overflow-wrap: anywhere; }
.quote { margin: 10px 0 0; padding-left: 10px; border-left: 3px solid #cad7e9; color: #7d8da4; font-size: 12px; line-height: 1.65; }
.statement { margin: 10px 0 0; color: #8492a7; font-size: 11px; line-height: 1.55; }
.inline-note { margin: 8px 0 0; color: #a36a18; font-size: 11px; }
.guide-footer { position: fixed; z-index: 8; bottom: 0; left: 50%; width: min(100%, 430px); transform: translateX(-50%); padding: 7px 16px calc(9px + env(safe-area-inset-bottom)); border-top: 1px solid #e5eaf1; background: rgba(255,255,255,.97); }
.copy-message { min-height: 15px; color: #6380a7; font-size: 10px; text-align: center; }
.guide-actions { display: flex; gap: 10px; }
.copy, .ask { flex: 1; min-height: 43px; border: 0; border-radius: 13px; font-size: 14px; font-weight: 650; }
.copy { background: #edf2f9; color: #315da7; }
.ask { background: #315da7; color: #fff; }
.footer-statement { margin-top: 5px; color: #8392a8; font-size: 10px; text-align: center; }
.hint { padding: 40px 16px; color: #8492a7; text-align: center; }
.error { color: #c83d38; }
@media (min-width: 600px) {
  .guide { min-height: 100%; }
}
@media (min-width: 600px) and (min-height: 933px) {
  .guide-footer { bottom: calc((100dvh - 932px) / 2); }
}
</style>