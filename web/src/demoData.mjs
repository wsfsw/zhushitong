import eventFair from './assets/event-fair.jpg'
import eventLecture from './assets/event-lecture.jpg'
import eventMarathon from './assets/event-marathon.jpg'

const today = new Date()

function dateOffset(days) {
  const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days)
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-')
}

function dateLabel(days) {
  const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days)
  return `${date.getMonth() + 1} 月 ${date.getDate()} 日`
}

export const QUICK_QUESTIONS = [
  '在读证明怎么开',
  '要带照片吗',
  '多久能拿到',
  '图书馆周六开门吗',
]

export const CATEGORIES = [
  { name: '教务', description: '学籍证明 · 成绩单 · 缓考免修 · 转专业', enabled: true, guide_id: 'enrollment' },
  { name: '学工', description: '奖助学金 · 请假 · 宿舍调整 · 心理预约', enabled: false },
  { name: '后勤', description: '报修 · 水电充值 · 门禁权限 · 快递点', enabled: false },
  { name: '图书馆', description: '借阅续借 · 查重 · 座位预约 · 馆际互借', enabled: false },
  { name: '财务与一卡通', description: '缴费 · 发票 · 校园卡补办', enabled: false },
]

export const GUIDE = {
  item: '在读证明办理',
  id: 'enrollment',
  source_id: 'enrollment',
  department: '模拟教务处',
  scope: '通用',
  version: 1,
  demo: true,
  updated: '2026-12-14',
  expires: '2027-12-14',
  status: '有效',
  notice: '演示数据，仅用于测试。',
  contact: '模拟教务处示例窗口（演示数据，电话待核验）',
  duration: '示例流程中窗口核对并出具证明约需 5 分钟。',
  answers: {
    时长: '示例流程中窗口核对并出具证明约需 5 分钟。',
  },
  sections: [
    {
      title: '材料清单',
      content: {
        student_card: {
          name: '学生证',
          quantity: '1 份',
          form: '待核验',
          obtain: '自备',
          required: true,
        },
      },
    },
    {
      title: '办理地点与时间',
      content: [
        '示例楼一层 101 室 1 号窗口',
        '工作日 09:00–11:30，节假日及非办公时间暂停办理',
      ],
    },
    {
      title: '办理流程',
      content: [
        '学生在模拟窗口出示材料（约 1 分钟）',
        '窗口核对并出具证明（示例时长 5 分钟）',
      ],
    },
    {
      title: '信息来源',
      content: {
        title: '在读证明办理指南（虚构演示）',
        clause: '第二条',
        published: '2026-12-14',
        url: 'https://example.org/enrollment',
        quote: '学生携带学生证 1 份，于工作日 09:00–11:30 前往示例楼一层 101 室 1 号窗口办理，节假日及非办公时间暂停办理。学生出示材料约 1 分钟，窗口核对并出具证明约需 5 分钟。',
      },
      updated: '2026-12-14',
      contact: '模拟教务处示例窗口（演示数据，电话待核验）',
      statement: '内容整理自公开指南，最终以窗口答复为准',
    },
  ],
}

export const NOTICES = [
  {
    id: 'exam',
    title: '关于本学期期末考试安排',
    category: '教务',
    department: '教务处',
    date: '2026-12-11',
    body: '原型示例通知，具体安排及要求待核验。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
  {
    id: 'library-hours',
    title: '图书馆期末周延长开放时间',
    category: '图书馆',
    department: '图书馆',
    date: '2026-12-10',
    body: '原型示例通知，开放时间及安排待核验。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
  {
    id: 'card-maintenance',
    title: '校园卡系统维护公告',
    category: '后勤',
    department: '信息中心',
    date: '2026-12-09',
    body: '原型示例通知，维护时间及影响范围待核验。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
  {
    id: 'winter-leave',
    title: '寒假离校登记工作安排',
    category: '学工',
    department: '学生工作处',
    date: '2026-12-08',
    body: '原型示例通知，登记方式及时间待核验。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
]

export const HOME = {
  demo: true,
  greeting: '早上好，陈同学',
  weather: '多云 22°',
  activities: [
    {
      id: 'marathon',
      title: '校园马拉松',
      time: '09:00',
      date: dateOffset(1),
      dateLabel: dateLabel(1),
      place: '田径场',
      department: '体育部',
      image: eventMarathon,
    },
    {
      id: 'ai-lecture',
      title: 'AI 前沿讲座：大模型与教育',
      time: '14:30',
      date: dateOffset(1),
      dateLabel: dateLabel(1),
      place: '教学楼 B301',
      department: '计算机学院',
      image: eventLecture,
    },
    {
      id: 'club-fair',
      title: '社团招新集市',
      time: '全天',
      date: dateOffset(2),
      dateLabel: dateLabel(2),
      place: '学生活动中心',
      department: '校团委',
      image: eventFair,
    },
    {
      id: 'career-talk',
      title: '生涯讲座',
      time: '11:00',
      date: dateOffset(3),
      dateLabel: dateLabel(3),
      place: '教学楼',
      department: '就业指导中心',
    },
    {
      id: 'volunteer-training',
      title: '志愿者培训',
      time: '16:00',
      date: dateOffset(4),
      dateLabel: dateLabel(4),
      place: '学生活动中心',
      department: '校团委',
    },
  ],
  todos: [
    {
      id: 'demo-1',
      title: '在读证明办理',
      deadline: dateOffset(4),
      deadlineText: '本周五前',
      place: '行政楼 A 座 203 · 学籍科窗口',
      done: false,
      guide_id: 'enrollment',
      urgent: true,
    },
    {
      id: 'demo-2',
      title: '缓考申请提交',
      deadline: dateOffset(4),
      deadlineText: '12/18 截止',
      place: '教务处 · 需学院签章',
      done: false,
      urgent: false,
    },
    {
      id: 'demo-4',
      title: '图书馆还书',
      deadline: dateOffset(0),
      deadlineText: '12/14',
      place: '图书馆二楼借还台',
      done: false,
      urgent: false,
    },
  ],
  notices: NOTICES,
  pending_count: 3,
  todo_count: 3,
  activity_count: 3,
  quick: QUICK_QUESTIONS,
}

export const HOT_ITEMS = [
  {
    id: 'enrollment',
    name: GUIDE.item,
    department: '教务处学籍科',
    duration: '约 10 分钟',
    tag: '高频',
    available: true,
    demo: true,
  },
  {
    id: 'transcript',
    name: '成绩单打印',
    department: '教务处',
    duration: '原型示例 · 办理信息待核验',
    tag: '高频',
    available: false,
    demo: true,
  },
  {
    id: 'deferral',
    name: '缓考申请',
    department: '教务处',
    duration: '原型示例 · 截止时间待核验',
    tag: '限时',
    available: false,
    demo: true,
  },
]

const aliases = ['在读证明', '在校证明', '开证明', '学籍证明', '在读证', '在校生证明', '就读证明', '学籍科']
const suggestions = ['在读证明怎么办', '缓考', '成绩单', '图书馆']

export function searchLocal(query) {
  const value = query.trim()
  if (!value) return null
  const matched = aliases.some(alias => alias.includes(value) || value.includes(alias))
    || value === '在'
  return {
    groups: matched
      ? [
          {
            name: '办事事项',
            total: 2,
            results: [
              {
                id: GUIDE.id,
                guide_id: GUIDE.id,
                title: GUIDE.item,
                meta: '教务处学籍科 · 四段式内容页',
              },
              {
                id: 'replacement',
                title: '在读证明补办',
                meta: '教务处学籍科 · 原型示例，内容待核验',
              },
            ],
          },
          {
            name: '活动',
            total: 0,
            results: [],
          },
          {
            name: '组织',
            total: 1,
            results: [{
              id: 'computer-science',
              title: '计算机学院',
              meta: '学院办公室 · 行政楼 C 座 401（原型示例）',
            }],
          },
          {
            name: '地点',
            total: 1,
            results: [{
              id: 'enrollment-office',
              title: '行政楼 A 座 203 · 学籍科窗口',
              meta: '主管部门：教务处学籍科（原型示例）',
            }],
          },
        ]
      : [],
    suggest: matched ? [] : suggestions,
  }
}

const refuseA = {
  message: '这个问题在现有演示指南里没有找到明确规定。为避免误导，我不做推测。请联系对应窗口核实。',
  contact: '请联系校内咨询窗口，电话、地点和办公时间待核验。',
}
const refuseB = {
  message: '这涉及个人成绩或学籍信息，不在本助手的处理范围内，也无法查询办理进度。请到教务系统或窗口办理，这里只提供公开流程说明。',
  contact: '请联系教务窗口，电话、地点和办公时间待核验。',
}
const refuseC = {
  message: '这不是校内办事问题，我帮不上，建议使用通用搜索。',
  contact: '请联系校内咨询窗口，电话、地点和办公时间待核验。',
}

function answerText(query, hasGuideContext) {
  if (/照片|相片|证件照/.test(query)) {
    return ['待核验', hasGuideContext
      ? '接上一条「在读证明」：材料表中未列照片要求；若用于特定用途，建议现场确认（来源同上）。'
      : '在读证明材料表中未列照片要求；若用于特定用途，建议向主管窗口确认。']
  }
  if (/多久|多长时间|几天|几分钟/.test(query)) {
    return ['有效', GUIDE.answers['时长']]
  }
  if (/收费|费用|多少钱/.test(query)) {
    return ['待核验', '演示指南未说明是否收费，请向主管窗口确认。']
  }
  if (/预约|英文|翻译|盖章|公章|复印件|模板|电话/.test(query)) {
    return ['待核验', '演示指南未核实该项要求，请向主管窗口确认。']
  }
  if (/周六|周末|工作日|几点|办公时间/.test(query)) {
    return ['有效', GUIDE.sections[1].content[1]]
  }
  if (/在哪|哪里|地点|窗口|几楼|去哪/.test(query)) {
    return ['有效', GUIDE.sections[1].content[0]]
  }
  if (/材料|带什么|需要什么|学生证/.test(query)) {
    return ['有效', '学生证 1 份（形式待核验，自备）。']
  }
  if (/流程|怎么开|怎么办|怎么弄/.test(query)) {
    return ['有效', GUIDE.sections[2].content.join('；')]
  }
  return ['待核验', '演示指南未核实该项要求，请向主管窗口确认。']
}

export function answerLocal(question, hasGuideContext = false) {
  const query = question.replace(/\s/g, '')
  if (/成绩|学号|身份证(?!明)|进度|我的学籍(?!证明)|查学籍|手机号|绩点|审核通过了吗/.test(query)) {
    return { kind: 'refuse', data: refuseB }
  }
  if (/股票|天气|笑话|写诗|菜谱|世界杯|彩票|编程|旅游|做饭|汇率|写代码/.test(query)) {
    return { kind: 'refuse', data: refuseC }
  }
  if (/图书馆|缓考|校园卡|奖学金|报修|学费|请假|宿舍|转专业|选课|借书|奖助|一卡通/.test(query)) {
    return { kind: 'refuse', data: refuseA }
  }
  const isGuideQuestion = aliases.some(alias => query.includes(alias))
    || /证明.*(多久|时间|几点|周六|周末|费用|多少钱|收费|预约|材料|照片|哪里|在哪)/.test(query)
    || QUICK_QUESTIONS.slice(0, 3).includes(question)
    || hasGuideContext
  if (!isGuideQuestion) return { kind: 'refuse', data: refuseA }

  const asksAboutPhotos = /照片|相片|证件照/.test(query)
  const [status, answer] = answerText(query, hasGuideContext)
  return {
    kind: 'answer',
    data: {
      ...GUIDE,
      status,
      answer,
      sections: asksAboutPhotos ? [] : GUIDE.sections,
    },
  }
}
