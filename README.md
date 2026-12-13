# 珠事通后端

[接口接入清单（Word）](docs/珠事通-接口接入清单（PRD适配版）.docx) · [OpenAPI 规范](openapi.json)

当前版本提供 39 个接口和独立请求模块。首期用演示资料验证办事流程。学生端页面、正式通知维护、通用事项列表与活动详情仍待接入。

本期仅开放教务事项“在读证明办理”。演示数据均为虚构。服务使用 FastAPI、单进程 Node PGlite 和 pgvector。server.py 是新版入口。

## 本机运行

已验证 Python 3.14、Node.js 24。进入解压后的项目目录，在 PowerShell 运行以下命令。首次运行需先安装两组依赖。

```powershell
python -m pip install --target .deps -r requirements.txt
npm ci
python -X utf8 server.py
```

浏览器打开 http://127.0.0.1:8766/docs 使用 Swagger 调试。离线时可直接访问 /openapi.json 和业务接口。Swagger 界面需要外部静态资源。按 Ctrl+C 停止。单个数据目录只启动一个服务。

## 学生端联调

- GET /home 提供同源的活动、待办、通知、快捷问题和分类。日程可复用活动列表。
- GET /search?q=在 可查事项。GET /guide 返回四段指南及来源。多学院时传 school 选择适用范围。
- POST /ask 发送 {"text":"在读证明怎么开"}。把响应的 history 原样附到下一次请求，例如 {"text":"那要带照片吗","history":[{"scope":"通用","version":1,"item":"在读证明办理"}]}。客户端保留至多三轮事项信息。材料追问可附 material 字段，值为材料键。
- POST /changes 发送 {"version":1,"scope":"通用","done":["student_card"]}。学院专用版本另传 school。材料键跨版本保持稳定，修改材料要求会提示重新确认。
- GET /health 显示模式、可用模型开关和置信度阈值。名称、别名和关键词命中后归一为事项名称，字组余弦分数用于事项分流。阈值 0.65 与 0.85 通过 ZST_MIN_SCORE 和 ZST_ANSWER_SCORE 配置。条款按关键词与字组向量两路排名融合，最多返回五个相关字段。分数反映名称匹配程度。

## 维护知识库

默认 ZST_DEMO=1，在空 demo-db 初始化一份 example.json，示例日期取首次启动日。更新已有数据使用管理接口。正式数据使用独立 campus-db，首次启动为空。维护凭据从服务进程环境变量 ZST_ADMIN_TOKEN 读取，至少 24 字符，缺失时所有管理接口关闭。保管好令牌，管理接口仅供本机维护。切换模式前先停止服务。

```powershell
$env:ZST_DEMO = '0'
$env:ZST_ADMIN_TOKEN = python -c "import secrets;print(secrets.token_hex(32))"
Start-Process -FilePath python -ArgumentList '-X','utf8','server.py' -WindowStyle Hidden -PassThru
```

在启动服务的同一 PowerShell 会话中可以先设置令牌并执行以下脚本，将人工核对过的材料转换为接口请求体。也可从本机密钥管理器向服务和维护终端注入同一令牌。请先把 example.json 复制到 private/guide.json，替换全部示例字段并设 demo 为 false。source.quote 应逐字保留原文，source.url 填校方原文链接。answers 仅录入原文明确支持的专项答复。日期格式为 YYYY-MM-DD，可选 effective、expires、deadline。默认按最近更新时间加 12 个月计算，遇更早截止日期提前失效。

```powershell
$headers = @{Authorization="Bearer $env:ZST_ADMIN_TOKEN"}
$guide = Get-Content -Raw -Encoding utf8 private/guide.json | ConvertFrom-Json
$draft = @{scope='通用';base=0;confirmed=$false;guide=$guide}
$api = 'http://127.0.0.1:8766/admin'
$body = [Text.Encoding]::UTF8.GetBytes(($draft | ConvertTo-Json -Depth 20))
Invoke-RestMethod "$api/preview" -Headers $headers -Method Post -ContentType 'application/json' -Body $body
```

核对差异和原始条款后发布。首次使用 base=0，之后通过 GET /admin/history?scope=通用 读取当前 revision 作为 base。GET /admin/guide 可读取指定 scope、version 的结构化内容。

```powershell
$draft.confirmed = $true
$body = [Text.Encoding]::UTF8.GetBytes(($draft | ConvertTo-Json -Depth 20))
Invoke-RestMethod "$api/publish" -Headers $headers -Method Post -ContentType 'application/json' -Body $body
```

POST /admin/rollback/{version} 重新发布仍有效的历史版本。POST /admin/withdraw 撤销指定范围内当前及全部历史版本，该范围会停止答复，适合整份指南废止。两者请求体均为 {"scope":"通用","base":2,"confirmed":true}，请根据实际版本修改。普通更新用 publish。发布以结构化内容摘要去重，版本冲突返回 409。

## DeepSeek 联调

默认走模板。服务进程中设置 ZST_LLM=1、DEEPSEEK_MODEL 为账户可调用的模型标识、DEEPSEEK_API_KEY 为密钥，再重启服务。DEEPSEEK_BASE_URL 默认 https://api.deepseek.com，程序追加 /chat/completions。密钥仅通过运行环境注入。模型收到归一化意图与限定字段，返回 JSON 后校验来源、学院、版本和字段值。正文四段由本地记录构建。正式启用前使用真实指南抽查至少 10 条。

## 验证

运行 python -X utf8 test_backend.py。测试使用临时数据库和本机模拟模型，覆盖正式空库、20 条口语问法、10 条越界问题、追问、生成审核、并发更新、回退与撤销持久化。本机 50 次串行搜索“在”的 P95 约 3.0 毫秒。演示样题与词表有重合，真实命中率待独立样本检验。

当前入库流程接受维护人核对后的结构化 JSON。扫描件 OCR、自动核对来源、多文件冲突裁决、BGE-M3 语义检索、独立 PostgreSQL 部署及真实 DeepSeek 调用待后续验证或开发。

## 原型接口补充
GET /notices 与 GET /notices/{notice_id} 提供通知摘要与正文。GET /services 和 GET /services/hot 提供分类及首期推荐事项。GET /guides/enrollment 获取指南，GET /sources/enrollment 用 school、scope、version 核对同版来源。首页 quick_actions 可直接作为 POST /ask 的请求体，连续追问时附带最近响应中的 history，拒答也会返回该字段。演示通知仅在演示模式出现。


## 新增的 21 个接口

运行 python -X utf8 test_features.py 以独立内存库复测。openapi.json 共 39 个方法与路径组合。使用 python -X utf8 server.py 默认端口 8766。不要让多个进程同时使用同一个数据库目录。

### 管理端
启动前设置 ZST_ADMIN_TOKEN（至少 24 字符），在 Swagger 的 Authorize 中输入对应令牌。
1. POST /admin/documents/upload 上传 file 表单文件，支持不超过 5 MB 的文本 PDF、DOCX、UTF-8 TXT。按 SHA-256 去重。GET /admin/documents 分页列出原件。
2. POST /admin/documents/{id}/parse 同步解析。GET /admin/documents/{id}/status 返回状态、文本或错误。限 150 页 PDF、十万字符。扫描件需先转文字。
3. POST /admin/documents/{id}/index 传 {"confirmed":true,"text":"人工核对后的完整文本"}，将分段和字组向量存为候选索引。学生问答仅使用人工整理且经 /admin/publish 发布的结构化指南。DELETE /admin/documents/{id} 永久删除原件和候选索引，已发布指南另行撤销。
4. GET /admin/logs 显示最近 200 条维护操作。GET /admin/statistics 可选 start 和 end 日期，按北京时间汇总问答状态。GET /admin/unanswered 返回未命中意图分类。POST /feedback 传 {"message":"窗口位置有变化"}，GET /admin/feedback 查看反馈，避免提交个人信息。GET /admin/model/status 在配置密钥时请求模型目录并测量耗时。

### 匿名会话
首次 GET /profile 取得 session，客户端保管该随机凭据。以后使用 X-Session 请求头。丢失凭据后无法恢复旧数据。GET /profile 带凭据返回匿名标识。
- POST /todos 传 {"title":"核对材料","deadline":"2027-01-01"}，GET /todos 按截止日期查看，PATCH /todos/{id} 传 {"done":true} 或 deadline。
- POST /favorites 传 {"guide_id":"enrollment"}，GET /favorites 查看，DELETE /favorites/{id} 取消。
- POST /ask 带 X-Session 时保存已命中指南的主题、摘要及版本，GET /history 查看，DELETE /history 清空。省略会话时仅统计分类与状态。个人列表支持 offset 和 limit。


## PRD 接口适配
运行 python -X utf8 test_adapter.py 可在独立内存库中测试请求模块。开发服务默认允许 localhost 和 127.0.0.1 的 5173、4173 端口。其他来源用 ZST_ORIGINS 设置，以逗号分隔。模块随服务通过 /client.mjs 提供，也可将其放进前端项目。

```js
import {createClient} from './client.mjs'
const api = createClient('http://127.0.0.1:8766')
const home = await api.request('/home')
const search = await api.request('/search?q=' + encodeURIComponent('在'))
const id = search.data?.groups[0]?.results[0]?.guide_id
if (id === 'enrollment') {
  const guide = await api.guide()
  if (guide.data?.status === '有效') {
    const checked = await api.checklist(guide.data, ['student_card'])
    const answer = await api.ask('要带照片吗', {guide_id:id})
  }
}
```

运行 server.py 时按实际端口调整地址。模块返回 ok、status、data、error、offline，业务状态见 data.status。一个页面共用同一客户端。新对话调用 resetConversation()。匿名会话和材料键保存在当前浏览器。api.checklist(guide.data) 读取已选材料并联网核对版本。api.guide() 网络失败时可使用 24 小时内同一学校的有效指南缓存，离线状态须显示 notice。首次加载、页面资源和问答仍需网络。首页与日程使用相同会话，pending_count 为未完成总数，todo_count 为全部记录数，默认返回 50 条，后续用 /todos?offset=50 翻页。
