# 本地 AI 学习系统

一个本地 Web 应用，用来把 AI 学习路线、课程、开源资源、社区信息和实战任务组织到一起。v3 的核心是“每日学习台”：每天只推进一个知识点、一个可交付任务和少量高价值资源，避免被长讲义和信息流淹没。

## v3 使用流程

1. 打开 `每日学习台`，确认今天唯一的学习焦点。
2. 阅读 3 分钟短讲义，只抓核心结论、术语和最小例子。
3. 启动或完成一个任务，用交付物验证理解。
4. 只打开两个精选资源，最多处理三条情报，并查看「玩法雷达」里的 AI 工作流和 token 效率技巧。

独立“进度”页面已从前端移除；任务状态是主要学习反馈。

## 运行

后端:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

前端:

```powershell
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`。

## 常用命令

手动抓取全部信息源（linux.do、论文/代码/模型、玩法雷达）:

```powershell
python -m backend.app.cli collect
```

只抓取玩法雷达:

```powershell
Invoke-RestMethod -Method Post "http://127.0.0.1:8001/api/collect?source=playbook"
```

批量归类新条目:

```powershell
python -m backend.app.cli classify-items --limit 50
```

批量生成待处理导读:

```powershell
python -m backend.app.cli generate-digests --limit 5 --concurrency 1
```

重新导入学习路线和资源种子:

```powershell
python -m backend.app.cli seed-resources
```

运行后端测试:

```powershell
python -m unittest discover -s backend/tests
```

构建前端:

```powershell
npm run build
```

## 配置

复制 `.env.example` 为 `.env` 后可设置。后端会自动读取项目根目录的 `.env`，系统环境变量优先级更高。

- `RADAR_DB_PATH`: SQLite 数据库路径，默认 `data/radar.sqlite`
- `RADAR_TIMEZONE`: 每日任务时区，默认 `Asia/Shanghai`
- `RADAR_DAILY_TIME`: 每日抓取时间，默认 `09:00`
- `RADAR_COLLECT_ON_STARTUP`: 启动后是否自动抓取一次，默认关闭
- `LINUX_DO_FEEDS`: `linux.do` RSS 源，默认 `latest.rss` 和 `top.rss`
- `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`: OpenAI 兼容接口，用于把信息自动转成学习动作卡。未配置时仍可用规则分类。
