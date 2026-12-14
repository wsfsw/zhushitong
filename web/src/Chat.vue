<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { createClient } from './client.mjs'

const props = defineProps({
  quick: { type: Array, default: () => [] },
  seed: { type: String, default: '' },
})
const emit = defineEmits(['seeded'])
const api = createClient('http://127.0.0.1:8766')
const messages = ref([])
const text = ref('')
const sending = ref(false)
const listEl = ref(null)

async function send(value) {
  const q = (value ?? text.value).trim()
  if (!q || sending.value) return
  text.value = ''
  messages.value.push({ role: 'user', text: q })
  await scroll()
  sending.value = true
  const r = await api.ask(q)
  sending.value = false
  if (!r.ok) {
    messages.value.push({ role: 'bot', kind: 'error', text: r.error || '连接失败' })
  } else if (r.data.sections) {
    messages.value.push({ role: 'bot', kind: 'answer', data: r.data })
  } else {
    messages.value.push({ role: 'bot', kind: 'refuse', data: r.data })
  }
  await scroll()
}

async function scroll() {
  await nextTick()
  if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
}

onMounted(async () => {
  await scroll()
  if (props.seed) {
    await send(props.seed)
    emit('seeded')
  }
})
</script>

<template>
  <div class="chat">
        <header class="chat-bar">智能体 · 在读证明 <span class="tag">演示数据</span></header>

    <div ref="listEl" class="messages">
      <div v-if="!messages.length" class="welcome">
        <p class="welcome-title">有什么可以帮你？</p>
        <p class="welcome-sub">只回答公开的办事流程，不查个人数据。当前为演示数据。</p>
        <div class="chips">
          <button v-for="q in props.quick" :key="q" class="chip" @click="send(q)">{{ q }}</button>
        </div>
      </div>

      <template v-for="(m, i) in messages" :key="i">
        <div v-if="m.role === 'user'" class="msg user">{{ m.text }}</div>

        <div v-else-if="m.kind === 'error'" class="msg bot">
          <div class="card error-card">{{ m.text }}</div>
        </div>

        <div v-else-if="m.kind === 'refuse'" class="msg bot">
          <div class="card refuse">
            <p class="refuse-title">没有找到明确依据</p>
            <p class="line">{{ m.data.message }}</p>
            <p class="line muted">{{ m.data.contact }}</p>
          </div>
        </div>

        <div v-else class="msg bot">
          <div class="card answer">
          <div v-if="m.data.status && m.data.status !== '有效'" class="degrade">
              信息待核验：出发前请向主管窗口确认。
            </div>
            <p v-if="m.data.answer" class="answer-text">{{ m.data.answer }}</p>

            <div v-for="(sec, j) in m.data.sections" :key="j" class="part">
              <p class="part-title">{{ sec.title }}</p>

              <template v-if="Array.isArray(sec.content)">
                <p v-for="(line, k) in sec.content" :key="k" class="line">{{ line }}</p>
              </template>

              <template v-else-if="sec.title === '材料清单'">
                <p v-for="(v, k) in sec.content" :key="k" class="line">
                  {{ v.name }} × {{ v.quantity }}（{{ v.form }}）
                </p>
              </template>

              <template v-else>
                <p class="line">文件：{{ sec.content.title }}（{{ sec.content.clause }}）</p>
                <p class="line">更新：{{ sec.updated }}</p>
                <p class="line">兜底：{{ sec.contact }}</p>
                <details class="source">
                  <summary>查看原文摘录</summary>
                  <p class="quote">{{ sec.content.quote }}</p>
                </details>
              </template>
            </div>

            <p class="statement">{{ m.data.sections.find(s => s.statement)?.statement }}</p>
          </div>
        </div>
      </template>

      <div v-if="sending" class="msg bot"><div class="card muted">正在查…</div></div>
    </div>

    <div class="input-bar">
      <input v-model="text" class="input" placeholder="问点什么，比如：要带照片吗" @keyup.enter="send()" />
      <button class="send" :disabled="sending" @click="send()">发送</button>
    </div>
  </div>
</template>

<style scoped>
.chat { min-height: 100vh; background: #f7f8fa; }
.chat-bar { position: sticky; top: 0; z-index: 5; background: #fff; text-align: center; padding: 12px; font-size: 15px; font-weight: 600; border-bottom: 1px solid #f2f3f5; }
.messages { padding: 12px 12px 76px; }
.welcome { padding: 30px 8px; }
.welcome-title { font-size: 18px; font-weight: 600; margin: 0 0 6px; }
.welcome-sub { font-size: 12px; color: #969799; margin: 0 0 16px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { border: 1px solid #ebedf0; background: #fff; border-radius: 16px; padding: 8px 12px; font-size: 13px; color: #323233; }
.msg { margin-bottom: 10px; }
.msg.user { width: fit-content; max-width: 82%; margin-left: auto; background: #1989fa; color: #fff; border-radius: 14px 14px 2px 14px; padding: 10px 12px; font-size: 14px; }
.card { background: #fff; border-radius: 12px; padding: 12px 14px; }
.error-card { color: #ee0a24; }
.refuse { border-left: 3px solid #ee0a24; }
.refuse-title { font-weight: 600; font-size: 14px; margin: 0 0 8px; color: #ee0a24; }
.part { margin-bottom: 10px; }
.part-title { font-weight: 600; font-size: 13px; color: #1989fa; margin: 0 0 4px; }
.line { font-size: 13px; color: #323233; margin: 4px 0; line-height: 1.6; }
.muted { color: #969799; }
.degrade { background: #fffbe8; color: #ed6a0c; font-size: 12px; padding: 6px 8px; border-radius: 6px; margin-bottom: 8px; }
.source summary { font-size: 12px; color: #969799; margin-top: 6px; }
.quote { font-size: 12px; color: #969799; line-height: 1.6; margin: 6px 0 0; border-left: 3px solid #ebedf0; padding-left: 8px; }
.statement { font-size: 11px; color: #969799; margin: 8px 0 0; }
.input-bar { position: fixed; left: 50%; transform: translateX(-50%); bottom: 50px; width: 100%; max-width: 430px; box-sizing: border-box; display: flex; gap: 8px; padding: 8px 12px; background: #fff; border-top: 1px solid #f2f3f5; z-index: 20; }
.input { flex: 1; border: 1px solid #ebedf0; border-radius: 18px; padding: 8px 12px; font-size: 14px; outline: none; }
.send { border: 0; background: #1989fa; color: #fff; border-radius: 18px; padding: 0 16px; font-size: 14px; }
.tag { font-size: 10px; color: #969799; background: #f2f3f5; border-radius: 8px; padding: 2px 6px; margin-left: 6px; font-weight: 400; vertical-align: 1px; }
.answer-text { font-size: 14px; color: #323233; line-height: 1.6; margin: 0 0 10px; font-weight: 500; }
</style>