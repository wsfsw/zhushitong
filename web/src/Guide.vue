<script setup>
import { ref, onMounted } from 'vue'
import { createClient } from './client.mjs'

const emit = defineEmits(['close', 'ask'])
const api = createClient('http://127.0.0.1:8766')
const guide = ref(null)
const error = ref('')
const loading = ref(true)
const done = ref([])

onMounted(async () => {
  const r = await api.guide()
  if (r.ok) guide.value = r.data
  else error.value = r.error || '加载失败'
  loading.value = false
})

function toggle(key) {
  done.value = done.value.includes(key)
    ? done.value.filter(k => k !== key)
    : [...done.value, key]
}

function materialList(section) {
  return Object.entries(section.content).map(([key, m]) => ({ key, ...m }))
}
</script>

<template>
  <div class="guide">
    <header class="bar">
      <button class="back" @click="emit('close')">←</button>
      <span class="title">{{ guide?.item || '在读证明办理' }}</span>
      <span class="status">{{ guide?.status || '' }}</span>
    </header>

    <p v-if="loading" class="hint">加载中…</p>
    <p v-else-if="error" class="hint error">{{ error }}</p>

    <template v-else-if="guide">
      <div v-for="(sec, i) in guide.sections" :key="i" class="sec">
        <h3>{{ i + 1 }}. {{ sec.title }}</h3>

        <template v-if="sec.title === '材料清单'">
          <label v-for="m in materialList(sec)" :key="m.key" class="mat">
            <input type="checkbox" :checked="done.includes(m.key)" @change="toggle(m.key)" />
            <span>{{ m.name }}</span>
            <em>{{ m.quantity }} · {{ m.form }}</em>
          </label>
        </template>

        <template v-else-if="Array.isArray(sec.content)">
          <p v-for="(line, j) in sec.content" :key="j" class="line">{{ line }}</p>
        </template>

        <template v-else>
          <p class="line">文件：{{ sec.content.title }}（{{ sec.content.clause }}）</p>
          <p class="line">更新：{{ sec.updated }}　兜底：{{ sec.contact }}</p>
          <p class="quote">{{ sec.content.quote }}</p>
        </template>
      </div>

      <button class="ask" @click="emit('ask')">问智能体</button>
      <p class="statement">{{ guide.sections.find(s => s.statement)?.statement }}</p>
    </template>
  </div>
</template>

<style scoped>
.guide { min-height: 100vh; background: #f7f8fa; padding-bottom: 24px; }
.bar { position: sticky; top: 0; display: flex; align-items: center; gap: 8px; background: #fff; padding: 12px 16px; border-bottom: 1px solid #f2f3f5; }
.back { border: 0; background: none; font-size: 20px; line-height: 1; padding: 0 4px; }
.title { font-weight: 600; font-size: 16px; flex: 1; }
.status { font-size: 12px; color: #07c160; }
.sec { background: #fff; margin: 10px 16px; border-radius: 12px; padding: 12px 14px; }
.sec h3 { font-size: 14px; margin: 0 0 10px; color: #323233; }
.line { font-size: 13px; color: #323233; margin: 6px 0; line-height: 1.6; }
.mat { display: flex; align-items: center; gap: 8px; font-size: 13px; padding: 6px 0; }
.mat em { margin-left: auto; color: #969799; font-style: normal; font-size: 12px; }
.quote { font-size: 12px; color: #969799; line-height: 1.6; margin: 8px 0 0; border-left: 3px solid #ebedf0; padding-left: 8px; }
.ask { display: block; width: calc(100% - 32px); margin: 14px 16px 8px; padding: 12px; border: 0; border-radius: 22px; background: #1989fa; color: #fff; font-size: 15px; }
.statement { text-align: center; font-size: 11px; color: #969799; margin: 6px 16px 0; }
.hint { text-align: center; color: #969799; padding: 40px 0; }
.error { color: #ee0a24; }
</style>