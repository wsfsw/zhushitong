<script setup>
import { api } from './api.js'
import { ref } from 'vue'
import { showToast } from 'vant'

const emit = defineEmits(['open', 'close'])
const cats = ref([])
const hot = ref([])
api.request('/services').then(({ ok, data, error }) => {
  if (!ok) return showToast(error)
  cats.value = data.categories
  hot.value = data.hot.map(item => ({ ...item, available: true, tag: '高频' }))
})

function openCategory(category) {
  if (!category.enabled) {
    showToast('即将上线')
    return
  }
  emit('open', category.guide_id)
}

function openHot(item) {
  if (!item.available) {
    showToast('原型示例，办理资料待核验')
    return
  }
  emit('open', item.id)
}
</script>

<template>
  <div class="service">
    <header class="bar">
      <button class="back" aria-label="返回首页" @click="emit('close')">‹</button>
      <span>服务</span>
    </header>
    <h1 class="page-title">办什么事</h1>

    <div class="grid">
      <button
        v-for="c in cats"
        :key="c.name"
        class="cat"
        :class="{ off: !c.enabled }"
        @click="openCategory(c)"
      >
        <span class="cat-icon" :class="{ enabled: c.enabled }" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <template v-if="c.name === '教务'">
              <path d="M7 3.5h7l4 4v13H7z" /><path d="M14 3.5v4h4M10 12h5m-5 3.5h5" />
            </template>
            <template v-else-if="c.name === '学工'">
              <circle cx="12" cy="8" r="3.2" /><path d="M5 20c0-3.5 3-6 7-6s7 2.5 7 6" />
            </template>
            <template v-else-if="c.name === '后勤'">
              <circle cx="12" cy="12" r="3.2" /><path d="M12 2.8v2m0 14.4v2M2.8 12h2m14.4 0h2M5.5 5.5l1.4 1.4m10.2 10.2 1.4 1.4m0-13-1.4 1.4M6.9 17.1l-1.4 1.4" />
            </template>
            <template v-else-if="c.name === '图书馆'">
              <path d="M4.5 5.2c2.7-.8 5.2-.3 7.5 1.4v13c-2.3-1.6-4.8-2.1-7.5-1.2zM19.5 5.2c-2.7-.8-5.2-.3-7.5 1.4v13c2.3-1.6 4.8-2.1 7.5-1.2z" />
            </template>
            <template v-else>
              <rect x="3.5" y="6" width="17" height="12" rx="2" /><path d="M4 10h16m-12 4h3" />
            </template>
          </svg>
        </span>
        <span class="cat-name">{{ c.name }}</span>
        <span class="cat-desc">{{ c.description }}</span>
        <span v-if="!c.enabled" class="cat-status">即将上线</span>
      </button>
    </div>

    <div class="section-heading">
      <p class="section-title">热门事项</p>
      <span>按办理频次</span>
    </div>

    <div class="hot-list">
      <button v-for="h in hot" :key="h.id" class="item" @click="openHot(h)">
        <div class="item-main">
          <div class="item-heading">
            <p class="item-name">{{ h.name }}</p>
            <span class="badge">{{ h.tag }}</span>
          </div>
          <p class="item-meta">{{ h.department }} · {{ h.duration }}</p>
        </div>
      </button>
    </div>
    <p v-if="!hot.length" class="empty">当前没有可用的热门事项</p>
  </div>
</template>

<style scoped>
.service { min-height: 100vh; min-height: 100dvh; padding: 6px 18px 90px; background: #f3f6fb; }
.bar { display: flex; height: 45px; align-items: center; gap: 12px; margin: 2px 0 11px; color: #1d2c43; font-size: 19px; font-weight: 700; }
.back { display: grid; width: 34px; height: 34px; place-items: center; padding: 0 0 3px; border: 0; border-radius: 50%; background: #fff; box-shadow: 0 4px 12px rgba(42, 69, 108, .08); color: #315da7; font-size: 25px; line-height: 1; }
.page-title { margin: 0 0 16px; color: #1d2c43; font-size: 23px; font-weight: 750; }
.grid { display: grid; grid-auto-rows: 1fr; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
.cat { position: relative; display: flex; height: 100%; min-height: 142px; flex-direction: column; align-items: flex-start; gap: 6px; padding: 13px; border: 1px solid #e8edf5; border-radius: 20px; background: #fff; box-shadow: 0 10px 24px rgba(42, 69, 108, .09); text-align: left; }
.cat.off { background: #fff; }
.cat-icon { display: grid; width: 36px; height: 36px; place-items: center; margin-bottom: 3px; border-radius: 12px; background: #eaf1fc; color: #315da7; font-size: 21px; }
.cat-icon svg { width: 21px; height: 21px; }
.cat:nth-child(2) .cat-icon { background: #fff0e8; color: #c27553; }
.cat:nth-child(3) .cat-icon { background: #ebf5eb; color: #658c5f; }
.cat:nth-child(4) .cat-icon { background: #f0eafa; color: #7956a6; }
.cat:nth-child(5) .cat-icon { background: #e8f2f5; color: #477d8b; }
.cat-name { color: #293d57; font-size: 15px; font-weight: 700; }
.cat-desc { color: #8997aa; font-size: 11px; line-height: 1.45; }
.cat-status { color: #a0a9b5; font-size: 10px; }
.section-heading { display: flex; align-items: center; justify-content: space-between; margin: 20px 0 9px; }
.section-title { margin: 0; color: #1d2c43; font-size: 17px; font-weight: 700; }
.section-heading span { color: #8492a7; font-size: 12px; }
.hot-list { overflow: hidden; padding: 0 14px; border-radius: 20px; background: #fff; box-shadow: 0 8px 22px rgba(42, 69, 108, .07); }
.item { display: flex; width: 100%; min-height: 68px; align-items: center; padding: 12px 0; border: 0; border-bottom: 1px solid #e5eaf1; background: transparent; text-align: left; }
.item:last-child { border-bottom: 0; }
.item-main { min-width: 0; flex: 1; }
.item-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
.item-name { min-width: 0; margin: 0; color: #1d2c43; font-size: 16px; font-weight: 600; }
.item-meta { margin: 0; color: #8492a7; font-size: 12px; line-height: 1.4; }
.badge { flex: 0 0 auto; padding: 4px 10px; border-radius: 16px; background: #eaf1fb; color: #315da7; font-size: 11px; }
.empty { padding: 22px 10px; color: #8492a7; font-size: 12px; text-align: center; }
@media (min-width: 600px) {
  .service { min-height: 100%; }
}
</style>