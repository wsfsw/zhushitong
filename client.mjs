// 学生端请求模块。只依赖浏览器标准 API。
export function createClient(base = globalThis.location?.origin || '', storage = globalThis.localStorage) {
  const prefix = 'zst:' + base + ':'
  const memory = new Map()
  const read = key => {
    if (memory.has(key)) return memory.get(key)
    try { return JSON.parse(storage.getItem(prefix + key)) }
    catch { return memory.get(key) }
  }
  function save(key, value) {
    try { storage.setItem(prefix + key, JSON.stringify(value)); memory.delete(key) }
    catch { memory.set(key, value) }
  }
  let session = read('session')
  let opening
  let history = []
  let conversation = []
  let generation = 0
  function resetConversation() {
    generation++
    history = []
    conversation = []
  }
  const failed = (status, error) => ({ok:false, status, data:null, error, offline:status===0})

  async function send(path, method, body, token) {
    const headers = {}
    if (token) headers['X-Session'] = token
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    try {
      const response = await fetch(base + path, {
        method, headers, body: JSON.stringify(body), cache:'no-store',
        signal: AbortSignal.timeout(path==='/ask' ? 55000 : 6000)
      })
      const data = await response.json()
      if (!response.ok) return failed(response.status, data.detail || '请求失败')
      return {ok:true,status:response.status,data,error:null,offline:false}
    } catch {
      return failed(0,'连接失败，请检查网络')
    }
  }

  async function open() {
    if (!opening) {
      opening = send('/profile','GET').then(result => {
        if (result.ok) {
          session = result.data.session
          save('session',session)
        }
        return result
      }).finally(() => { opening = null })
    }
    return opening
  }

  async function request(path, method='GET', body) {
    if (!/^\/(?!\/)/.test(path)) return failed(400,'接口路径无效')
    const cacheable = method==='GET' && /^\/guides\/enrollment(?:\?|$)/.test(path)
    if (!session && !cacheable) {
      const profile = await open()
      if (!profile.ok) return profile
    }
    const result = await send(path,method,body,session)
    if (result.status===401 && session) {
      session = null
      resetConversation()
      save('session',null)
    }
    if (cacheable) {
      if (result.ok || result.status===404) {
        save(path,result.data?.status==='有效' ? {data:result.data,saved:Date.now()} : null)
      } else if (result.offline) {
        const cached = read(path)
        if (cached && Date.now()-cached.saved < 86400000) {
          const data = {...cached.data,status:'待核验',notice:'离线缓存，仅供参考。请联网核对后再前往。'}
          return {ok:true,status:0,data,error:null,offline:true,saved:cached.saved}
        }
      }
    }
    return result
  }

  async function ask(text, params={}) {
    const current = generation
    const result = await request('/ask','POST',{...params,text,history,conversation})
    if (result.ok && current === generation) {
      const data = result.data
      if (data.history) history = data.history.slice(-30)
      // During a model outage keep only the recognized course, not the failed request.
      const question = data.status === '暂不可用' ? data.course_hint : text
      if (data.reply && question && data.status !== '拒答') {
        conversation.push({question, response:data.reply.slice(0,12000)})
        let size = conversation.reduce((n,t) => n + t.question.length + t.response.length, 0)
        while (conversation.length > 30 || size > 32000) {
          const t = conversation.shift()
          size -= t.question.length + t.response.length
        }
      }
    }
    return result
  }

  function checklistKey(guide) {
    return ['materials',session,guide.id,guide.scope].join(':')
  }
  async function checklist(guide,done) {
    if (!session) {
      const profile = await open()
      if (!profile.ok) return profile
    }
    const key = checklistKey(guide)
    if (done !== undefined) save(key,{version:guide.version,done:[...new Set(done)]})
    const saved = read(key) || {version:guide.version,done:[]}
    return request('/changes','POST',{...saved,scope:guide.scope,school:guide.scope})
  }
  return {request, ask, checklist, resetConversation,
          guide:(school='')=>request('/guides/enrollment?school='+encodeURIComponent(school))}
}
