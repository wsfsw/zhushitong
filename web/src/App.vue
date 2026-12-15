<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { showToast } from 'vant'
import { api } from './api.js'
import marathon from './assets/event-marathon.jpg'
import lecture from './assets/event-lecture.jpg'
import fair from './assets/event-fair.jpg'
import Splash from './Splash.vue'
import Guide from './Guide.vue'
import Chat from './Chat.vue'
import Search from './Search.vue'
import Service from './Service.vue'
import Notice from './Notice.vue'

const tab = ref('home')
const page = ref('tabs')
const home = ref({ activities: [], notices: [], todos: [], pending_count: 0, activity_count: 0 })
const images = { marathon, 'ai-lecture': lecture, 'club-fair': fair }
let revision = 0
async function refresh() {
  const current = ++revision
  const result = await api.request('/home')
  if (current !== revision) return
  if (!result.ok) return showToast(result.error)
  const data = result.data
  for (const event of data.activities) {
    event.image = images[event.id]
    event.dateLabel = formatNoticeDate(event.date)
  }
  home.value = data
}
onMounted(() => {
  refresh()
  window.addEventListener('online', refresh)
  window.addEventListener('focus', refresh)
})
onUnmounted(() => {
  window.removeEventListener('online', refresh)
  window.removeEventListener('focus', refresh)
})
watch(tab, name => {
  if (name === 'home' || name === 'plan') refresh()
})
const splash = ref(true)
const seed = ref('')
const noticeId = ref('')
const searchQuery = ref('')
const planMode = ref('todo')
const pending = computed(() => home.value.todos.filter(t => !t.done))
const completedTodos = computed(() => home.value.todos.filter(t => t.done).map(t => t.id))
const saving = new Set()

function openGuide(id) {
  if (!id) return showToast('该事项暂无办理指南')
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

function allowTab(name) {
  if (name !== 'mine') return true
  showProfileMessage()
  return false
}

function navigateTab(item) {
  const name = item?.name
  if (!name || name === 'mine') return
  tab.value = name
  page.value = 'tabs'
}

async function toggleTodo(id) {
  if (saving.has(id)) return
  saving.add(id)
  try {
    const result = await api.request('/todos/' + encodeURIComponent(id), 'PATCH', {
      done: !completedTodos.value.includes(id),
    })
    if (!result.ok) showToast(result.error)
    await refresh()
  } finally {
    saving.delete(id)
  }
}

function showProfileMessage() {
  showToast('个人功能暂未开放')
}

function formatNoticeDate(date) {
  const match = /^(\d{4})-(\d{1,2})-(\d{1,2})/.exec(date)
  return match ? `${Number(match[2])} 月 ${Number(match[3])} 日` : date
}
</script>

<template>
  <div class="app">
    <Splash v-if="splash" @done="splash = false" />

    <Guide v-if="page === 'guide'" @close="page = 'tabs'" @ask="openChat('在读证明怎么开')" />
    <Search
      v-if="page === 'search'"
      v-model="searchQuery"
      @activity="planMode = 'activity'; tab = 'plan'; page = 'tabs'"
      @close="page = 'tabs'"
      @open="openGuide"
      @ask="openChat"
    />
    <Notice v-if="page === 'notice'" :notice-id="noticeId" @close="page = 'tabs'" @open="openGuide" @ask="openChat" />
    <Chat v-show="page === 'tabs' && tab === 'agent'" :quick="home?.quick || []" :seed="seed" @seeded="seed = ''" @close="tab = 'home'" />
    <Service v-if="page === 'tabs' && tab === 'service'" @open="openGuide" @close="tab = 'home'" />

    <main v-show="page === 'tabs' && tab !== 'agent' && tab !== 'service'" class="page">
      <section v-if="tab === 'home'" class="home">
          <header class="home-hero">
            <button class="greeting" aria-label="打开我的" @click="showProfileMessage">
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
            <button class="summary-card" @click="planMode = 'activity'; tab = 'plan'">
              <span class="summary-heading">今日活动 <span aria-hidden="true">›</span></span>
              <span class="summary-count">{{ home.activity_count }}<small> 项</small></span>
              <template v-if="home.activities.length">
                <span v-for="activity in home.activities.slice(0, 2)" :key="activity.id" class="summary-line">
                  <span class="summary-title">{{ activity.title }}</span>
                  <span class="summary-time">{{ activity.time }}</span>
                </span>
              </template>
              <span v-else class="summary-empty">近期暂无活动</span>
            </button>
            <section class="summary-card">
              <button class="summary-heading" @click="planMode = 'todo'; tab = 'plan'">待办提醒 <span aria-hidden="true">›</span></button>
              <span class="summary-count">{{ home.pending_count }}<small> 项</small></span>
              <template v-if="pending.length">
                <button v-for="todo in pending.slice(0, 2)" :key="todo.id" class="summary-line todo-link" @click="openGuide(todo.guide_id)">
                  <span class="summary-task" :class="{ urgent: todo.urgent }">{{ todo.title }}</span>
                  <span class="summary-deadline">{{ todo.deadlineText || todo.deadline }}</span>
                </button>
              </template>
              <span v-else class="summary-empty">今天没有待办，去日程看看这周安排</span>
            </section>
          </div>

          <section class="notice-section">
            <div class="section-heading">
              <h2>校园通知</h2>
              <span>全部 ›</span>
            </div>
            <div class="notice-card">
              <button
                v-for="notice in home.notices"
                :key="notice.id"
                class="notice-row"
                @click="openNotice(notice.id)"
              >
                <span class="notice-copy">
                  <span class="notice-title-line">
                    <span class="notice-title">{{ notice.title }}</span>
                    <span class="notice-category">{{ notice.category }}</span>
                  </span>
                  <span class="notice-meta">{{ notice.department }} · {{ formatNoticeDate(notice.date) }}</span>
                </span>
              </button>
              <p v-if="!home.notices.length" class="notice-empty">暂无校园通知</p>
            </div>
          </section>
        </section>

        <section v-else-if="tab === 'plan'" class="plan-page">
          <header class="subpage-head">
            <button class="back-round" aria-label="返回首页" @click="tab = 'home'">‹</button>
            <h1>日程</h1>
          </header>
          <div class="plan-switch">
            <button :class="{ active: planMode === 'todo' }" @click="planMode = 'todo'">待办 · {{ home.pending_count }}</button>
            <button :class="{ active: planMode === 'activity' }" @click="planMode = 'activity'">活动 · {{ home.activities.length }}</button>
          </div>

          <template v-if="planMode === 'todo'">
            <div class="todo-card">
              <div v-for="todo in home.todos" :key="todo.id" class="todo-row">
                <button
                  class="todo-check"
                  :class="{ checked: completedTodos.includes(todo.id), urgent: todo.urgent }"
                  :aria-pressed="completedTodos.includes(todo.id)"
                  :aria-label="completedTodos.includes(todo.id) ? `标记${todo.title}未完成` : `完成${todo.title}`"
                  @click="toggleTodo(todo.id)"
                >
                  <span v-if="completedTodos.includes(todo.id)" aria-hidden="true">✓</span>
                </button>
                <button class="todo-copy" @click="todo.guide_id ? openGuide(todo.guide_id) : showToast('原型事项，办理资料待核验')">
                  <strong :class="{ done: completedTodos.includes(todo.id) }">{{ todo.title }}</strong>
                  <small>{{ todo.place }}</small>
                </button>
                <span class="todo-date" :class="{ urgent: todo.urgent }">{{ todo.deadlineText || todo.deadline }}</span>
              </div>
            </div>
            <p v-if="!home.todos.length" class="empty-note">今天没有待办，去日程看看这周安排</p>
          </template>

          <template v-if="planMode === 'todo' || planMode === 'activity'">
            <div class="plan-section-title">
              <h2>近期活动</h2>
              <span>{{ home.activities.length }} 项</span>
            </div>
            <div class="activity-card">
              <div v-for="activity in home.activities" :key="activity.id" class="activity-row">
                <img v-if="activity.image" :src="activity.image" alt="" class="activity-thumb" />
                <span v-else class="activity-thumb activity-placeholder" aria-hidden="true">活</span>
                <div class="activity-copy">
                  <strong>{{ activity.title }}</strong>
                  <small>{{ activity.dateLabel }} {{ activity.time }} · {{ activity.place }} · {{ activity.department }}</small>
                </div>
              </div>
            </div>
          </template>
        </section>

        <section v-else class="mine-page">
          <header class="subpage-head">
            <button class="back-round" aria-label="返回首页" @click="tab = 'home'">‹</button>
            <h1>我的</h1>
          </header>
          <div class="profile-identity">
            <span class="profile-avatar" aria-hidden="true"><i></i><i></i></span>
            <span><strong>陈同学</strong><small>计算机学院 · 2025 级</small></span>
          </div>
          <div class="mine-card">
            <button @click="showProfileMessage">我的收藏 <span>›</span></button>
            <button @click="showProfileMessage">提问历史 <span>›</span></button>
            <button @click="showProfileMessage">消息通知 <span>›</span></button>
          </div>
          <div class="mine-card">
            <button @click="showProfileMessage">关于与数据说明 <span>›</span></button>
            <button @click="showProfileMessage">清除本地数据 <span>›</span></button>
          </div>
          <p class="privacy-note">本原型使用演示数据。提问会发送至配置的问答服务，请勿输入姓名、学号、联系方式等个人信息；办事内容以窗口答复为准。</p>
        </section>
    </main>

    <van-tabbar :before-change="allowTab" v-if="page === 'tabs' || page === 'search'" v-model="tab" class="app-tabbar" active-color="#315da7" inactive-color="#8895aa" fixed @click-tab="navigateTab">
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
    linear-gradient(180deg, rgba(20, 45, 76, .35), rgba(30, 55, 82, .18) 58%, #f3f6fb 100%),
    url('./assets/home-campus-panorama.jpg');
  background-position: center, center 54%;
  background-size: cover;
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
  border: 1px solid #e7edf5;
  border-radius: 19px;
  background: #fff;
  box-shadow: 0 11px 26px rgba(42, 69, 108, .11);
  color: #314762;
  font: inherit;
  text-align: left;
}
.summary-heading { display: flex; justify-content: space-between; color: #647a98; font-size: 15px; }
.summary-card > .summary-heading { width: 100%; padding: 0; border: 0; background: transparent; font: inherit; font-size: 15px; text-align: left; }
.summary-heading span { color: #315da7; font-size: 20px; line-height: 16px; }
.summary-count { margin: 5px 0 3px; color: #315da7; font-size: 34px; line-height: 1; font-weight: 750; }
.summary-count small { color: #7185a3; font-size: 13px; font-weight: 600; }
.summary-line { display: flex; min-width: 0; gap: 7px; margin-top: 5px; color: #71829a; font-size: 12px; line-height: 1.3; white-space: nowrap; }
.summary-title { min-width: 0; flex: 0 1 auto; overflow: hidden; text-overflow: ellipsis; }
.summary-time { flex: 0 0 auto; }
.todo-link { width: 100%; justify-content: space-between; padding: 0; border: 0; background: transparent; font: inherit; font-size: 12px; text-align: left; }
.summary-task { min-width: 0; overflow: hidden; color: #71829a; text-overflow: ellipsis; }
.summary-task.urgent { color: #d9473f; }
.summary-deadline { flex: 0 0 auto; color: #8b98aa; }
.summary-empty { margin-top: 8px; color: #8b98aa; font-size: 11px; line-height: 1.45; }
.notice-section { margin-top: 21px; }
.section-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 9px; }
.section-heading h2 { margin: 0; color: #1d2c43; font-size: 17px; font-weight: 700; }
.section-heading > span { color: #8492a7; font-size: 11px; }
.notice-card { padding: 0 14px; border: 1px solid #e7edf5; border-radius: 20px; background: #fff; box-shadow: 0 10px 24px rgba(42, 69, 108, .09); }
.notice-row {
  display: flex;
  width: 100%;
  min-height: 68px;
  align-items: center;
  gap: 8px;
  padding: 11px 0;
  border: 0;
  border-bottom: 1px solid #e8edf4;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
}
.notice-row:last-child { border-bottom: 0; }
.notice-copy { display: flex; min-width: 0; flex: 1; flex-direction: column; gap: 3px; }
.notice-title-line { display: flex; min-width: 0; align-items: center; gap: 8px; }
.notice-title { min-width: 0; overflow: hidden; color: #293a52; font-size: 15px; text-overflow: ellipsis; white-space: nowrap; }
.notice-meta { overflow: hidden; color: #8a97aa; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.notice-category { flex: 0 0 auto; padding: 4px 10px; border-radius: 14px; background: #eaf1fb; color: #315da7; font-size: 12px; }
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
.agent-avatar { display: flex; width: 24px; height: 20px; align-items: center; justify-content: center; gap: 4px; border: 1px solid #a9c5ec; border-radius: 10px; background: linear-gradient(145deg, #8cb8f5, #426fcb); box-shadow: 0 2px 4px rgba(49, 93, 167, .2); }
.agent-avatar i { width: 3px; height: 6px; border-radius: 50%; background: #fff; }
.plan-page, .mine-page { min-height: calc(100vh - 66px); min-height: calc(100dvh - 66px); padding: 6px 18px 22px; background: #f3f6fb; }
.subpage-head { display: flex; height: 46px; align-items: center; gap: 12px; margin: 1px 0 20px; }
.subpage-head h1 { margin: 0; color: #1d2c43; font-size: 19px; font-weight: 700; }
.back-round { display: grid; width: 34px; height: 34px; place-items: center; padding: 0 0 3px; border: 0; border-radius: 50%; background: #fff; box-shadow: 0 4px 12px rgba(42, 69, 108, .08); color: #315da7; font-size: 25px; line-height: 1; }
.plan-switch { display: grid; grid-template-columns: repeat(2, 1fr); gap: 4px; margin-bottom: 10px; padding: 4px; border-radius: 14px; background: #e8edf5; }
.plan-switch button { min-height: 38px; border: 0; border-radius: 11px; background: transparent; color: #6f8097; font-size: 14px; }
.plan-switch button.active { background: #fff; box-shadow: 0 3px 9px rgba(42, 69, 108, .08); color: #315da7; font-weight: 700; }
.todo-card, .activity-card { overflow: hidden; padding: 0 14px; border-radius: 20px; background: #fff; box-shadow: 0 8px 22px rgba(42, 69, 108, .06); }
.todo-row { display: flex; min-height: 65px; align-items: center; gap: 10px; padding: 9px 0; border-bottom: 1px solid #e5eaf1; }
.todo-row:last-child { border-bottom: 0; }
.todo-check { display: grid; width: 19px; height: 19px; flex: 0 0 19px; place-items: center; padding: 0; border: 2px solid #c9d2df; border-radius: 6px; background: #fff; color: #fff; font-size: 12px; }
.todo-check.urgent { border-color: #d9473f; }
.todo-check.checked { border-color: #315da7; background: #315da7; }
.todo-copy { display: flex; min-width: 0; flex: 1; flex-direction: column; align-items: flex-start; gap: 4px; padding: 0; border: 0; background: transparent; text-align: left; }
.todo-copy strong { overflow: hidden; max-width: 100%; color: #293d57; font-size: 14px; text-overflow: ellipsis; white-space: nowrap; }
.todo-copy strong.done { color: #8b98aa; text-decoration: line-through; }
.todo-copy small { overflow: hidden; max-width: 100%; color: #8492a7; font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.todo-date { flex: 0 0 auto; align-self: flex-start; margin-top: 4px; padding: 5px 9px; border-radius: 16px; background: #eff3f8; color: #73839a; font-size: 11px; white-space: nowrap; }
.todo-date.urgent { background: #fff0ef; color: #ca4a41; font-weight: 650; }
.plan-section-title { display: flex; align-items: center; justify-content: space-between; margin: 20px 0 9px; }
.plan-section-title h2 { margin: 0; color: #1d2c43; font-size: 17px; font-weight: 700; }
.plan-section-title span { color: #8492a7; font-size: 12px; }
.activity-row { display: flex; min-height: 82px; align-items: center; gap: 11px; padding: 10px 0; border-bottom: 1px solid #e5eaf1; }
.activity-row:last-child { border-bottom: 0; }
.activity-thumb { width: 54px; height: 54px; flex: 0 0 54px; border-radius: 13px; object-fit: cover; }
.activity-placeholder { display: grid; place-items: center; background: #eaf1fc; color: #315da7; font-size: 17px; font-weight: 700; }
.activity-copy { display: flex; min-width: 0; flex-direction: column; gap: 5px; }
.activity-copy strong { overflow: hidden; color: #293d57; font-size: 14px; text-overflow: ellipsis; white-space: nowrap; }
.activity-copy small { display: -webkit-box; overflow: hidden; color: #8492a7; font-size: 11px; line-height: 1.45; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.profile-identity { display: flex; align-items: center; gap: 13px; margin: 1px 0 20px; }
.profile-avatar { position: relative; display: flex; width: 52px; height: 52px; flex: 0 0 52px; align-items: center; justify-content: center; gap: 6px; border-radius: 19px; background: #edf3fc; }
.profile-avatar::before { position: absolute; inset: 8px 6px; border-radius: 24px; background: linear-gradient(145deg, #83b9ff, #396bdc); content: ''; }
.profile-avatar i { z-index: 1; width: 5px; height: 10px; border-radius: 50%; background: #fff; }
.profile-identity strong, .profile-identity small { display: block; }
.profile-identity strong { color: #1d2c43; font-size: 18px; font-weight: 700; }
.profile-identity small { margin-top: 4px; color: #8492a7; font-size: 12px; }
.mine-card { overflow: hidden; margin-bottom: 12px; border-radius: 20px; background: #fff; box-shadow: 0 7px 20px rgba(42, 69, 108, .05); }
.mine-card button { display: flex; width: 100%; min-height: 49px; align-items: center; justify-content: space-between; padding: 0 14px; border: 0; border-bottom: 1px solid #e8edf4; background: #fff; color: #31445e; font-size: 14px; text-align: left; }
.mine-card button:last-child { border-bottom: 0; }
.mine-card button span { color: #a4b1c2; font-size: 22px; }
.privacy-note { margin: 12px 0 0; color: #8492a7; font-size: 11px; line-height: 1.6; }
:deep(.app-tabbar) { left: 50%; width: min(100%, 430px); height: 66px; transform: translateX(-50%); border-top: 1px solid #e4e9f1; box-shadow: 0 -4px 16px rgba(31, 57, 91, .04); }
:deep(.app-tabbar .van-tabbar-item) { color: #8995a8; }
:deep(.app-tabbar .van-tabbar-item--active) { color: #315da7; }
:deep(.app-tabbar .van-tabbar-item__icon) { margin-bottom: 3px; font-size: 19px; }
:deep(.app-tabbar .van-tabbar-item__text) { font-size: 11px; }
.agent-avatar { width: 38px; height: 32px; gap: 6px; transform: translateY(-7px); border-width: 2px; border-radius: 18px; box-shadow: 0 5px 12px rgba(49, 93, 167, .28); }
.agent-avatar i { width: 4px; height: 8px; }
:deep(.app-tabbar .van-tabbar-item:nth-child(3) .van-tabbar-item__icon) { margin-bottom: -2px; }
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
  .summary-line { font-size: 9px; }
}
</style>
