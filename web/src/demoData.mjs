const today = new Date()

function dateOffset(days) {
  const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days)
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-')
}

function greetingFor(hour) {
  if (hour < 5 || hour >= 23) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 13) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
}

export const QUICK_QUESTIONS = [
  '在读证明怎么开',
  '要带照片吗',
  '多久能拿到',
  '图书馆周六开门吗',
]

export const CATEGORIES = [
  { name: '教务', description: '证明办理与学籍事务', enabled: true, guide_id: 'enrollment' },
  { name: '学工', description: '奖助学金与请假', enabled: false },
  { name: '后勤', description: '宿舍与报修', enabled: false },
  { name: '图书馆', description: '图书借阅与续借', enabled: false },
  { name: '财务与一卡通', description: '缴费与校园卡', enabled: false },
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
    id: 'proof',
    title: '在读证明办理提示',
    category: '教务',
    department: '模拟校务中心',
    date: '2026-12-14',
    body: '请在教务分类中打开在读证明办理指南，出发前核对材料及窗口时间。',
    attachments: [],
    url: null,
    guide_id: 'enrollment',
    demo: true,
    withdrawn: false,
  },
  {
    id: 'venue',
    title: '活动场地调整',
    category: '活动',
    department: '模拟校务中心',
    date: '2026-12-14',
    body: '读书会场地调整至示例活动中心，请在日程中查看活动时间。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
  {
    id: 'library',
    title: '图书馆开放安排',
    category: '图书馆',
    department: '模拟校务中心',
    date: '2026-12-14',
    body: '请在到馆前查阅图书馆发布的开放时间公告。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
  {
    id: 'courses',
    title: '选课时间提醒',
    category: '教务',
    department: '模拟校务中心',
    date: '2026-12-14',
    body: '请登录教务系统查看个人选课批次与时间。',
    attachments: [],
    url: null,
    demo: true,
    withdrawn: false,
  },
]

export const HOME = {
  demo: true,
  greeting: `${greetingFor(today.getHours())}，陈同学`,
  weather: '多云 22°',
  activities: [
    { id: 'activity-9', title: '读书会', time: '09:00', place: '示例活动中心' },
    { id: 'activity-11', title: '生涯讲座', time: '11:00', place: '示例活动中心' },
    { id: 'activity-14', title: '社团交流', time: '14:00', place: '示例活动中心' },
    { id: 'activity-16', title: '志愿培训', time: '16:00', place: '示例活动中心' },
    { id: 'activity-19', title: '校园音乐会', time: '19:00', place: '示例活动中心' },
  ],
  todos: [
    { id: 'demo-1', title: '在读证明办理', deadline: dateOffset(1), done: false, guide_id: 'enrollment', urgent: true },
    { id: 'demo-2', title: '确认选课', deadline: dateOffset(2), done: false, urgent: true },
    { id: 'demo-4', title: '归还图书', deadline: dateOffset(4), done: false, urgent: false },
  ],
  notices: NOTICES,
  pending_count: 3,
  todo_count: 3,
  activity_count: 5,
  quick: QUICK_QUESTIONS,
}

export const HOT_ITEMS = [
  {
    id: 'enrollment',
    name: GUIDE.item,
    department: GUIDE.department,
    duration: GUIDE.duration,
    demo: true,
  },
]

const aliases = ['在读证明', '在校证明', '开证明', '学籍证明', '在读证', '在校生证明', '就读证明', '学籍科']
const suggestions = ['在读证明', '开证明', '在校证明', '学籍证明']

export function searchLocal(query) {
  const value = query.trim()
  if (!value) return null
  const matched = aliases.some(alias => alias.includes(value) || value.includes(alias))
    || value === '在'
  return {
    groups: matched
      ? [{
          name: '事项',
          total: 1,
          results: [{
            id: GUIDE.id,
            guide_id: GUIDE.id,
            title: GUIDE.item,
            scope: GUIDE.scope,
            version: GUIDE.version,
          }],
        }]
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

function answerText(query) {
  if (/照片|相片|证件照/.test(query)) {
    return ['待核验', '演示指南未说明是否需要照片，请向主管窗口确认。']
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

  const [status, answer] = answerText(query)
  return {
    kind: 'answer',
    data: {
      ...GUIDE,
      status,
      answer,
      sections: GUIDE.sections,
    },
  }
}
