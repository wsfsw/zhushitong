<script setup>
import { ref, watch } from 'vue'
import { api } from './api.js'
import { showToast } from 'vant'

const emit = defineEmits(['close', 'open', 'ask', 'update:modelValue', 'activity'])
const props = defineProps({ modelValue: { type: String, default: '' } })
const q = ref(props.modelValue)
const data = ref(null)
const suggestions = ['在读证明怎么办', '缓考', '成绩单', '图书馆']

watch(q, (value, _, cleanup) => {
  emit('update:modelValue', value)
  data.value = null
  if (!value.trim()) return
  let stale = false
  const timer = setTimeout(async () => {
    const result = await api.request('/search?q=' + encodeURIComponent(value.trim()))
    if (stale) return
    if (!result.ok) return showToast(result.error)
    data.value = result.data
  }, 180)
  cleanup(() => { stale = true; clearTimeout(timer) })
}, { immediate: true })

watch(() => props.modelValue, value => {
  if (value !== q.value) q.value = value
})

function openResult(item) {
  if (item.activity) return emit('activity')
  if (item.guide_id) {
    emit('open', item.guide_id)
    return
  }
  showToast('原型示例，详细内容待核验')
}
</script>

<template>
  <div class="search-page">
    <header class="title-row">
      <button class="back" aria-label="返回首页" @click="emit('close')">‹</button>
      <h1>搜索</h1>
    </header>

    <div class="search-field">
      <span class="search-symbol" aria-hidden="true"></span>
      <input v-model="q" class="input" aria-label="搜索事项、活动、组织或地点" placeholder="搜索事项、活动、组织、地点" autofocus />
      <button v-if="q" class="clear" aria-label="清空搜索" @click="q = ''">×</button>
    </div>

    <div class="body">
      <p v-if="!q.trim()" class="hint">输入“在”“开证明”试试</p>
      <template v-else>
        <div class="chips">
          <button v-for="s in (data?.suggest?.length ? data.suggest : suggestions)" :key="s" class="chip" @click="q = s">{{ s }}</button>
        </div>

        <template v-if="data">
          <div v-for="g in data.groups" :key="g.name" class="group">
            <p class="group-title">{{ g.name }} · {{ g.total }}</p>
            <div class="results-card">
              <button v-for="r in g.results" :key="r.id" class="item" @click="openResult(r)">
                <span class="item-title">{{ r.title }}</span>
                <span class="item-meta">{{ r.meta }}</span>
              </button>
              <p v-if="!g.results.length" class="group-empty">没有匹配的活动</p>
            </div>
          </div>

          <div v-if="!data.groups.length" class="empty">
            <p>没有找到“{{ q }}”</p>
          </div>
          <button class="ask" @click="emit('ask', q)">问智能体</button>
        </template>
      </template>
    </div>
  </div>
</template>

<style scoped>
.search-page { min-height: 100vh; min-height: 100dvh; padding: 6px 18px 88px; background: #f3f6fb; }
.title-row { display: flex; height: 48px; align-items: center; gap: 11px; margin: 2px 0 10px; }
.title-row h1 { margin: 0; color: #1d2c43; font-size: 19px; font-weight: 700; }
.back { display: grid; width: 34px; height: 34px; place-items: center; padding: 0 0 3px; border: 0; border-radius: 50%; background: #fff; box-shadow: 0 4px 12px rgba(42, 69, 108, .08); color: #315da7; font-size: 25px; line-height: 1; }
.search-field { display: flex; height: 42px; align-items: center; gap: 11px; padding: 0 15px; border-radius: 20px; background: #fff; box-shadow: 0 8px 22px rgba(42, 69, 108, .06); }
.search-symbol { position: relative; width: 15px; height: 15px; flex: 0 0 15px; border: 2px solid #899bb3; border-radius: 50%; }
.search-symbol::after { position: absolute; right: -5px; bottom: -3px; width: 6px; height: 2px; transform: rotate(45deg); border-radius: 2px; background: #899bb3; content: ''; }
.input { min-width: 0; flex: 1; border: 0; outline: none; background: transparent; color: #1d2c43; font-size: 15px; }
.clear { width: 22px; height: 22px; padding: 0; border: 0; border-radius: 50%; background: transparent; color: #9aa8bb; font-size: 23px; line-height: 1; }
.body { padding-top: 9px; }
.hint { padding: 24px 0; color: #8492a7; font-size: 13px; text-align: center; }
.group-title { margin: 16px 0 8px; color: #8492a7; font-size: 12px; }
.results-card { overflow: hidden; padding: 0 14px; border-radius: 19px; background: #fff; box-shadow: 0 8px 22px rgba(42, 69, 108, .06); }
.item { display: flex; width: 100%; min-height: 62px; flex-direction: column; align-items: flex-start; justify-content: center; gap: 3px; padding: 11px 0; border: 0; border-bottom: 1px solid #e5eaf1; background: transparent; text-align: left; }
.item:last-child { border-bottom: 0; }
.item-title { color: #1d2c43; font-size: 15px; }
.item-meta { color: #8492a7; font-size: 11px; }
.group-empty { margin: 0; padding: 16px 0; color: #8492a7; font-size: 13px; }
.empty { margin-top: 12px; padding: 18px 14px; border-radius: 18px; background: #fff; color: #8492a7; font-size: 13px; }
.empty p { margin: 0; }
.chips { display: flex; gap: 7px; margin: 12px 0 18px; overflow-x: auto; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chip { flex: 0 0 auto; padding: 8px 11px; border: 0; border-radius: 18px; background: #eaf1fb; color: #315da7; font-size: 12px; white-space: nowrap; }
.ask { display: block; min-height: 40px; margin: 14px auto 0; padding: 0 25px; border: 0; border-radius: 22px; background: #315da7; color: #fff; font-size: 14px; }
@media (min-width: 600px) {
  .search-page { min-height: 100%; }
}
</style>