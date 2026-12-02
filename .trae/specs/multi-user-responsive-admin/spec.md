# 多用户响应式 + 后台管理 - 产品需求文档

## Overview
- **Summary**: 为 Campus OS 增加用户登录注册体系与数据隔离，按屏幕宽度自适应手机/平板/桌面三套布局，并为独立管理员账号提供后台使用情况统计面板。
- **Purpose**: 系统已通过 Tailscale Funnel 暴露到公网，需要登录保护与数据隐私；同时为多设备（手机/平板/电脑）使用提供适配界面，并让管理员能看到全局使用情况。
- **Target Users**: 管理员（看统计、可使用功能）、注册用户（使用自己的数据）、未登录访客（只能看到登录/注册页）。

## Goals
- 增加注册/登录/登出，所有数据按用户隔离，保证隐私。
- 独立管理员账号可进入后台，查看登录统计、在线情况、各模块访问量。
- 一套前端代码在手机、平板、桌面自动呈现不同布局。
- 现有数据不丢失，迁移到指定用户。
- 不破坏现有功能与 APK 使用。

## Non-Goals
- 不做社交、协作、数据共享。
- 不做付费/订阅。
- 不做细粒度权限角色（仅 admin / 普通用户两类）。
- 不做数据导出/备份 UI（本期）。
- 不重写为多页应用或引入 UI 框架。

## Background & Context
- 现状：单页 Vue（无 vue-router）+ FastAPI + SQLite，同源部署（后端 serve 前端 dist），无任何认证，所有数据全局共享。
- 数据表：tasks / competitions / comp_points / courses / timetable / course_tasks / exams / schedule / todos / projects / project_items，均无 user_id。
- 公网地址：https://server.tail121bf1.ts.net/（Tailscale Funnel）。APK 为 WebView 容器，已指向该 HTTPS 地址，WebView 默认携带 cookie。
- 依赖：requirements.txt 仅有 fastapi / uvicorn / pydantic / requests；前端仅 vue + vite。
- 已确认决策（来自用户）：三端 = 响应式自动适配；账号 = 独立管理员账号 + 开放注册普通账号 + 数据隐私；统计 = 登录与在线统计、各模块访问量。

## Functional Requirements

- **FR-1 响应式布局**: 一套前端代码，按视口宽度切换三套布局：手机（<768px，底部导航，单列）、平板（768–1023px，紧凑可折叠侧边栏）、桌面（≥1024px，完整侧边栏 + 多列）。
- **FR-2 开放注册**: 访客可通过注册页创建普通用户账号（用户名 + 密码），用户名全局唯一，密码需哈希存储。
- **FR-3 登录与登出**: 用户名密码登录成功后建立会话；登出销毁会话。未登录访问受保护页面跳转到登录页。
- **FR-4 数据隔离**: 所有业务数据（11 张表）关联 user_id，用户只能读写自己的数据；跨用户访问返回 404（而非泄露存在性）。
- **FR-5 现有数据迁移**: 首次启用多用户时，将现有所有数据归属到管理员账号，不丢失、不重复。
- **FR-6 独立管理员账号**: 存在且仅存在一个管理员账号（is_admin），启动时由环境变量或默认值创建；管理员可使用全部功能并能进入后台管理面板。
- **FR-7 访问量采集**: 前端切换板块/页面时上报访问事件（user_id、模块名、设备类型、时间戳），后端落库。
- **FR-8 后台-登录统计**: 管理员可看到每个用户的登录次数、最近登录时间。
- **FR-9 后台-在线统计**: 管理员可看到当前在线会话数及列表（最近 N 分钟内有活动）。
- **FR-10 后台-模块访问量**: 管理员可看到各模块（学业/竞赛/实习/科研/考证/事务/留学/首页/全部任务）的访问次数，支持按日/周/月筛选。
- **FR-11 管理员隐私保护**: 后台只呈现聚合数字与用户名维度统计，不返回、不展示任何用户的具体任务/日程内容。
- **FR-12 鉴权拦截**: 未登录调用受保护 API 返回 401；admin 专属接口对非 admin 返回 403；前端据此跳转登录。
- **FR-13 登录态保持**: 同源 session cookie（HttpOnly），浏览器与 APK WebView 均自动携带，刷新/重开应用保持登录，直到登出或会话过期。
- **FR-14 个人统计**: 普通用户可查看自己的登录次数、最近登录时间与自己的模块访问量（仅本人数据，不含他人）。

## Non-Functional Requirements
- **NFR-1 依赖克制**: 密码哈希用 Python 标准库 `hashlib.scrypt`，不新增第三方密码库；会话用 Starlette 内置 `SessionMiddleware`（FastAPI 已含），不引入新依赖。
- **NFR-2 安全性**: cookie 设 HttpOnly；公网 HTTPS 下设 Secure；密码错误与用户不存在返回相同提示，不泄露账号存在性。
- **NFR-3 不回归**: 现有功能（任务、项目、学业、竞赛、日程、todo、提醒）在登录后行为不变；服务器上现有数据迁移后数量不变。
- **NFR-4 性能**: 访问统计写入不阻塞主流程（轻量同步写即可，SQLite 本地足够）。
- **NFR-5 可部署**: 改动能通过现有 `deploy.sh` 部署到服务器；APK 无需重新签名即可保持登录（cookie 同源）。

## Constraints
- **Technical**: 前端为单组件 App.vue 无路由；后端 SQLite 单文件；前后端同源（后端 serve dist）。不能引入跨域复杂性。
- **Business**: 公网已开放，必须在本期加上登录，否则任何拿到链接的人都能读写数据。
- **Dependencies**: 服务器 systemd 服务由 sudo 管理；部署需用户执行 sudo（无 sudo 密码时由用户手动跑部署脚本）。

## Assumptions
- 会话过期时间：7 天（可配置），期间有活动自动续期。
- 在线判定窗口：最近 5 分钟有 API 活动视为在线。
- 现有数据归属：已确认，迁移到管理员账号（用户决策）。
- 管理员账号默认凭据：用户名 `admin`；密码首次启动随机生成并打印到服务器日志（用户决策，不用环境变量）。本期不做修改密码 UI（用户决策）。
- 模块访问量由前端在 section 切换时调用 `/api/track` 上报，后端不依赖 URL 推断。
- 个人统计：普通用户可见自己的登录次数、最近登录、模块访问量（用户决策）；接口 GET /api/stats/me。

## Acceptance Criteria

### AC-1: 手机布局
- **Type**: `rule`
- **Given**: 以宽度 <768px 的浏览器或设备打开应用
- **When**: 登录后浏览各板块
- **Then**: 显示底部导航栏，内容单列排列，无横向滚动
- **Pass Condition**: 在 375px 宽度下页面无水平滚动条，底部 Tab 可切换板块
- **Evidence**: 浏览器开发者工具设备模拟 375px 截图/检查

### AC-2: 平板布局
- **Type**: `rule`
- **Given**: 以 768–1023px 宽度打开
- **When**: 浏览各板块
- **Then**: 侧边栏紧凑显示（图标+短文案或可折叠），内容区适配
- **Pass Condition**: 820px 宽度下布局不溢出、可用
- **Evidence**: 设备模拟 820px 检查

### AC-3: 桌面布局
- **Type**: `rule`
- **Given**: 以 ≥1024px 宽度打开
- **When**: 浏览各板块
- **Then**: 显示完整左侧侧边栏 + 内容区，与当前桌面体验一致
- **Pass Condition**: 1440px 下与改造前桌面布局基本一致
- **Evidence**: 1440px 截图对比

### AC-4: 注册与登录
- **Type**: `rule`
- **Given**: 未登录状态
- **When**: 注册新账号并用其登录
- **Then**: 注册成功后可登录，进入应用；重复用户名注册被拒
- **Pass Condition**: 注册接口返回成功、登录返回会话 cookie、重复注册返回 409
- **Evidence**: curl 注册/登录请求与响应

### AC-5: 数据隔离
- **Type**: `rule`
- **Given**: 用户 A 和用户 B 各自登录
- **When**: A 创建一条任务，B 查询任务列表
- **Then**: B 看不到 A 的任务；B 通过 id 直接访问 A 的任务返回 404
- **Pass Condition**: B 的列表不含 A 数据；GET /api/tasks/{A_id} 以 B 身份返回 404
- **Evidence**: 两账号分别 curl 验证

### AC-6: 现有数据迁移
- **Type**: `rule`
- **Given**: 服务器现有数据库含历史任务/项目等
- **When**: 部署新版本并启动
- **Then**: 历史数据全部归属管理员账号，数量与迁移前一致，无重复
- **Pass Condition**: 迁移前后各表行数相同，admin 登录可见全部历史数据
- **Evidence**: 迁移前后 SELECT COUNT(*) 对比

### AC-7: 未登录拦截
- **Type**: `rule`
- **Given**: 未登录
- **When**: 直接调用 /api/tasks 或访问应用根路径
- **Then**: API 返回 401；前端显示登录页而非应用内容
- **Pass Condition**: 未带 cookie 的 /api/tasks 返回 401
- **Evidence**: curl 无 cookie 请求验证

### AC-8: 管理员后台入口
- **Type**: `rule`
- **Given**: 管理员已登录
- **When**: 查看界面
- **Then**: 可见「后台管理」入口；普通用户登录后看不到该入口
- **Pass Condition**: admin 登录后 /api/auth/me 返回 is_admin=true；普通用户返回 false
- **Evidence**: 两账号 /api/auth/me 响应对比

### AC-9: 登录统计
- **Type**: `rule`
- **Given**: 若干用户登录过
- **When**: 管理员打开后台
- **Then**: 显示每个用户的登录次数与最近登录时间
- **Pass Condition**: /api/admin/stats 返回含 per-user 登录次数与 last_login 的数据
- **Evidence**: curl /api/admin/stats 响应

### AC-10: 在线统计
- **Type**: `rule`
- **Given**: 有用户最近 5 分钟内活动
- **When**: 管理员查看后台在线统计
- **Then**: 显示当前在线会话数及对应用户
- **Pass Condition**: /api/admin/stats.online 返回在线列表
- **Evidence**: curl 验证

### AC-11: 模块访问量
- **Type**: `rule`
- **Given**: 用户在前端切换过多个板块
- **When**: 管理员选择「日」维度查看访问量
- **Then**: 各模块访问次数正确累加，可切换日/周/月
- **Pass Condition**: /api/admin/stats 按 range 返回各模块计数，与上报事件数一致
- **Evidence**: 上报 N 次后统计等于 N

### AC-12: 管理员隐私
- **Type**: `rule`
- **Given**: 其他用户有具体任务内容
- **When**: 管理员查看后台
- **Then**: 后台不出现任何用户的具体任务标题/备注，仅有聚合数字
- **Pass Condition**: 后台所有接口响应中不含具体业务数据内容字段
- **Evidence**: 审查 /api/admin/* 响应字段

### AC-13: 登录态保持
- **Type**: `rule`
- **Given**: 用户在浏览器或 APK 中登录
- **When**: 刷新页面或重开应用
- **Then**: 仍保持登录，无需重新输入
- **Pass Condition**: 刷新后 /api/auth/me 仍返回当前用户
- **Evidence**: 浏览器刷新 + APK 重开验证

### AC-14: 响应式质量
- **Type**: `rubric`
- **Dimension**: 三端布局的可用性与美观度
- **Scale**: 1-5
- **Anchors**: 1 = 布局错位/溢出严重，无法使用；3 = 可用但元素拥挤或留白明显；5 = 三端布局舒适、导航清晰、无溢出
- **Pass Threshold**: >= 4
- **Evidence**: 375/820/1440 三宽度人工检查

### AC-15: 现有功能不回归
- **Type**: `rubric`
- **Dimension**: 改造后现有功能完整性
- **Scale**: 1-5
- **Anchors**: 1 = 多个核心功能损坏；3 = 个别边缘问题；5 = 任务/项目/学业/竞赛/日程/todo 全部正常
- **Pass Threshold**: >= 4
- **Evidence**: 各板块冒烟操作记录

### AC-16: 普通用户个人统计
- **Type**: `rule`
- **Given**: 普通用户已登录并产生过访问
- **When**: 打开「我的统计」
- **Then**: 显示自己的登录次数、最近登录时间、自己的模块访问量；不含任何其他用户数据
- **Pass Condition**: /api/stats/me 仅返回当前用户的统计，无其他用户信息
- **Evidence**: 普通用户 curl /api/stats/me 响应审查

## Open Questions（已全部确认）
- [x] 现有历史数据归属 → 归到管理员账号。
- [x] 管理员默认密码 → 首次启动随机生成并打印到服务器日志。
- [x] 修改密码 → 本期不做。
- [x] 普通用户统计 → 普通用户可看自己的个人统计。
