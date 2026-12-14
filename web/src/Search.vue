<script setup>
import { ref, watch } from 'vue'
import { createClient } from './client.mjs'

const emit = defineEmits(['close', 'open', 'ask'])
const api = createClient('http://127.0.0.1:8766')
const q = ref('')
const data = ref(null)
const loading = ref(false)
let timer

watch(q, () => {
  clearTimeout(timer)
  const value = q.value.trim()
  if (!value) { data.value = null; return }
  timer = setTimeout(async () => {
    loading.value = true
    const r = await api.request('/search?q=' + encodeURIComponent(value))
    loading.value = false
    data.value = r.ok ? r.data : { groups: [], suggest: [] }
  }, 200)
})
</script>

<template>
  <div class="search-page">
    <header class="bar">
      <button class="back" @click="emit('close')">←</button>
      <input v-model="q" class="input" placeholder="搜索事项、活动、组织、地点" autofocus />
    </header>

    <div class="body">
      <p v-if="!q.trim()" class="hint">输入“在”“开证明”试试</p>
      <p v-else-if="loading" class="hint">搜索中…</p>

      <template v-else-if="data">
        <div v-for="g in data.groups" :key="g.name" class="group">
          <p class="group-title">{{ g.name }} · {{ g.total }}</p>
          <div v-for="r in g.results" :key="r.guide_id" class="item" @click="emit('open', r.guide_id)">
            <span class="item-title">{{ r.title }}</span>
            <span class="item-meta">{{ r.scope }} · v{{ r.version }}</span>
          </div>
        </div>

        <div v-if="!data.groups.length" class="empty">
          <p class="hint">没有找到“{{ q }}”</p>
          <div class="chips">
            <button v-for="s in (data.suggest || [])" :key="s" class="chip" @click="q = s">{{ s }}</button>
          </div>
          <button class="ask" @click="emit('ask')">问智能体</button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.search-page { min-height: 100vh; background: #f7f8fa; }
.bar { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 8px; background: #fff; padding: 10px 12px; border-bottom: 1px solid #f2f3f5; }
.back { border: 0; background: none; font-size: 20px; line-height: 1; padding: 0 4px; }
.input { flex: 1; border: 0; background: #f7f8fa; border-radius: 18px; padding: 8px 12px; font-size: 14px; outline: none; }
.body { padding: 12px 16px; }
.hint { color: #969799; font-size: 13px; text-align: center; padding: 24px 0; }
.group-title { font-size: 12px; color: #969799; margin: 8px 0; }
.item { background: #fff; border-radius: 10px; padding: 12px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
.item-title { font-size: 14px; color: #323233; }
.item-meta { font-size: 11px; color: #969799; }
.empty { text-align: center; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin: 12px 0; }
.chip { border: 1px solid #ebedf0; background: #fff; border-radius: 16px; padding: 6px 12px; font-size: 13px; color: #323233; }
.ask { border: 0; background: #1989fa; color: #fff; border-radius: 20px; padding: 10px 28px; font-size: 14px; margin-top: 8px; }
</style>