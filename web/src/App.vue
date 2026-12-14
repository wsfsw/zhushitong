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
    <Search v-if="page === 'search'" @close="page = 'tabs'" @open="openGuide" @ask="openChat" />
    <Notice v-if="page === 'notice'" :notice-id="noticeId" @close="page = 'tabs'" @open="openGuide" @ask="openChat" />
    <Chat v-show="page === 'tabs' && tab === 'agent'" :quick="home?.quick || []" :seed="seed" @seeded="seed = ''" @close="tab = 'home'" />
    <Service v-if="page === 'tabs' && tab === 'service'" @open="openGuide" />

    <main v-if="page === 'tabs' && tab !== 'agent' && tab !== 'service'" class="page">
      <p v-if="error" class="error-state">{{ error }}</p>

      <template v-else-if="home">
        <section v-if="tab === 'home'" class="home">
          <header class="home-hero">
            <button class="greeting" aria-label="打开我的" @click="tab = 'mine'">
              <span class="greeting-title">{{ home.greeting }}</span>
              <span class="greeting-sub">今天也是元气满满的一天！</span>
            </button>
            <div v-if="home.weather" class="weather">
              <span class="weather-icon" aria-hidden="true">☁</span>
              <span class="weather-copy">{{ home.weather }}</span>
              <span class="weather-place">珠海 · 金湾</span>
            </div>
          </header>

          <button class="search-entry" @click="page = 'search'">
            <span class="search-symbol" aria-hidden="true"></span>
            <span>搜索活动 / 组织 / 办事事项</span>
          </button>

          <div class="summary-cards">
            <button class="summary-card" @click="tab = 'plan'">
              <span class="summary-heading">今日活动 <span aria-hidden="true">›</span></span>
              <span class="summary-count">{{ home.activity_count }}<small> 项</small></span>
              <template v-if="home.activities.length">
                <span v-for="activity in home.activities.slice(0, 2)" :key="activity.id" class="summary-line">
                  <span class="summary-time">{{ activity.time }}</span>{{ activity.title }}
                </span>
              </template>
              <span v-else class="summary-empty">近期暂无活动</span>
            </button>
            <section class="summary-card">
              <button class="summary-heading" @click="tab = 'plan'">待办提醒 <span aria-hidden="true">›</span></button>
              <span class="summary-count">{{ home.pending_count }}<small> 项</small></span>
              <template v-if="home.todos.length">
                <button v-for="todo in home.todos.slice(0, 2)" :key="todo.id" class="summary-line todo-link" @click="openGuide(todo.guide_id)">
                  <span class="summary-task" :class="{ urgent: todo.urgent }">{{ todo.title }}</span>
                  <span class="summary-deadline" :class="{ urgent: todo.urgent }">{{ todo.deadline }}</span>
                </button>
              </template>
              <span v-else class="summary-empty">今天没有待办，去日程看看这周安排</span>
            </section>
          </div>

          <section class="notice-section">
            <div class="section-heading">
              <h2>校园通知</h2>
              <span>最多 4 条</span>
            </div>
            <div class="notice-card">
              <button
                v-for="notice in home.notices.slice(0, 4)"
                :key="notice.id"
                class="notice-row"
                @click="openNotice(notice.id)"
              >
                <span class="notice-copy">
                  <span class="notice-title">{{ notice.title }}</span>
                  <span class="notice-meta">{{ notice.department }} · {{ notice.date }}</span>
                </span>
                <span class="notice-category">{{ notice.category }}</span>
              </button>
              <p v-if="!home.notices.length" class="notice-empty">暂无校园通知</p>
            </div>
          </section>
        </section>

        <section v-else-if="tab === 'plan'" class="placeholder-page">
          <h1 class="page-title">日程</h1>
          <div class="card">
            <p class="card-title">待办提醒</p>
            <div v-for="todo in home.todos" :key="todo.id" class="row">
              <span class="row-title">{{ todo.title }}</span>
              <span class="row-meta" :class="{ urgent: todo.urgent }">{{ todo.deadline }}</span>
            </div>
            <p v-if="!home.todos.length" class="empty-note">今天没有待办，去日程看看这周安排</p>
          </div>
          <div class="card section-gap">
            <p class="card-title">今日活动</p>
            <div v-for="activity in home.activities" :key="activity.id" class="row">
              <span class="row-title">{{ activity.title }}</span>
              <span class="row-meta">{{ activity.time }} · {{ activity.place }}</span>
            </div>
            <p v-if="!home.activities.length" class="empty-note">近期暂无活动</p>
          </div>
        </section>

        <section v-else class="placeholder-page">
          <h1 class="page-title">我的</h1>
          <div class="profile-card">
            <span class="profile-avatar">陈</span>
            <span><strong>档案</strong><small>陈同学（本地演示）</small></span>
          </div>
          <div class="card">
            <div class="row"><span class="row-title">我的收藏</span><span class="row-meta">二期开放　›</span></div>
            <div class="row"><span class="row-title">提问历史</span><span class="row-meta">二期开放　›</span></div>
            <div class="row"><span class="row-title">关于与数据说明</span><span class="row-meta">演示数据　›</span></div>
          </div>
        </section>
      </template>

      <p v-else class="loading-state">加载中…</p>
    </main>

    <van-tabbar v-if="page === 'tabs'" v-model="tab" class="app-tabbar" active-color="#315da7" inactive-color="#8895aa" fixed>
      <van-tabbar-item name="home" icon="wap-home-o">首页</van-tabbar-item>
      <van-tabbar-item name="service" icon="apps-o">服务</van-tabbar-item>
      <van-tabbar-item name="agent">
        <template #icon><span class="agent-avatar" aria-hidden="true"><i></i><i></i></span></template>
        智能体
      </van-tabbar-item>
      <van-tabbar-item name="plan" icon="calendar-o">日程</van-tabbar-item>
      <van-tabbar-item name="mine" icon="user-o">我的</van-tabbar-item>
    </van-tabbar>
  </div>
</template>

<style scoped>
.app {
  position: relative;
  width: 100%;
  max-width: 430px;
  min-height: 100vh;
  min-height: 100dvh;
  margin: 0 auto;
  padding-bottom: 66px;
  overflow-x: hidden;
  overflow-y: auto;
  background: #f3f6fb;
  color: #17263f;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
.page { min-height: calc(100vh - 66px); min-height: calc(100dvh - 66px); }
.home { padding: 0 16px 18px; }
.home-hero {
  position: relative;
  display: flex;
  min-height: 176px;
  margin: 0 -16px;
  padding: 44px 20px 24px;
  box-sizing: border-box;
  align-items: flex-start;
  justify-content: space-between;
  background:
    linear-gradient(180deg, rgba(33, 75, 126, .44), rgba(232, 241, 252, .12) 68%, #f3f6fb 100%),
    linear-gradient(135deg, #6888a9 0%, #c3d6e8 52%, #e8eef5 100%);
}
.greeting {
  display: flex;
  flex-direction: column;
  gap: 5px;
  max-width: 62%;
  padding: 0;
  border: 0;
  background: transparent;
  color: #fff;
  text-align: left;
}
.greeting-title { font-size: 23px; line-height: 1.25; font-weight: 700; }
.greeting-sub { font-size: 13px; white-space: nowrap; opacity: .94; }
.weather {
  display: grid;
  grid-template-columns: 25px auto;
  grid-template-rows: auto auto;
  column-gap: 5px;
  align-items: center;
  margin-top: 2px;
  padding: 9px 11px;
  border: 1px solid rgba(255,255,255,.62);
  border-radius: 20px;
  background: rgba(255,255,255,.82);
  box-shadow: 0 6px 18px rgba(38, 66, 104, .08);
  color: #20344f;
}
.weather-icon { grid-row: 1 / 3; color: #5178ab; font-size: 23px; line-height: 1; }
.weather-copy { font-size: 14px; font-weight: 700; white-space: nowrap; }
.weather-place { grid-column: 2; color: #8190a4; font-size: 10px; white-space: nowrap; }
.search-entry {
  display: flex;
  width: 100%;
  height: 48px;
  align-items: center;
  gap: 12px;
  margin: -4px 0 14px;
  padding: 0 18px;
  border: 0;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 8px 22px rgba(42, 69, 108, .08);
  color: #8392a8;
  font: inherit;
  font-size: 14px;
  text-align: left;
}
.search-symbol {
  position: relative;
  width: 15px;
  height: 15px;
  border: 2px solid #8798b0;
  border-radius: 50%;
  box-sizing: border-box;
}
.search-symbol::after {
  position: absolute;
  right: -5px;
  bottom: -3px;
  width: 6px;
  height: 2px;
  transform: rotate(45deg);
  border-radius: 2px;
  background: #8798b0;
  content: '';
}
.summary-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.summary-card {
  display: flex;
  min-width: 0;
  min-height: 148px;
  flex-direction: column;
  align-items: stretch;
  padding: 14px 14px 12px;
  border: 0;
  border-radius: 19px;
  background: #fff;
  box-shadow: 0 9px 22px rgba(42, 69, 108, .07);
  color: #314762;
  font: inherit;
  text-align: left;
}
.summary-heading { display: flex; justify-content: space-between; color: #647a98; font-size: 14px; }
.summary-card > .summary-heading { width: 100%; padding: 0; border: 0; background: transparent; font: inherit; text-align: left; }
.summary-heading span { color: #315da7; font-size: 20px; line-height: 16px; }
.summary-count { margin: 5px 0 3px; color: #315da7; font-size: 34px; line-height: 1; font-weight: 750; }
.summary-count small { color: #7185a3; font-size: 13px; font-weight: 600; }
.summary-line { display: flex; min-width: 0; gap: 5px; margin-top: 5px; color: #71829a; font-size: 11px; line-height: 1.25; white-space: nowrap; }
.todo-link { width: 100%; justify-content: space-between; padding: 0; border: 0; background: transparent; font: inherit; text-align: left; }
.summary-time { flex: 0 0 auto; }
.summary-task { overflow: hidden; color: #d34b3f; text-overflow: ellipsis; }
.summary-task.urgent, .summary-deadline.urgent { color: #d9473f; }
.summary-deadline { flex: 0 0 auto; color: #8b98aa; }
.summary-empty { margin-top: 8px; color: #8b98aa; font-size: 11px; line-height: 1.45; }
.notice-section { margin-top: 19px; }
.section-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 9px; }
.section-heading h2 { margin: 0; color: #1d2c43; font-size: 17px; font-weight: 700; }
.section-heading > span { color: #8492a7; font-size: 11px; }
.notice-card { padding: 0 14px; border-radius: 18px; background: #fff; box-shadow: 0 8px 22px rgba(42, 69, 108, .06); }
.notice-row {
  display: flex;
  width: 100%;
  min-height: 53px;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 0;
  border: 0;
  border-bottom: 1px solid #e8edf4;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
}
.notice-row:last-child { border-bottom: 0; }
.notice-copy { display: flex; min-width: 0; flex-direction: column; gap: 3px; }
.notice-title { overflow: hidden; color: #293a52; font-size: 13px; text-overflow: ellipsis; white-space: nowrap; }
.notice-meta { overflow: hidden; color: #8a97aa; font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.notice-category { flex: 0 0 auto; padding: 3px 8px; border-radius: 12px; background: #edf3fc; color: #426ba9; font-size: 10px; }
.notice-empty { margin: 0; padding: 18px 0; color: #8a97aa; font-size: 13px; text-align: center; }
.placeholder-page { padding: 24px 16px; }
.page-title { margin: 0 0 16px; color: #1d2c43; font-size: 22px; font-weight: 700; }
.card { padding: 14px; border-radius: 16px; background: #fff; box-shadow: 0 7px 20px rgba(42, 69, 108, .05); }
.section-gap { margin-top: 12px; }
.card-title { margin: 0 0 7px; color: #354d6b; font-size: 14px; font-weight: 700; }
.row { display: flex; justify-content: space-between; gap: 8px; padding: 11px 0; border-top: 1px solid #edf0f5; font-size: 13px; }
.row-title { min-width: 0; overflow: hidden; color: #31445e; text-overflow: ellipsis; white-space: nowrap; }
.row-meta { flex: 0 0 auto; color: #8b98aa; font-size: 11px; white-space: nowrap; }
.row-meta.urgent { color: #d9473f; }
.empty-note { margin: 0; padding: 10px 0; color: #8b98aa; font-size: 12px; }
.profile-card { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; padding: 16px; border-radius: 16px; background: #fff; }
.profile-avatar { display: grid; width: 48px; height: 48px; place-items: center; border-radius: 50%; background: #e8f0fc; color: #315da7; font-size: 20px; font-weight: 700; }
.profile-card strong, .profile-card small { display: block; }
.profile-card strong { color: #253850; font-size: 15px; }
.profile-card small { margin-top: 3px; color: #8b98aa; font-size: 11px; }
.error-state, .loading-state { padding: 40px 18px; color: #7e8da3; font-size: 14px; text-align: center; }
.error-state { color: #c83d38; }
.agent-avatar { display: flex; width: 24px; height: 20px; align-items: center; justify-content: center; gap: 4px; border: 1px solid #a9c5ec; border-radius: 10px; background: linear-gradient(145deg, #8cb8f5, #426fcb); box-shadow: 0 2px 4px rgba(49, 93, 167, .2); }
.agent-avatar i { width: 3px; height: 6px; border-radius: 50%; background: #fff; }
:deep(.app-tabbar) { left: 50%; width: min(100%, 430px); height: 66px; transform: translateX(-50%); border-top: 1px solid #e4e9f1; box-shadow: 0 -4px 16px rgba(31, 57, 91, .04); }
:deep(.app-tabbar .van-tabbar-item) { color: #8995a8; }
:deep(.app-tabbar .van-tabbar-item--active) { color: #315da7; }
:deep(.app-tabbar .van-tabbar-item__icon) { margin-bottom: 3px; font-size: 19px; }
:deep(.app-tabbar .van-tabbar-item__text) { font-size: 11px; }
@media (max-height: 700px) and (max-width: 430px) {
  .home { padding-bottom: 10px; }
  .home-hero { min-height: 132px; padding-top: 34px; padding-bottom: 18px; }
  .search-entry { height: 44px; margin-bottom: 10px; }
  .summary-cards { gap: 10px; }
  .summary-card { min-height: 125px; padding: 10px 12px; }
  .summary-count { font-size: 30px; }
  .summary-line { margin-top: 4px; }
  .notice-section { margin-top: 14px; }
  .section-heading { margin-bottom: 7px; }
  .notice-row { min-height: 41px; padding: 5px 0; }
  .notice-title { font-size: 12px; }
}
@media (min-width: 600px) {
  .app {
    height: min(100dvh, 932px);
    min-height: min(100dvh, 932px);
    border-radius: 18px;
    box-shadow: 0 18px 60px rgba(33, 54, 80, .16);
  }
  .page { min-height: calc(100% - 66px); }
  :deep(.app-tabbar) { bottom: max(0px, calc((100dvh - 932px) / 2)); }
}
@media (max-width: 360px) {
  .home { padding-right: 12px; padding-left: 12px; }
  .home-hero { margin-right: -12px; margin-left: -12px; padding-right: 16px; padding-left: 16px; }
  .greeting-title { font-size: 21px; }
  .weather { padding-right: 8px; padding-left: 8px; }
  .summary-card { padding-right: 11px; padding-left: 11px; }
  .summary-line { font-size: 10px; }
}
</style>
