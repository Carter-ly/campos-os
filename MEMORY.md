# campus-os · 记忆

> 本目录记忆入口。上级：`../AGENTS.md`。最后更新：2026-11-22

## 1. 这个目录是什么

个人任务 / 学业 / 竞赛的**本地面板**。设计原则：数据全部存本地 SQLite 单文件 `data/campus.sqlite3`，不依赖 Notion、不需要联网，一台机器或同 WiFi 平板即可用。

## 2. 架构

- `backend/` — FastAPI，读写 SQLite；`routers/` 分四块：`tasks`（待办+统计+配置）、`study`（课表/课程任务/考核）、`competitions`（竞赛+时间点）、`reminders`（截止日期汇总）
- `frontend/` — Vue3 + Vite，构建产物在 `frontend/dist`
- `data/` — `campus.sqlite3`（已 gitignore）
- `archive/` — 旧「Notion 当后端」网页版快照，**已停用，仅留档**
- `start.ps1` — 启动脚本；首次需 `pip install -r requirements.txt` 与 `npm install && npm run build`

## 3. 数据模型（6 张表，启动时幂等建表）

`tasks` 待办 · `competitions` 竞赛 · `comp_points` 竞赛时间点 · `timetable` 课表 · `course_tasks` 课程任务 · `exams` 课程考核

> 旧版「日程/周历」模块随网页版一起废弃，不再建表。

## 4. 决策与结论

- 单文件 SQLite 是刻意选择：离线、可拷贝、无外部依赖，不要改回云端后端。
- `archive/` 保留但不维护，改动前先确认不是历史快照。

## 5. 待办

- [ ] 待补充：当前功能完成度、已知 bug、下一步模块

## 6. 变更日志

- 2026-11-22 · 建立记忆文件，记录架构与数据模型。
