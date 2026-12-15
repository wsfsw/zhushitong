import assert from 'node:assert/strict'
import {createClient} from './client.mjs'
const base=process.argv[2]
const store=new Map()
const storage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)}
const client=createClient(base,storage)
const get=async path=>(await client.request(path)).data
const headers={Origin:'http://localhost:5173','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'x-session,content-type'}
const preflight=await fetch(base+'/ask',{method:'OPTIONS',headers})
assert.equal(preflight.headers.get('access-control-allow-origin'),headers.Origin)
assert.equal((await fetch(base+'/ask',{method:'OPTIONS',headers:{...headers,Origin:'https://example.com'}})).status,400)
const home=await get('/home')
const match=(await get('/search?q=在')).groups[0].results[0]
assert.equal(home.todos[0].guide_id,match.id)
assert.equal((await get('/guides/'+match.id)).id,match.id)
assert.deepEqual(home.todos,await get('/todos'))
const created=await client.request('/todos','POST',{title:'联调',deadline:'2027-01-01'})
assert.equal((await get('/home')).pending_count,4)
assert.ok((await client.request('/todos/'+created.data.id,'PATCH',{done:true})).ok)
assert.equal((await get('/home')).pending_count,3)
assert.deepEqual((await get('/home')).todos,await get('/todos'))
for(let i=0;i<47;i++) assert.ok((await client.request('/todos','POST',{title:'分页'+i,deadline:'2028-01-01'})).ok)
const paged=await get('/home')
assert.equal(paged.todo_count,51)
assert.equal(paged.pending_count,50)
assert.equal((await get('/todos?offset=50')).length,1)
const guide=(await client.guide()).data
assert.equal((await client.checklist(guide,['student_card'])).data.materials.student_card,'已准备')
const again=createClient(base,storage)
assert.equal((await again.checklist(guide)).data.materials.student_card,'已准备')
assert.equal((await client.ask('在读证明怎么开')).data.status,'有效')
assert.equal((await client.ask('查绩点')).data.status,'拒答')
assert.equal((await client.ask('那要带照片吗')).data.status,'待核验')
client.resetConversation()
assert.equal((await client.ask('我想学 Python，什么是列表？')).data.course_hint,'Python')
await client.ask('举一个简单的例子。')
assert.match((await client.ask('我们学校有这门课吗？')).data.reply,/Python/)
client.resetConversation()
assert.doesNotMatch((await client.ask('我们学校有这门课吗？')).data.reply,/Python/)
assert.equal((await client.request('/notices/unknown')).status,404)
globalThis.fetch=async()=>{throw Error('offline')}
const cached=await again.guide()
assert.ok(cached.offline && cached.data.status==='待核验')
assert.equal((await again.guide('其他学院')).ok,false)
console.log('CORS, navigation, todo sync, checklist, follow-up, error and offline checks passed')

let submitted
globalThis.fetch=async (_,options)=>{
  submitted=JSON.parse(options.body)
  return Response.json({status:'通用回答',reply:'测试回答',history:[]})
}
again.resetConversation()
for(let i=0;i<35;i++) await again.ask('问题'+i)
assert.equal(submitted.conversation.length,30)
assert.equal(submitted.conversation[0].question,'问题4')
again.resetConversation()
await again.ask('新话题')
assert.deepEqual(submitted.conversation,[])
