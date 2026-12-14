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
  department: '珠海科技学院教务处',
  scope: '通用',
  version: 1,
  demo: true,
  updated: '2026-12-15',
  expires: '2027-12-15',
  status: '有效',
  notice: '演示环境信息；请先电话确认是否需要到场，具体受理方式以教务处答复为准。',
  contact: '珠海科技学院教务处：0756-7626222。若未接通，请联系所在学院教学办公室；联系方式见信息来源。',
  duration: '指引未注明固定办理时长；请电话确认出具时间和领取方式。',
  answers: {
    时长: '指引未注明固定办理时长；请致电教务处 0756-7626222 确认出具时间和领取方式。',
    到场要求: '请先致电教务处 0756-7626222，确认是否需要到场。',
    '美术设计与建筑学院咨询电话': '教学办 0756-7638565，学工办 0756-7638709（至善楼G410）。',
    '商学院咨询电话': '教学办 0756-7626115，学工办 0756-7626302（格物楼K414）。',
    '电子信息工程学院咨询电话': '教学办 0756-7629605，学工办 0756-7629018（敏学楼324）。',
    '计算机学院咨询电话': '教学办 0756-7626277，学工办 0756-7626278（图书馆行政区719）。',
    '旅游与公共管理学院咨询电话': '教学办 0756-7626367，学工办 0756-7626276（格物楼K313）。',
    '智能制造与航空学院咨询电话': '教学办 0756-7510615，学工办 0756-7510415（怀德楼103）。',
    '文学院咨询电话': '教学办 0756-7626352，学工办 0756-7626125（格物楼K307）。',
    '外国语学院咨询电话': '教学办 0756-7638516，学工办 0756-7638536（至善楼G310）。',
    '生命科学学院咨询电话': '教学办 0756-7626318，学工办 0756-7626397（敏学楼205）。',
    '金融与贸易学院咨询电话': '教学办 0756-7626090，学工办 0756-7626009（格物楼K406）。',
    '物流管理与工程学院咨询电话': '教学办 0756-7629385，学工办 0756-7626349（图书馆行政区729）。',
    '音乐舞蹈学院咨询电话': '教学办 0756-7638132，学工办 0756-7626096（雅韵楼201）。',
    '健康学院咨询电话': '教学办 0756-7626005，学工办 0756-7626012（正心楼KJ504）。',
    '体育科学学院咨询电话': '教学办 0756-7629052，学工办 0756-7629053（知味园三楼306）。',
    '大数据学院咨询电话': '教学办 0756-7626376，学工办 0756-7626961（图书馆行政区713）。',
    '创新创业学院咨询电话': '教学办 0756-7626205（图书馆行政706b）。',
    '继续教育学院咨询电话': '教学办 0756-7629056，学工办 0756-7680821（知行楼J204）。',
  },
  sections: [
    {
      title: '材料清单',
      content: {
        student_card: {
          name: '学号',
          quantity: '1 项',
          form: '按教务处要求提供',
          obtain: '本人提供',
          required: true,
        },
        student_name: {
          name: '姓名',
          quantity: '1 项',
          form: '按教务处要求提供',
          obtain: '本人提供',
          required: true,
        },
        college: {
          name: '所在学院',
          quantity: '1 项',
          form: '按教务处要求提供',
          obtain: '本人提供',
          required: true,
        },
        major: {
          name: '专业',
          quantity: '1 项',
          form: '按教务处要求提供',
          obtain: '本人提供',
          required: true,
        },
        identity_card: {
          name: '身份证',
          quantity: '1 项',
          form: '具体形式以教务处答复为准',
          obtain: '本人提供',
          required: true,
        },
      },
    },
    {
      title: '办理地点与时间',
      content: [
        '图书馆南区7楼209室（教务科）',
        '工作日（寒暑假除外）。请先致电教务处 0756-7626222，确认是否需要到场。',
      ],
    },
    {
      title: '办理流程',
      content: [
        '拨打教务处电话 0756-7626222，说明需要办理在读证明。',
        '询问能否电话登记申请，或请接听老师转接教务科。',
        '按老师要求提供个人信息，确认出具时间和领取方式。',
      ],
    },
    {
      title: '信息来源',
      content: {
        title: '珠海科技学院在读证明电话办理指引',
        clause: '全文',
        published: '2025-09-01',
        url: 'https://jx.zcst.edu.cn',
        quote: '在读证明办理\n珠海科技学院教务处 0756-7626222\n一、材料清单\n学号、姓名、所在学院、专业、身份证\n二、办理地点与时间\n地点：图书馆南区7楼209室(教务科)\n时间：工作日(寒暑假除外)\n提醒：请先致电教务处，确认是否需要到场。\n三、办理流程\n1. 拨打教务处电话 0756-7626222，说明需要办理在读证明。\n2. 询问能否电话登记申请，或请接听老师转接教务科。\n3. 按老师要求提供个人信息，确认出具时间和领取方式。\n四、信息来源与兜底\n文件：《珠海科技学院在读证明电话办理指引》\n官网：https://jx.zcst.edu.cn\n邮箱：jwc@zcst.edu.cn\n兜底：教务处未接通时，可联系所在学院教学办公室，电话见下方。\n具体受理方式以教务处答复为准。\n\n二级学院咨询电话：\n美术设计与建筑学院：教学办 0756-7638565，学工办 0756-7638709（至善楼G410）\n商学院：教学办 0756-7626115，学工办 0756-7626302（格物楼K414）\n电子信息工程学院：教学办 0756-7629605，学工办 0756-7629018（敏学楼324）\n计算机学院：教学办 0756-7626277，学工办 0756-7626278（图书馆行政区719）\n旅游与公共管理学院：教学办 0756-7626367，学工办 0756-7626276（格物楼K313）\n智能制造与航空学院：教学办 0756-7510615，学工办 0756-7510415（怀德楼103）\n文学院：教学办 0756-7626352，学工办 0756-7626125（格物楼K307）\n外国语学院：教学办 0756-7638516，学工办 0756-7638536（至善楼G310）\n生命科学学院：教学办 0756-7626318，学工办 0756-7626397（敏学楼205）\n金融与贸易学院：教学办 0756-7626090，学工办 0756-7626009（格物楼K406）\n物流管理与工程学院：教学办 0756-7629385，学工办 0756-7626349（图书馆行政区729）\n音乐舞蹈学院：教学办 0756-7638132，学工办 0756-7626096（雅韵楼201）\n健康学院：教学办 0756-7626005，学工办 0756-7626012（正心楼KJ504）\n体育科学学院：教学办 0756-7629052，学工办 0756-7629053（知味园三楼306）\n大数据学院：教学办 0756-7626376，学工办 0756-7626961（图书馆行政区713）\n创新创业学院：教学办 0756-7626205（图书馆行政706b）\n继续教育学院：教学办 0756-7629056，学工办 0756-7680821（知行楼J204）',
      },
      updated: '2026-12-15',
      contact: '珠海科技学院教务处：0756-7626222。若未接通，请联系所在学院教学办公室；联系方式见来源原文。',
      statement: '具体受理方式以教务处答复为准。',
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
      deadlineText: '办理前先电话确认',
      place: '教务处 0756-7626222；先确认是否需要到场',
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
    department: '珠海科技学院教务处',
    duration: '电话确认出具时间',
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

const aliases = ['在读证明', '在校证明', '开证明', '学籍证明', '在读证书', '在校生证明', '就读证明', '教务科']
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
            total: 1,
            results: [
              {
                id: GUIDE.id,
                guide_id: GUIDE.id,
                title: GUIDE.item,
                meta: '珠海科技学院教务处 · 请先电话确认办理方式',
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
              id: 'registrar-office',
              title: '珠海科技学院教务处',
              meta: '电话：0756-7626222',
            }],
          },
          {
            name: '地点',
            total: 1,
            results: [{
              id: 'enrollment-office',
              title: '图书馆南区7楼209室（教务科）',
              meta: '工作日（寒暑假除外）；先电话确认是否需要到场',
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
      ? '接上一条「在读证明」：指引未说明照片要求，请致电教务处 0756-7626222 确认（来源同上）。'
      : '指引未说明在读证明是否需要照片，请致电教务处 0756-7626222 确认。']
  }
  if (/多久|多长时间|几天|几分钟/.test(query)) {
    return ['有效', GUIDE.answers['时长']]
  }
  if (/收费|费用|多少钱/.test(query)) {
    return ['待核验', '指引未说明是否收费，请致电教务处 0756-7626222 确认。']
  }
  if (/预约|英文|翻译|盖章|公章|复印件|模板|电话/.test(query)) {
    return ['待核验', '指引未明确该项要求，请致电教务处 0756-7626222 确认。']
  }
  if (/周六|周末|工作日|几点|办公时间/.test(query)) {
    return ['有效', GUIDE.sections[1].content[1]]
  }
  if (/在哪|哪里|地点|窗口|几楼|去哪/.test(query)) {
    return ['有效', GUIDE.sections[1].content[0]]
  }
  if (/材料|带什么|需要什么|学生证/.test(query)) {
    return ['有效', '学号、姓名、所在学院、专业、身份证；具体提供方式按教务处老师要求。']
  }
  if (/流程|怎么开|怎么办|怎么弄/.test(query)) {
    return ['有效', GUIDE.sections[2].content.join('；')]
  }
  return ['待核验', '指引未核实该项要求，请致电教务处 0756-7626222 确认。']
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
