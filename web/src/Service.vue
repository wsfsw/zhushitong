<script setup>
import { ref, onMounted } from 'vue'
import { createClient } from './client.mjs'

const emit = defineEmits(['open'])
const api = createClient('http://127.0.0.1:8766')
const cats = ref([])
const hot = ref([])

onMounted(async () => {
  const r = await api.request('/services')
  if (r.ok) {
    cats.value = r.data.categories
    hot.value = r.data.hot
  }
})
</script>

<template>
  <div class="service">
    <header class="bar">服务</header>
    <p class="hint">本期只开放教务，其余四类即将上线。</p>

    <div class="grid">
      <button
        v-for="c in cats"
        :key="c.name"
        class="cat"
        :class="{ off: !c.enabled }"
        :disabled="!c.enabled"
        @click="emit('open', c.guide_id)"
      >
        <span class="cat-name">{{ c.name }}</span>
        <span class="cat-desc">{{ c.enabled ? c.description : '即将上线' }}</span>
      </button>
    </div>

    <p class="section-title">热门事项</p>

    <div v-for="h in hot" :key="h.id" class="item" @click="emit('open', h.id)">
      <div class="item-main">
        <p class="item-name">{{ h.name }}</p>
        <p class="item-meta">{{ h.department }}</p>
        <p class="item-dur">{{ h.duration }}</p>
      </div>
      <span class="arrow">›</span>
    </div>
  </div>
</template>

<style scoped>
.service { min-height: 100vh; background: #f7f8fa; padding: 16px; box-sizing: border-box; }
.bar { font-size: 20px; font-weight: 600; margin-bottom: 4px; }
.hint { font-size: 12px; color: #969799; margin: 0 0 14px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.cat { text-align: left; background: #fff; border: 0; border-radius: 12px; padding: 14px 12px; display: flex; flex-direction: column; gap: 4px; }
.cat.off { opacity: .45; }
.cat-name { font-size: 15px; color: #323233; font-weight: 600; }
.cat-desc { font-size: 11px; color: #969799; }
.section-title { font-size: 13px; color: #646566; margin: 18px 0 8px; }
.item { background: #fff; border-radius: 12px; padding: 12px 14px; display: flex; align-items: center; gap: 8px; }
.item-main { flex: 1; min-width: 0; }
.item-name { font-size: 14px; color: #323233; margin: 0 0 4px; font-weight: 600; }
.item-meta { font-size: 11px; color: #969799; margin: 0 0 6px; }
.item-dur { font-size: 12px; color: #646566; margin: 0; line-height: 1.5; }
.arrow { color: #c8c9cc; font-size: 18px; }
</style>