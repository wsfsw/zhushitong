<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const emit = defineEmits(['done'])
const still = new URLSearchParams(location.search).get('still') === '1'
const ready = ref(still)
let timer

onMounted(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reducedMotion) ready.value = true
  else if (!still) timer = setTimeout(() => { ready.value = true }, 4200)
})
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div class="splash" :class="{ still }" @click="emit('done')">
    <div class="logo">珠</div>
    <h1 class="brand">珠事通</h1>
    <p class="sub">珠科校园办事助手</p>
    <p class="slogan">带什么 · 去哪办 · 几点办 · 怎么走</p>
    <button v-if="ready" class="start" @click.stop="emit('done')">开始使用</button>
    <p class="foot">信息公开整理 · 最终以窗口答复为准</p>
  </div>
</template>

<style scoped>
.splash {
  position: absolute; inset: 0; z-index: 100; display: flex; flex-direction: column;
  align-items: center; justify-content: center; text-align: center; padding: 24px;
  background: linear-gradient(160deg, #1b4d8f, #2f7ad6 60%, #5aa5f2); color: #fff;
}
.logo {
  width: 96px; height: 96px; border-radius: 28px; background: #fff; color: #1b4d8f;
  font-size: 44px; font-weight: 700; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 10px 30px rgba(0, 0, 0, .2); animation: pop .6s ease-out both;
}
.brand { font-size: 40px; letter-spacing: 8px; margin: 18px 0 6px; animation: fadeIn .8s .6s both; }
.sub { font-size: 14px; opacity: .9; margin: 0; animation: fadeIn .8s 1.2s both; }
.slogan { font-size: 13px; opacity: .8; margin: 10px 0 0; animation: fadeIn .8s 1.8s both; }
.start {
  position: absolute; bottom: 110px; padding: 12px 46px; border: 0; border-radius: 24px;
  background: #fff; color: #1b4d8f; font-size: 16px; animation: fadeIn .5s both;
}
.foot { position: absolute; bottom: 40px; font-size: 11px; opacity: .7; margin: 0; }
@keyframes pop { from { transform: scale(.3); opacity: 0; } to { transform: scale(1); opacity: 1; } }
@keyframes fadeIn { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
.still .logo, .still .brand, .still .sub, .still .slogan, .still .start, .still .foot { animation: none; }
@media (prefers-reduced-motion: reduce) {
  .logo, .brand, .sub, .slogan, .start, .foot { animation: none; }
}
</style>