# 多用户响应式 + 后台管理 - 实施计划

## Task 1: 后端认证基础设施（用户表 / 会话 / 鉴权）
- **Status**: `pending`
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 在 db.py 新增 `users`（id, username UNIQUE, password_hash, is_admin, created_at）与 `sessions`（token PK, user_id FK, last_activity, created_at, expires_at）表及索引。
  - 新增 `backend/auth.py`：密码哈希用标准库 `hashlib.scrypt`（随机 salt），提供 hash_password / verify_password。
  - 在 app.py 加 Starlette `SessionMiddleware`（cookie HttpOnly，公网生产环境 Secure，7 天过期），或自建 sessions 表 + cookie token（更可控、便于在线统计）。
  - 新增 `backend/routers/auth.py`：POST /api/auth/register、POST /api/auth/login、POST /api/auth/logout、GET /api/auth/me。
  - 新增依赖 `current_user`（从 session 解析，未登录抛 401）与 `require_admin`（非 admin 抛 403）。
  - 启动时若 admin 不存在则创建（凭据来自环境变量 ADMIN_USERNAME/ADMIN_PASSWORD，默认 admin + 随机密码打印日志）。
- **Acceptance Criteria Addressed**: AC-4, AC-7, AC-8, AC-13
- **Test Requirements**:
  - `rule` TR-1.1: 注册新用户返回 200 且生成密码哈希；重复用户名返回 409。证据：临时库 curl 注册两次。
  - `rule` TR-1.2: 正确密码登录返回 Set-Cookie；错误密码与不存在用户返回相同 401 文案。证据：curl 对比。
  - `rule` TR-1.3: 未带 cookie 调用受保护接口返回 401。证据：curl 无 cookie 访问（需先挂一个受保护路由，见 T2）。
  - `rule` TR-1.4: /api/auth/me 对登录用户返回 {username, is_admin}；登出后再访问返回 401。证据：cookie jar 验证。
  - `rule` TR-1.5: 启动时 admin 账号被创建；普通用户 is_admin=false。证据：DB 查询 + /api/auth/me。

## Task 2: 后端数据隔离（所有表加 user_id + 路由过滤 + 数据迁移）
- **Status**: `pending`
- **Priority**: high
- **Depends On**: Task 1
- **Description**:
  - 给 11 张业务表加 `user_id INTEGER NOT NULL` 列与索引：tasks, competitions, comp_points, courses, timetable, course_tasks, exams, schedule, todos, projects, project_items。
  - 迁移：现有行 user_id 设为 admin 用户 id（幂等：仅 user_id IS NULL 时回填）。
  - 改造所有路由：查询加 `WHERE user_id = ?`，写入带 `user_id = current_user.id`，更新/删除先校验归属（不归属返回 404）。
  - 涉及路由文件：tasks.py, projects.py, study.py, competitions.py, schedule.py, todos.py, reminders.py。
  - stats 接口也按 user_id 过滤。
- **Acceptance Criteria Addressed**: AC-5, AC-6, AC-7
- **Test Requirements**:
  - `rule` TR-2.1: 临时库中 A 创建任务后 B 列表不可见；B 用 A 的 id GET/PATCH/DELETE 均返回 404。证据：双账号 curl。
  - `rule` TR-2.2: 现有服务器数据库迁移前后各表 COUNT 相同，且历史行 user_id = admin id。证据：迁移前后 SQL 对比。
  - `rule` TR-2.3: 所有写入接口以普通用户调用时，新行 user_id = 该用户 id。证据：DB 抽查。
  - `rule` TR-2.4: projects 与 project_items 级联隔离正确（只能操作自己项目下的小项）。证据：curl 验证。

## Task 3: 后端访问统计采集 + 管理员统计接口
- **Status**: `pending`
- **Priority**: high
- **Depends On**: Task 1
- **Description**:
  - 新增 `events` 表：id, user_id, module, device, created_at；索引 (user_id, created_at)、(module, created_at)。
  - 新增 POST /api/track（body: {module, device}），登录即可调用，写入 events。
  - sessions 表在每次 API 活动时更新 last_activity（中间件或 current_user 依赖内更新）。
  - 新增 GET /api/admin/stats?range=day|week|month（require_admin）：返回 {logins: [{username, count, last_login}], online: [{username, last_activity}], modules: [{module, count}], totals}。
  - 登录统计从 sessions/login 记录派生（每次 login 写一条 login_log 或在 sessions 计数）。
- **Acceptance Criteria Addressed**: AC-9, AC-10, AC-11, AC-12
- **Test Requirements**:
  - `rule` TR-3.1: 用户调用 /api/track 上报 N 次某模块，admin 查询该模块计数 = N。证据：curl 上报 + 统计对比。
  - `rule` TR-3.2: 最近 5 分钟有活动的用户出现在 online 列表，无活动的不出现。证据：控制时间验证。
  - `rule` TR-3.3: /api/admin/stats 响应不含任何业务数据内容字段（无 title/note/course 等）。证据：审查响应 JSON 字段。
  - `rule` TR-3.4: 非 admin 调用 /api/admin/stats 返回 403。证据：普通用户 curl。
  - `rule` TR-3.5: range=day/week/month 返回的时间窗口正确。证据：按时间戳构造数据验证。

## Task 4: 前端登录/注册页 + 鉴权拦截
- **Status**: `pending`
- **Priority**: high
- **Depends On**: Task 1, Task 2
- **Description**:
  - 在 App.vue 增加登录态：启动时调 /api/auth/me，未登录显示 AuthView（登录/注册切换表单）。
  - api.js 增加 auth 方法（register/login/logout/me/track）；fetch 保持默认 credentials（同源带 cookie）。
  - 全局拦截：任意 API 返回 401 时清除登录态并显示登录页。
  - 登录后顶部或侧边栏显示当前用户名 + 登出按钮。
  - 登录/注册表单校验与错误提示。
- **Acceptance Criteria Addressed**: AC-4, AC-7, AC-8, AC-13
- **Test Requirements**:
  - `rule` TR-4.1: 未登录打开应用显示登录页，不渲染应用数据。证据：浏览器访问。
  - `rule` TR-4.2: 登录成功后进入应用，刷新保持登录；登出后回到登录页。证据：浏览器操作。
  - `rule` TR-4.3: 注册新账号后可直接登录。证据：浏览器注册→登录。
  - `rule` TR-4.4: 401 响应触发跳转登录页。证据：后端重启清 session 后操作触发。

## Task 5: 前端响应式三端布局
- **Status**: `pending`
- **Priority**: high
- **Depends On**: Task 4
- **Description**:
  - 定义断点：<768px 手机、768–1023px 平板、≥1024px 桌面（CSS media query + Vue 监听 width 提供 device 变量）。
  - 手机：隐藏左侧侧边栏，改为底部 Tab 导航（首页/全部/各板块可滚动或分组），内容单列。
  - 平板：侧边栏折叠为图标或窄栏，可展开；内容区自适应。
  - 桌面：保持现有完整侧边栏 + 内容布局。
  - 顶部栏在小屏精简标题与操作按钮。
  - 确保无横向滚动、模态框在小屏适配。
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-3, AC-14
- **Test Requirements**:
  - `rule` TR-5.1: 375px 下无水平滚动条，底部导航可切换板块。证据：DevTools 设备模拟。
  - `rule` TR-5.2: 820px 下侧边栏紧凑可用，内容不溢出。证据：DevTools 模拟。
  - `rule` TR-5.3: 1440px 下桌面布局与改造前基本一致。证据：截图对比。
  - `rubric` TR-5.4: 三端布局美观可用性；scale 1-5；anchors 1=错位不可用/3=可用但拥挤/5=舒适清晰；threshold >=4；证据：三宽度人工检查。

## Task 6: 前端后台管理面板 + 访问量上报
- **Status**: `pending`
- **Priority**: high
- **Depends On**: Task 3, Task 4
- **Description**:
  - 增加后台管理视图 AdminView：登录统计列表、在线列表、模块访问量（日/周/月切换）、总计卡片。
  - 仅 is_admin 用户显示「后台管理」入口（侧边栏/底部导航中）。
  - 在 App.vue section 切换时调用 api.track(module, device) 上报访问事件（防抖/去重：同一模块短时间内只报一次）。
  - 后台面板样式与现有风格一致，响应式适配三端。
- **Acceptance Criteria Addressed**: AC-8, AC-9, AC-10, AC-11, AC-12
- **Test Requirements**:
  - `rule` TR-6.1: admin 登录可见后台入口，普通用户不可见。证据：两账号浏览器对比。
  - `rule` TR-6.2: 后台能正确显示登录次数、在线数、模块访问量。证据：admin 浏览器查看。
  - `rule` TR-6.3: 切换板块后模块访问量累加正确。证据：切换后后台刷新数值。
  - `rule` TR-6.4: 后台页面不显示任何用户具体数据内容。证据：目视检查。

## Task 7: 构建、部署与 APK 验证
- **Status**: `pending`
- **Priority**: medium
- **Depends On**: Task 4, Task 5, Task 6
- **Description**:
  - 本地 `npm run build` 通过。
  - 用 deploy/package.ps1 打包，scp 到服务器，用户执行 sudo 部署（或提供 sudo 密码后自动部署）。
  - 服务器数据库迁移幂等执行，确认历史数据归属 admin 且数量不变。
  - 验证公网地址可登录；APK 安装后登录态保持（cookie 同源）。
- **Acceptance Criteria Addressed**: AC-6, AC-13
- **Test Requirements**:
  - `rule` TR-7.1: npm run build 无错误，生成 dist。证据：构建输出。
  - `rule` TR-7.2: 服务器部署后服务 active，公网 /health 正常。证据：curl 公网。
  - `rule` TR-7.3: 迁移后各表行数与部署前一致。证据：服务器 SQL 对比。
  - `rule` TR-7.4: APK 登录后重开仍保持登录。证据：真机或说明验证。

## Task 8: 回归与整体验收
- **Status**: `pending`
- **Priority**: medium
- **Depends On**: Task 7
- **Description**:
  - 冒烟测试：admin 与普通用户各完成任务增删改、项目操作、学业、竞赛、日程、todo。
  - 验证三端布局（375/820/1440）。
  - 验证数据隔离、后台统计、隐私保护。
  - 确认现有服务器功能无回归。
- **Acceptance Criteria Addressed**: AC-14, AC-15, AC-5, AC-12
- **Test Requirements**:
  - `rule` TR-8.1: 两个用户数据完全隔离，互不泄露。证据：操作记录。
  - `rule` TR-8.2: 各板块核心操作在 admin 账号下正常。证据：冒烟记录。
  - `rubric` TR-8.3: 现有功能完整性；scale 1-5；anchors 1=多功能损坏/3=个别问题/5=全部正常；threshold >=4；证据：冒烟结果。
  - `rubric` TR-8.4: 三端布局质量；scale 1-5；threshold >=4；证据：三宽度检查。
