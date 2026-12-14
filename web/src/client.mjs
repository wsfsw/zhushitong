// 学生端请求模块。只依赖浏览器标准 API。
export function createClient(base = new URL('.', import.meta.url).origin, storage = globalThis.localStorage) {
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
  const failed = (status, error) => ({ok:false, status, data:null, error, offline:status===0})

  async function send(path, method, body, token) {
    const headers = {}
    if (token) headers['X-Session'] = token
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    try {
      const response = await fetch(base + path, {
        method, headers, body: JSON.stringify(body), cache:'no-store',
        signal: AbortSignal.timeout(path==='/ask' ? 16000 : 6000)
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
      history = []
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
    const result = await request('/ask','POST',{...params,text,history})
    if (result.ok && result.data.history) history = result.data.history.slice(-3)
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
  return {request, ask, checklist, resetConversation:()=>{history=[]},
          guide:(school='')=>request('/guides/enrollment?school='+encodeURIComponent(school))}
}
