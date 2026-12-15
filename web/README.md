# 珠事通学生端演示

先在仓库根目录按 README 配置依赖并运行 python -X utf8 server.py。匿名会话的待办保存在后端，个人中心暂未开放。活动与通知仅在演示模式提供样例。

## 本地开发

```powershell
npm ci
npm run dev
```

## 生产构建

```powershell
npm run build
npm run preview
```
开发和预览通过 /api 连接 FastAPI。部署 dist 时需为 /api 配置反向代理并去掉该前缀，或在构建时设置 VITE_API_BASE_URL 并配置后端允许的来源。
