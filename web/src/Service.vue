<script setup>
import { ref, onMounted } from 'vue'
import { createClient } from './client.mjs'

const emit = defineEmits(['open'])
const api = createClient('http://127.0.0.1:8766')
const cats = ref([])
const hot = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  const r = await api.request('/services')
  if (r.ok) {
    cats.value = r.data.categories
    hot.value = r.data.hot
  } else error.value = r.error || '服务目录加载失败'
  loading.value = false
})

function iconFor(name) {
  return {
    教务: '▤',
    学工: '♙',
    后勤: '☼',
    图书馆: '▣',
    财务与一卡通: '▱',
  }[name] || '•'
}
</script>

<template>
  <div class="service">
    <header class="bar"><span>服务</span><small>校园办事指南</small></header>
    <h1 class="page-title">办什么事</h1>
    <p class="hint">本期开放教务类，其余服务即将上线。</p>

    <p v-if="loading" class="state">加载服务目录中…</p>
    <p v-else-if="error" class="state error">{{ error }}</p>

    <div v-else class="grid">
      <button
        v-for="c in cats"
        :key="c.name"
        class="cat"
        :class="{ off: !c.enabled }"
        :disabled="!c.enabled"
        @click="emit('open', c.guide_id)"
      >
        <span class="cat-icon" :class="{ enabled: c.enabled }" aria-hidden="true">{{ iconFor(c.name) }}</span>
        <span class="cat-name">{{ c.name }}</span>
        <span class="cat-desc">{{ c.enabled ? c.description : '即将上线' }}</span>
      </button>
    </div>

    <div class="section-heading">
      <p class="section-title">热门事项</p>
      <span>按办理频次</span>
    </div>

    <button v-for="h in hot" :key="h.id" class="item" @click="emit('open', h.id)">
      <div class="item-main">
        <p class="item-name">{{ h.name }}</p>
        <p class="item-meta">{{ h.department }} · {{ h.duration }}</p>
      </div>
      <span class="arrow">›</span>
    </button>
    <p v-if="!loading && !error && !hot.length" class="empty">当前没有可用的热门事项</p>
  </div>
</template>

<style scoped>
.service { min-height: 100vh; min-height: 100dvh; padding: 20px 16px 84px; background: #f3f6fb; }
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; color: #1d2c43; font-size: 20px; font-weight: 700; }
.bar small { color: #8492a7; font-size: 11px; font-weight: 400; }
.page-title { margin: 0 0 5px; color: #1d2c43; font-size: 20px; font-weight: 700; }
.hint { margin: 0 0 14px; color: #8492a7; font-size: 12px; }
.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
.cat { display: flex; min-height: 132px; flex-direction: column; align-items: flex-start; gap: 6px; padding: 13px; border: 0; border-radius: 18px; background: #fff; box-shadow: 0 8px 20px rgba(42, 69, 108, .06); text-align: left; }
.cat.off { background: #fbfcfe; }
.cat-icon { display: grid; width: 36px; height: 36px; place-items: center; margin-bottom: 3px; border-radius: 12px; background: #edf0f5; color: #8d99a9; font-size: 21px; }
.cat-icon.enabled { background: #eaf1fc; color: #315da7; }
.cat-name { color: #293d57; font-size: 14px; font-weight: 700; }
.cat-desc { color: #8997aa; font-size: 10px; line-height: 1.45; }
.section-heading { display: flex; align-items: center; justify-content: space-between; margin: 20px 0 9px; }
.section-title { margin: 0; color: #1d2c43; font-size: 15px; font-weight: 700; }
.section-heading span { color: #8492a7; font-size: 10px; }
.item { display: flex; width: 100%; align-items: center; gap: 8px; margin-bottom: 8px; padding: 15px; border: 0; border-radius: 16px; background: #fff; box-shadow: 0 6px 16px rgba(42, 69, 108, .05); text-align: left; }
.item-main { min-width: 0; flex: 1; }
.item-name { margin: 0 0 5px; color: #293d57; font-size: 14px; font-weight: 650; }
.item-meta { margin: 0; color: #8492a7; font-size: 11px; }
.arrow { color: #8a9ab0; font-size: 20px; }
.state, .empty { padding: 22px 10px; color: #8492a7; font-size: 12px; text-align: center; }
.error { color: #c83d38; }
@media (min-width: 600px) {
  .service { min-height: 100%; }
}
</style>