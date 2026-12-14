<script setup>
import { ref, onMounted } from 'vue'
import { createClient } from './client.mjs'
import Splash from './Splash.vue'
import Guide from './Guide.vue'
import Chat from './Chat.vue'
import Search from './Search.vue'
import Service from './Service.vue'
import Notice from './Notice.vue'

const api = createClient('http://127.0.0.1:8766')
const tab = ref('home')
const page = ref('tabs')
const home = ref(null)
const error = ref('')
const splash = ref(true)
const seed = ref('')
const noticeId = ref('')

onMounted(async () => {
  const r = await api.request('/home')
  if (r.ok) home.value = r.data
  else error.value = r.error || '加载失败'
})

function openGuide(id) {
  if (!id) return
  if (id === 'enrollment') page.value = 'guide'
}

function openChat(question = '') {
  seed.value = question
  page.value = 'tabs'
  tab.value = 'agent'
}

function openNotice(id) {
  noticeId.value = id
  page.value = 'notice'
}
</script>

<template>
  <div class="app">
    <Splash v-if="splash" @done="splash = false" />

    <Guide v-if="page === 'guide'" @close="page = 'tabs'" @ask="openChat('在读证明怎么开')" />
    <Search v-else-if="page === 'search'" @close="page = 'tabs'" @open="openGuide" @ask="openChat()" />
    <Notice v-else-if="page === 'notice'" :notice-id="noticeId" @close="page = 'tabs'" @open="openGuide" />
    <Chat v-else-if="tab === 'agent'" :quick="home?.quick || []" :seed="seed" @seeded="seed = ''" />
    <Service v-else-if="tab === 'service'" @open="openGuide" />

    <main v-else class="page">
      <p v-if="error" class="error">{{ error }}</p>

      <template v-else-if="home">
        <section v-if="tab === 'home'">
          <header class="top">
            <div>
              <h1>{{ home.greeting }}</h1>
              <p class="sub">今天也是元气满满的一天！</p>
            </div>
            <div class="weather">{{ home.weather }}</div>
          </header>

          <div class="search" @click="page = 'search'">搜索活动 / 组织 / 办事事项</div>

          <div class="cards">
            <div class="card">
              <b>{{ home.activity_count }}</b><span>项活动</span>
              <ul>
                <li v-for="a in home.activities.slice(0, 2)" :key="a.id">
                  {{ a.time }} {{ a.title }}
                </li>
              </ul>
            </div>
            <div class="card">
              <b>{{ home.pending_count }}</b><span>项待办</span>
              <ul>
                <li v-for="t in home.todos.slice(0, 2)" :key="t.id" class="todo" @click="openGuide(t.guide_id)">
                  <span class="todo-title">{{ t.title }}</span>
                  <span class="todo-date" :class="{ urgent: t.urgent }">{{ t.deadline }}</span>
                </li>
              </ul>
            </div>
          </div>

          <div class="card notices">
            <p class="card-title">校园通知</p>
            <div v-for="n in home.notices" :key="n.id" class="notice" @click="openNotice(n.id)">
              <span class="notice-title">{{ n.title }}</span>
              <span class="notice-meta">{{ n.department }} {{ n.date }}</span>
            </div>
          </div>
        </section>

                <section v-else-if="tab === 'plan'">
          <h2 class="page-title">日程</h2>
          <div class="card">
            <p class="card-title">待办</p>
            <div v-for="t in home.todos" :key="t.id" class="row">
              <span class="row-title">{{ t.title }}</span>
              <span class="row-meta" :class="{ urgent: t.urgent }">{{ t.deadline }}</span>
            </div>
          </div>
          <div class="card" style="margin-top: 10px">
            <p class="card-title">今日活动</p>
            <div v-for="a in home.activities" :key="a.id" class="row">
              <span class="row-title">{{ a.title }}</span>
              <span class="row-meta">{{ a.time }} · {{ a.place }}</span>
            </div>
          </div>
        </section>

        <section v-else>
          <h2 class="page-title">我的</h2>
          <div class="card">
            <div class="row"><span class="row-title">档案</span><span class="row-meta">陈同学（演示）</span></div>
            <div class="row"><span class="row-title">我的收藏</span><span class="row-meta">二期</span></div>
            <div class="row"><span class="row-title">提问历史</span><span class="row-meta">二期</span></div>
            <div class="row"><span class="row-title">关于与数据说明</span><span class="row-meta">演示数据</span></div>
          </div>
        </section>
      </template>

      <p v-else class="loading">加载中…</p>
    </main>

    <van-tabbar v-if="page === 'tabs'" v-model="tab" active-color="#1989fa" inactive-color="#7d7e80" fixed>
      <van-tabbar-item name="home" icon="wap-home-o">首页</van-tabbar-item>
      <van-tabbar-item name="service" icon="apps-o">服务</van-tabbar-item>
      <van-tabbar-item name="agent" icon="chat-o">智能体</van-tabbar-item>
      <van-tabbar-item name="plan" icon="calendar-o">日程</van-tabbar-item>
      <van-tabbar-item name="mine" icon="user-o">我的</van-tabbar-item>
    </van-tabbar>
  </div>
</template>

<style>
body { margin: 0; display: block; background: #f7f8fa; }
#app { width: 100%; min-height: 100vh; padding: 0; text-align: left; }
</style>

<style scoped>
.app { max-width: 430px; margin: 0 auto; padding-bottom: 60px; font-family: system-ui, -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif; }
.page { padding: 16px; }
.top { display: flex; justify-content: space-between; align-items: flex-start; }
.top h1 { font-size: 22px; margin: 0; }
.sub { color: #969799; font-size: 12px; margin: 4px 0 0; }
.weather { color: #323233; font-size: 14px; background: #fff; padding: 6px 10px; border-radius: 16px; white-space: nowrap; }
.search { margin: 16px 0; background: #fff; border-radius: 20px; padding: 10px 14px; color: #969799; font-size: 14px; }
.cards { display: flex; gap: 10px; }
.card { flex: 1; min-width: 0; background: #fff; border-radius: 12px; padding: 12px; }
.card b { font-size: 22px; color: #1989fa; }
.card span { font-size: 12px; color: #646566; margin-left: 4px; }
.card ul { list-style: none; padding: 0; margin: 8px 0 0; font-size: 12px; color: #323233; }
.card li { margin-top: 4px; }
.todo { display: flex; justify-content: space-between; gap: 6px; }
.todo-title { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.todo-date { white-space: nowrap; color: #969799; }
.todo-date.urgent { color: #ee0a24; }
.notices { margin-top: 10px; }
.card-title { font-size: 14px; font-weight: 600; margin: 0 0 8px; }
.notice { display: flex; justify-content: space-between; gap: 8px; font-size: 13px; color: #323233; padding: 6px 0; border-top: 1px solid #f2f3f5; }
.notice-title { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.notice-meta { white-space: nowrap; color: #969799; font-size: 11px; }
.placeholder { text-align: center; color: #969799; padding-top: 80px; }
.error { color: #ee0a24; }
.loading { color: #969799; text-align: center; padding-top: 80px; }
.page-title { font-size: 20px; margin: 0 0 12px; }
.row { display: flex; justify-content: space-between; gap: 8px; font-size: 13px; padding: 8px 0; border-top: 1px solid #f2f3f5; }
.row:first-of-type { border-top: 0; }
.row-title { color: #323233; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.row-meta { color: #969799; font-size: 11px; white-space: nowrap; }
.row-meta.urgent { color: #ee0a24; }
</style>