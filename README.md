# Campus OS · 本地任务面板

个人任务/学业/竞赛的本地面板。数据全部存在**本地 SQLite** 单文件里，**不依赖 Notion、不需要网络**，一台机器（或平板同 WiFi）即可用。

## 数据在哪

一个 SQLite 文件 `data/campus.sqlite3`，共 6 张表（启动时自动建表，幂等）：

| 表 | 对应模块 | 字段 |
|---|---|---|
| `tasks` | 待办/任务 | title / board / status / priority / type / due / note |
| `competitions` | 竞赛追踪 | name / status / signup / match / note |
| `comp_points` | 竞赛时间点 | comp_id / name / stage / date |
| `timetable` | 每周课表 | course / day / start / end / place / note |
| `course_tasks` | 课程任务 | name / course / due / done / note |
| `exams` | 课程考核 | name / course / type / date / note |

> 旧版的「日程/周历」模块已随网页版一起废弃，不再单独建表。

## 结构

- `backend/` — FastAPI，全部读写本地 SQLite；`routers/` 下分 `tasks`（待办+统计+配置）、`study`（课表/课程任务/考核）、`competitions`（竞赛+时间点）、`reminders`（截止日期汇总）
- `frontend/` — Vue3 + Vite，构建产物 `frontend/dist`
- `data/` — `campus.sqlite3`（已 gitignore）
- `archive/` — 旧的「Notion 当后端」网页版快照，已停用，仅留档

## 启动

首次需装依赖：

```powershell
pip install -r requirements.txt
cd frontend; npm install; npm run build; cd ..
```

然后：

```powershell
.\start.ps1   # 或 python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

本机 `http://127.0.0.1:8000`；平板同 WiFi 访问启动脚本里打印的局域网地址。

## 从 Notion 迁移旧数据（可选，一次性）

`backend/migrate_from_notion.py` 会把旧 Notion 数据库里的数据导入本地 SQLite：

```powershell
python -m backend.migrate_from_notion            # 导入（目标表必须为空）
python -m backend.migrate_from_notion --force    # 清空后重新导入
```

需要 `.env` 里配置 `NOTION_TOKEN` + 各数据库 ID，且对应数据库已分享给该集成。当前 `.env` 里的旧数据库 ID 已失效（Notion 里已重组/删除），如需迁移请先在 Notion 里重新分享并更新 `.env`。
