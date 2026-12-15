<script setup>
import { ref, nextTick, onMounted, onActivated, watch } from 'vue'
import { api } from './api.js'

const props = defineProps({
  quick: { type: Array, default: () => [] },
  seed: { type: String, default: '' },
})
const emit = defineEmits(['seeded', 'close'])
const messages = ref([])
const text = ref('')
const sending = ref(false)
const listEl = ref(null)
const copyMessages = ref({})
const agentStatus = ref('正在连接')
let mounted = false

async function checkAgentStatus() {
  const result = await api.request('/health')
  if (!result.ok) {
    agentStatus.value = '后端未连接'
    return
  }
  agentStatus.value = result.data.model_enabled ? '模型已配置' : '知识库问答'
}

async function send(value) {
  const q = (value ?? text.value).trim()
  if (!q || sending.value) return
  sending.value = true
  text.value = ''
  messages.value.push({ role: 'user', text: q })
  await scroll()
  const r = await api.ask(q)
  sending.value = false
  if (!r.ok) {
    messages.value.push({ role: 'bot', kind: 'error', text: "抱歉，" + r.error })
  } else if (r.data.status === '拒答') {
    messages.value.push({ role: 'bot', kind: 'refuse', data: r.data })
  } else if (Array.isArray(r.data.sections)) {
    messages.value.push({ role: 'bot', kind: 'answer', data: r.data })
  } else {
    messages.value.push({
      role: 'bot',
      kind: 'error',
      text: r.data.reply || r.data.notice || r.data.message || `暂时无法回答（${r.data.status || '未知状态'}）`,
    })
  }
  await scroll()
}

async function scroll() {
  await nextTick()
  if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
}

async function copySource(data, index) {
  const source = data.sections.find(section => section.title === '信息来源')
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
    copyMessages.value = { ...copyMessages.value, [index]: '无法自动复制，请手动查看来源信息' }
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    copyMessages.value = { ...copyMessages.value, [index]: '来源信息已复制' }
  } catch {
    copyMessages.value = { ...copyMessages.value, [index]: '复制失败，请手动查看来源信息' }
  }
}

onMounted(async () => {
  mounted = true
  await scroll()
  void checkAgentStatus()
  if (props.seed) {
    await send(props.seed)
    emit('seeded')
  }
})

watch(() => props.seed, async value => {
  if (!mounted || !value) return
  await send(value)
  emit('seeded')
})

onActivated(scroll)
</script>

<template>
  <div class="chat">
    <header class="chat-bar">
      <button class="back" aria-label="返回首页" @click="emit('close')">‹</button>
      <span>智能体</span>
      <span class="tag">{{ agentStatus }}</span>
    </header>

    <div ref="listEl" class="messages">
      <div v-if="!messages.length" class="welcome">
        <span class="welcome-avatar"><i></i><i></i></span>
        <p class="welcome-title">有什么可以帮你？</p>
        <p class="welcome-sub">由 DeepSeek 回答，校内信息以知识库为准。近期对话会发送给模型，请勿输入个人信息。</p>
      </div>

      <template v-for="(m, i) in messages" :key="i">
        <div v-if="m.role === 'user'" class="msg user">{{ m.text }}</div>

        <div v-else-if="m.kind === 'error'" class="msg bot">
          <div class="card error-card">{{ m.text }}</div>
        </div>

        <div v-else-if="m.kind === 'refuse'" class="msg bot">
          <div class="card refuse">
            <p class="refuse-title">温馨提示</p>
            <p class="line">{{ m.data.reply || m.data.message }}</p>
            <p class="line muted">{{ m.data.contact }}</p>
          </div>
        </div>

        <div v-else class="msg bot">
          <div class="card answer">
            <div v-if="m.data.sections.length && m.data.status !== '有效'" class="degrade">
              信息待核验：出发前请向主管窗口确认。
            </div>
            <p v-if="m.data.reply || m.data.answer || m.data.notice" class="answer-copy">{{ m.data.reply || m.data.answer || m.data.notice }}</p>
            <p v-for="source in m.data.sources" :key="source.title" class="line muted">
              来源：<a v-if="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.title }}</a>
              <span v-else>{{ source.title }}</span>
            </p>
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
                <p class="line">文件：{{ sec.content?.title || '待核验' }}（{{ sec.content?.clause || '待核验' }}）</p>
                <p class="line">发布日期：{{ sec.content?.published || '待核验' }} · 更新：{{ sec.updated || '待核验' }}</p>
                <p class="line">兜底：{{ sec.contact || '待核验' }}</p>
                <details class="source">
                  <summary>{{ sec.content?.title || '查看来源原文' }} · 更新于 {{ sec.updated || '待核验' }}</summary>
                  <p class="quote">{{ sec.content?.quote || '来源原文待核验' }}</p>
                  <p v-if="sec.content?.url" class="source-link">原文链接：{{ sec.content.url }}</p>
                </details>
                <button class="copy-source" @click="copySource(m.data, i)">复制来源</button>
                <p class="copy-message" aria-live="polite">{{ copyMessages[i] }}</p>
              </template>
            </div>

            <p v-if="m.data.sections.length" class="statement">{{ m.data.sections.find(s => s.statement)?.statement }}</p>
          </div>
        </div>
      </template>

      <div v-if="sending" class="msg bot"><div class="card muted">正在查…</div></div>
    </div>

    <div v-if="props.quick.length" class="quick-bar">
      <button v-for="q in props.quick" :key="q" class="chip" @click="send(q)">{{ q }}</button>
    </div>
    <div class="input-bar">
      <div class="compose-row">
        <input v-model="text" class="input" maxlength="4000" placeholder="问一句办事问题..." @keyup.enter="send()" />
        <button class="send" aria-label="发送" :disabled="sending" @click="send()">↑</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.answer-copy { white-space: pre-wrap; overflow-wrap: anywhere; }
.chat { display: flex; height: 100vh; height: 100dvh; min-height: 0; flex-direction: column; background: #f3f6fb; }
.chat-bar { position: sticky; top: 0; z-index: 5; display: flex; height: 50px; flex: 0 0 50px; align-items: center; gap: 9px; padding: 0 15px; border-bottom: 1px solid #e8edf4; background: #fff; color: #30455f; font-size: 15px; font-weight: 650; }
.back { display: grid; width: 34px; height: 34px; place-items: center; padding: 0 0 3px; border: 0; border-radius: 50%; background: #f5f7fb; color: #315da7; font-size: 25px; line-height: 1; }
.messages { flex: 1; overflow-y: auto; padding: 12px 12px 160px; overscroll-behavior: contain; }
.welcome { padding: 24px 8px; }
.welcome-avatar { display: flex; width: 36px; height: 30px; align-items: center; justify-content: center; gap: 6px; margin-bottom: 14px; border-radius: 15px; background: linear-gradient(145deg, #8cb8f5, #426fcb); }
.welcome-avatar i { width: 4px; height: 8px; border-radius: 50%; background: #fff; }
.welcome-title { margin: 0 0 6px; color: #1d2c43; font-size: 19px; font-weight: 700; }
.welcome-sub { margin: 0 0 16px; color: #8492a7; font-size: 12px; line-height: 1.6; }
.quick-bar { position: fixed; z-index: 20; bottom: 124px; left: 50%; display: flex; width: min(100%, 430px); gap: 8px; overflow-x: auto; padding: 7px 12px; transform: translateX(-50%); background: rgba(243, 246, 251, .96); scrollbar-width: none; }
.quick-bar::-webkit-scrollbar { display: none; }
.chip { flex: 0 0 auto; padding: 8px 12px; border: 0; border-radius: 18px; background: #eaf1fb; color: #315da7; font-size: 12px; white-space: nowrap; }
.msg { margin-bottom: 12px; }
.msg.user { width: fit-content; max-width: 82%; margin-left: auto; padding: 11px 14px; border-radius: 15px 15px 3px 15px; background: #315da7; color: #fff; font-size: 14px; line-height: 1.5; }
.msg.bot { display: flex; align-items: flex-start; gap: 9px; }
.msg.bot::before { display: block; width: 30px; height: 26px; flex: 0 0 30px; margin-top: 6px; border-radius: 50%; background: radial-gradient(ellipse at 37% 50%, #fff 0 10%, transparent 12%), radial-gradient(ellipse at 63% 50%, #fff 0 10%, transparent 12%), linear-gradient(145deg, #80b8ff, #396bdc); content: ''; }
.msg.bot .card { min-width: 0; flex: 1; }
.card { padding: 13px 14px; border-radius: 15px; background: #fff; box-shadow: 0 5px 15px rgba(42, 69, 108, .05); }
.error-card { color: #bd3b35; }
.refuse { border-left: 3px solid #d9473f; }
.refuse-title { margin: 0 0 8px; color: #bd3b35; font-size: 14px; font-weight: 700; }
.part { margin-bottom: 13px; }
.part-title { margin: 0 0 5px; color: #315da7; font-size: 13px; font-weight: 700; }
.line { margin: 5px 0; color: #31445e; font-size: 13px; line-height: 1.6; }
.muted { color: #8492a7; }
.degrade { margin-bottom: 9px; padding: 8px 10px; border-radius: 8px; background: #fff4dd; color: #966215; font-size: 12px; line-height: 1.5; }
.answer-copy { margin: 0 0 10px; color: #31445e; font-size: 13px; font-weight: 650; line-height: 1.6; }
.source summary { margin-top: 7px; color: #6380a7; font-size: 11px; line-height: 1.5; }
.quote { margin: 7px 0 0; padding-left: 8px; border-left: 3px solid #cad7e9; color: #7d8da4; font-size: 11px; line-height: 1.6; }
.source-link { margin: 8px 0 0; color: #6f819b; font-size: 11px; overflow-wrap: anywhere; }
.copy-source { margin-top: 8px; padding: 5px 10px; border: 1px solid #dce5f1; border-radius: 12px; background: #f7f9fc; color: #426ba9; font-size: 11px; }
.copy-message { min-height: 15px; margin: 3px 0 0; color: #6380a7; font-size: 10px; }
.statement { margin: 8px 0 0; color: #8492a7; font-size: 10px; line-height: 1.5; }
.input-bar { position: fixed; z-index: 20; bottom: 66px; left: 50%; display: flex; width: min(100%, 430px); padding: 8px 14px; transform: translateX(-50%); border-top: 1px solid #e8edf4; background: rgba(255,255,255,.97); }
.compose-row { display: flex; width: 100%; gap: 8px; }
.input { min-width: 0; min-height: 42px; flex: 1; padding: 9px 14px; border: 0; border-radius: 22px; outline: none; background: #f0f3f8; font-size: 13px; }
.send { width: 42px; height: 42px; flex: 0 0 42px; padding: 0 0 3px; border: 0; border-radius: 50%; background: #315da7; color: #fff; font-size: 24px; line-height: 1; }
.send:disabled { opacity: .5; }
.tag { margin-left: auto; padding: 3px 8px; border-radius: 10px; background: #edf3fc; color: #426ba9; font-size: 10px; font-weight: 450; }
@media (min-width: 600px) {
  .chat { height: 100%; }
}
@media (min-width: 600px) and (min-height: 933px) {
  .input-bar { bottom: calc((100dvh - 932px) / 2 + 66px); }
}
</style>