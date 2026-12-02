<template>
  <SplashScreen v-if="showSplash" @done="onSplashDone" />
  <div v-else-if="authLoading" class="boot-screen">正在加载…</div>
  <LoginView v-else-if="!user" @success="onLogin" />

  <template v-else>
  <div class="layout" :data-device="device" :class="{ collapsed }">
    <!-- 左侧导航 -->
    <aside class="sidebar" :class="{ 'more-open': moreOpen }">
      <div class="brand">
        <span class="logo">🎯</span>
        <div class="brand-txt">
          <h1>Campus OS</h1>
          <p class="sub">任务管理系统</p>
        </div>
        <button class="collapse-btn" :title="collapsed ? '展开侧栏' : '收起侧栏'" @click="toggleSidebar">
          {{ collapsed ? '»' : '«' }}
        </button>
      </div>

      <nav class="nav">
        <button class="nav-item core" :class="{ on: section === 'overview' }" @click="section = 'overview'">
          <span class="ico">🏠</span><span class="nm">首页</span>
        </button>
        <button class="nav-item core" :class="{ on: section === 'all' }" @click="section = 'all'">
          <span class="ico">🗂️</span><span class="nm">全部任务</span>
          <span class="badge">{{ tasks.length }}</span>
        </button>

        <div class="nav-sep">板块</div>

        <button v-for="b in config.boards" :key="b" class="nav-item"
                :class="{ on: section === b, core: MOBILE_CORE.includes(b), extra: !MOBILE_CORE.includes(b) }"
                @click="section = b">
          <span class="ico">{{ boardIcon(b) }}</span><span class="nm">{{ b }}</span>
          <span class="badge">{{ stats?.by_board?.[b] || 0 }}</span>
        </button>

        <div class="nav-sep">我的</div>
        <button class="nav-item core" :class="{ on: section === 'stats' }" @click="section = 'stats'">
          <span class="ico">{{ user.is_admin ? '🛠️' : '📊' }}</span>
          <span class="nm">{{ user.is_admin ? '后台管理' : '我的统计' }}</span>
        </button>
        <button class="nav-item more-btn" :class="{ on: moreOpen }" @click="moreOpen = !moreOpen">
          <span class="ico">{{ moreOpen ? '▾' : '⋯' }}</span><span class="nm">更多</span>
        </button>
      </nav>

      <div class="side-user">
        <div class="su-name">
          {{ user.username }}<span v-if="user.is_admin" class="su-tag">管理员</span>
        </div>
        <button class="btn mini" @click="doLogout">登出</button>
      </div>
    </aside>

    <!-- 右侧内容 -->
    <main class="content">
      <header class="topbar">
        <div class="title-wrap">
          <h2>{{ sectionTitle }}</h2>
          <p class="sub">{{ sectionSub }}</p>
        </div>
        <div class="head-actions" v-if="section !== 'stats'">
          <div class="seg" v-if="section !== 'overview' && section !== '竞赛' && section !== '学业' && !isProjectBoard(section)">
            <button :class="{ active: view === 'list' }" @click="view = 'list'">列表</button>
            <button :class="{ active: view === 'board' }" @click="view = 'board'">看板</button>
          </div>
          <button class="btn" @click="reload" :disabled="loading">刷新</button>
          <button v-if="section === '竞赛'" class="btn primary" @click="openComp">+ 新建竞赛</button>
          <button v-else-if="section === '学业'" class="btn primary" @click="studyAdd">{{ studyTab === 'tasks' ? '+ 添加课程' : '+ 新建' }}</button>
          <button v-else-if="isProjectBoard(section)" class="btn primary" @click="projectBoard?.openProject()">+ {{ projectNewLabel }}</button>
          <button v-else class="btn primary" @click="openNew">+ 新建</button>
        </div>
      </header>

      <div v-if="error" class="banner">{{ error }}</div>

      <!-- 首页：任务总览 + 提醒 -->
      <section v-if="section === 'overview'" class="home">
        <div class="home-hero">
          <div class="hero-date">
            <div class="hero-d">{{ heroDay }}<span class="hero-suffix">日</span></div>
            <div class="hero-sub">{{ heroYear }}年{{ heroMonth }}月 · {{ todayWeek }}</div>
          </div>
          <div class="hero-info">
            <span class="hero-chip">{{ todayWeek }} · 今天</span>
            <span class="hero-chip">总任务 {{ stats?.total || 0 }} 项</span>
            <span class="hero-chip">进行中 {{ stats?.by_status?.['进行中'] || 0 }} 项</span>
            <span class="hero-chip">今日 {{ todayArrCount }} 项安排</span>
            <span class="hero-chip">本周共 {{ weekCount }} 项</span>
            <button class="btn mini" @click="goToday">回到今天</button>
          </div>
        </div>

        <div class="home-cols">
          <!-- To-do 清单：打勾完成（可撤销），点击定位到日历日期 -->
          <div class="todo-panel">
            <div class="dp-head">
              <div class="dp-title">✅ To-do</div>
              <button class="btn primary mini" @click="openTodoAdd">＋ 添加</button>
            </div>
            <div class="todo-list" v-if="todos.length">
              <div v-for="g in todoGroups" :key="g.cat" class="todo-group">
                <div class="todo-cat">{{ g.cat }}<span class="todo-cat-n">{{ g.items.length }}</span></div>
                <div v-for="t in g.items" :key="t.id" class="todo-item"
                     :class="{ done: t.done, located: hlDate && (t.plan_date === hlDate || t.deadline === hlDate) }"
                     :title="t.plan_date ? '点击在日历中定位 ' + t.plan_date : ''"
                     @click="locateTodo(t)">
                  <button class="todo-check" :class="{ on: t.done }"
                          :title="t.done ? '取消完成' : '打勾完成'" @click.stop="toggleTodo(t)">{{ t.done ? '✓' : '' }}</button>
                  <div class="todo-main">
                    <div class="todo-t">{{ t.title }}<span v-if="todoFlag(t)" class="todo-flag" :class="todoFlag(t).cls">{{ todoFlag(t).text }}</span></div>
                    <div class="todo-meta">
                      <span v-if="t.plan_date" class="todo-link" title="点击定位到该日" @click.stop="locateTodo(t, t.plan_date)">📅 {{ t.plan_date.slice(5) }} 做</span>
                      <span v-if="t.deadline" class="todo-ddl todo-link" title="点击定位到 DDL 当日" @click.stop="locateTodo(t, t.deadline)">⏰ {{ t.deadline.slice(5) }} 截止</span>
                      <span v-if="!t.plan_date && !t.deadline" class="todo-nodate">日期未定</span>
                    </div>
                  </div>
                  <div class="dp-act">
                    <button class="mini-btn" title="编辑" @click.stop="editTodo(t)">✎</button>
                    <button class="mini-btn del" title="删除" @click.stop="deleteTodo(t)">🗑</button>
                  </div>
                </div>
              </div>
            </div>
            <p v-else class="empty-mini">还没有 To-do，点「＋ 添加」新建一条</p>
          </div>

          <!-- 日历型面板：周视图，可点选日期 / 添加事件 -->
          <div class="cal-panel">
            <div class="cal-head">
              <button class="navbtn" @click="shiftWeek(-1)">‹</button>
              <span class="cal-range">{{ weekRangeLabel }}</span>
              <button class="navbtn" @click="shiftWeek(1)">›</button>
            </div>
            <div class="cal-scroll" v-if="!loading">
              <div class="cal-grid">
                <div class="ax-allday">全天</div>
                <div v-for="d in week" :key="d.iso" class="allday-cell"
                     :class="{ sel: d.iso === selectedDate, today: d.isToday }" @click="selectDate(d)">
                  <div v-for="e in allDayOf(d.iso)" :key="e.id" class="allday-chip"
                       :style="{ borderColor: colorOf(e.title) }" @click.stop="editEvent(e)">📌 {{ e.title }}</div>
                </div>
                <div class="axis-col">
                  <div v-for="h in hourLabels" :key="h" class="ax-h">{{ String(h).padStart(2, '0') }}:00</div>
                </div>
                <div v-for="d in week" :key="d.iso" class="day-col"
                     :class="{ sel: d.iso === selectedDate, today: d.isToday }"
                     @click="selectDate(d)">
                  <div class="day-head" :class="{ hl: d.iso === hlDate }">
                    <span class="dh-name">{{ d.label }}<span class="dh-date">{{ d.iso.slice(5) }}</span></span>
                    <button class="dh-add" title="这一天添加安排" @click.stop="addAt(d)">＋</button>
                  </div>
                  <div class="day-body">
                    <div v-for="(h, i) in hourLabels" :key="h" class="hourline" :style="{ top: i * HOUR_PX + 'px' }"></div>
                    <div v-for="l in layoutsFor(d.iso)" :key="l.ev.id" class="ev-block"
                         :style="evStyle(l)" @click.stop="onEvClick(l)">
                      <span class="ev-time">{{ l.ev.start }}–{{ l.ev.end }}</span>
                      {{ l.ev.title }}
                      <div v-if="l.ev.kind === 'course' && l.ev.note" class="ev-place">{{ l.ev.note }}</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="loading">加载中…</div>
          </div>

          <!-- 每日安排竖条 -->
          <div class="day-panel">
            <div class="dp-head">
              <div>
                <div class="dp-title">{{ selectedLabel }}</div>
                <div class="dp-sub">{{ selectedEvents.length }} 项 · 共 {{ selectedHours }}h</div>
              </div>
              <button class="btn primary mini" @click="openScheduleAdd">＋ 添加安排</button>
            </div>
            <div v-if="dayTodos.length" class="day-todos">
              <div class="dt-head">📌 当天待做<span class="dt-sub">勾选完成，或点 🕒 排入具体时间</span></div>
              <div v-for="t in dayTodos" :key="t.id" class="dt-item" :class="{ done: t.done }">
                <button class="todo-check" :class="{ on: t.done }"
                        :title="t.done ? '取消完成' : '打勾完成'" @click="toggleTodo(t)">{{ t.done ? '✓' : '' }}</button>
                <span class="dt-title">{{ t.title }}</span>
                <button class="mini-btn" title="排入时间" @click="addFromTodo(t)">🕒</button>
              </div>
            </div>
            <div class="dp-list" v-if="selectedEvents.length || dayCourses.length">
              <div v-for="ev in dayAll" :key="ev.id" class="dp-item" :style="{ borderLeftColor: colorOf(ev.title) }">
                <div class="dp-time">全天</div>
                <div class="dp-main">
                  <div class="dp-t">{{ ev.title }}</div>
                  <div v-if="ev.note" class="dp-n">{{ ev.note }}</div>
                </div>
                <div class="dp-act">
                  <button class="mini-btn" title="编辑" @click="editEvent(ev)">✎</button>
                  <button class="mini-btn del" title="删除" @click="deleteEvent(ev)">🗑</button>
                </div>
              </div>
              <div v-for="ev in dayTimed" :key="ev.id" class="dp-item" :style="{ borderLeftColor: colorOf(ev.title) }">
                <div class="dp-time">{{ ev.start }}–{{ ev.end }}</div>
                <div class="dp-main">
                  <div class="dp-t">{{ ev.title }}</div>
                  <div v-if="ev.note" class="dp-n">{{ ev.note }}</div>
                </div>
                <div class="dp-act">
                  <button class="mini-btn" title="编辑" @click="editEvent(ev)">✎</button>
                  <button class="mini-btn del" title="删除" @click="deleteEvent(ev)">🗑</button>
                </div>
              </div>
              <div v-for="ev in dayCourses" :key="ev.id" class="dp-item dp-course" title="每周课程，点击前往学业模块编辑" @click="goCourse">
                <div class="dp-time">{{ ev.start }}–{{ ev.end }}</div>
                <div class="dp-main">
                  <div class="dp-t">{{ ev.title }}<span class="dp-tag">课程</span></div>
                  <div v-if="ev.note" class="dp-n">{{ ev.note }}</div>
                </div>
              </div>
            </div>
            <p v-else class="empty-mini">这一天还没有安排，点击左侧日历的空白处或「添加安排」</p>
          </div>
        </div>

        <!-- 提醒 -->
        <div v-if="hasReminders" class="rem-panel">
          <div class="rem-head">⏰ 提醒</div>
          <div class="rem-groups">
            <div class="rem-group" v-for="g in reminderGroups" :key="g.key">
              <div class="rem-title" :class="g.cls">{{ g.label }} · {{ g.items.length }}</div>
              <div class="rem-item" v-for="r in g.items" :key="r.key">
                <span class="rem-tag">{{ kindLabel(r.kind) }}</span>
                <span class="rem-t">{{ r.title }}</span>
                <span v-if="r.subtitle" class="rem-sub">{{ r.subtitle }}</span>
                <span class="rem-date">{{ r.date }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 状态统计 -->
        <div class="stat-cards">
          <div class="stat-card" v-for="s in config.statuses" :key="s">
            <div class="stat-num">{{ stats?.by_status?.[s] || 0 }}</div>
            <div class="stat-lbl">{{ s }}</div>
          </div>
        </div>

        <!-- 进行中的任务 -->
        <div class="doing-panel">
          <div class="doing-head">
            <div class="doing-title">进行中</div>
            <button class="btn mini" @click="section = 'all'">查看全部 →</button>
          </div>
          <div class="doing-list">
            <div v-for="t in doingTasks" :key="t.id" class="doing-item" @click="openEdit(t)">
              <span class="doing-dot" :style="{ background: colorOf(t.title) }"></span>
              <span class="doing-t">{{ t.title }}</span>
              <span v-if="t.priority" class="doing-prio">{{ t.priority }}</span>
              <span v-if="t.due" class="doing-due">{{ t.due }}</span>
            </div>
            <p v-if="!doingTasks.length" class="empty-mini">没有进行中的任务</p>
          </div>
        </div>
      </section>

      <!-- 任务列表 / 看板 -->
      <template v-else>
        <!-- 竞赛板块：竞赛日历 + 竞赛 -->
        <template v-if="section === '竞赛'">
          <div class="comp-nav">
            <div class="seg">
              <button :class="{ active: comTab === 'calendar' }" @click="comTab = 'calendar'">📅 竞赛日历</button>
              <button :class="{ active: comTab === 'list' }" @click="comTab = 'list'">📋 竞赛</button>
            </div>
          </div>

          <div v-if="comTab === 'calendar'" class="comp-cal">
            <div class="cc-head">
              <button class="navbtn" @click="shiftCompMonth(-1)">‹</button>
              <span class="cc-range">{{ compMonthTitle }}</span>
              <button class="navbtn" @click="shiftCompMonth(1)">›</button>
              <select v-model="compFilter" class="cc-filter">
                <option value="">全部竞赛</option>
                <option v-for="c in competitions" :key="c.id" :value="c.id">{{ c.name }}</option>
              </select>
            </div>
            <p v-if="compFilterName" class="cc-hint">正在突出显示：「{{ compFilterName }}」的时间点</p>
            <div class="cc-grid">
              <div v-for="d in DOW" :key="d" class="cc-dow">{{ d }}</div>
              <div v-for="day in compMonthDays" :key="day.key" class="cc-day"
                   :class="{ today: day.isToday, out: day.out }"
                   @click="openPoint(day.iso)">
                <div class="cc-num">{{ day.num }}</div>
                <div v-for="ev in day.events" :key="ev.key" class="cc-tag" :class="compStageCls[ev.stage] || 'pt-other'"
                     :title="ev.compName + ' · ' + (ev.stage || ev.name || '')" @click.stop="editPoint(ev)">
                  {{ ev.compName }} · {{ ev.name || ev.stage }}
                </div>
              </div>
            </div>
          </div>

          <div v-else class="comp-prog">
            <div v-for="c in competitions" :key="c.id" class="comp-entry">
              <div class="comp-row" :class="compStatusCls[c.status] || ''">
                <span class="comp-name">{{ c.name }}</span>
                <div class="comp-row-act">
                  <select :value="c.status" class="comp-status-sel" @change="setCompStatus(c, $event.target.value)">
                    <option value="">未设置</option>
                    <option v-for="s in COMP_STATUSES" :key="s" :value="s">{{ s }}</option>
                  </select>
                  <button class="btn mini" @click="addStage(c)">＋ 阶段</button>
                  <button class="mini-btn" title="编辑" @click="editComp(c)">✎</button>
                  <button class="mini-btn del" title="删除" @click="removeComp(c)">🗑</button>
                </div>
              </div>
              <div v-if="c.points?.length" class="comp-stages">
                <div v-for="p in c.points" :key="p.id" class="comp-stage">
                  <span class="stage-name">{{ p.stage }}<span v-if="p.name && p.name !== p.stage" class="stage-note"> · {{ p.name }}</span></span>
                  <span class="stage-date">{{ p.date || '未设日期' }}</span>
                  <select :value="p.status || '未开始'" class="comp-status-sel"
                          @change="setPointStatus(c, p, $event.target.value)">
                    <option v-for="s in STAGE_STATUSES" :key="s" :value="s">{{ s }}</option>
                  </select>
                  <button class="mini-btn" title="编辑阶段" @click="editPoint(p)">✎</button>
                  <button class="mini-btn del" title="删除阶段" @click="removePoint(p)">🗑</button>
                </div>
              </div>
            </div>
            <p v-if="!competitions.length" class="empty-mini">还没有竞赛，点右上角「+ 新建竞赛」添加</p>
          </div>
        </template>

        <!-- 学业板块：每周课表 / 课程任务 / 课程考核 -->
        <template v-else-if="section === '学业'">
          <div class="comp-nav">
            <div class="seg">
              <button :class="{ active: studyTab === 'timetable' }" @click="studyTab = 'timetable'">📅 每周课表</button>
              <button :class="{ active: studyTab === 'tasks' }" @click="studyTab = 'tasks'">📋 课程任务</button>
              <button :class="{ active: studyTab === 'exams' }" @click="studyTab = 'exams'">⏳ 考核倒计时</button>
            </div>
          </div>

          <!-- 每周课表 -->
          <div v-if="studyTab === 'timetable'" class="tt-grid">
            <div v-for="col in timetableByDay" :key="col.day" class="tt-col">
              <div class="tt-col-head">
                <span>{{ col.day }}</span>
                <button class="dh-add" title="这一天添加课程" @click="ttEditing = { day: col.day }; ttModal = true">＋</button>
              </div>
              <div class="tt-col-body">
                <div v-for="it in col.items" :key="it.id" class="tt-item" @click="ttEdit(it)">
                  <div class="tt-time">{{ it.start || '--:--' }}<span v-if="it.end">–{{ it.end }}</span></div>
                  <div class="tt-course">{{ it.course }}</div>
                  <div v-if="it.place" class="tt-place">📍 {{ it.place }}</div>
                  <div v-if="!it.start || !it.end" class="tt-incomplete">补全起止时间后进入总日程</div>
                </div>
                <p v-if="!col.items.length" class="tt-empty">—</p>
              </div>
            </div>
          </div>

          <!-- 课程任务完成情况（每个课程一个板块） -->
          <div v-else-if="studyTab === 'tasks'" class="ct-wrap">
            <div v-for="g in courseGroups" :key="g.course" class="ct-board">
              <div class="ct-board-head">
                <span class="ct-course">{{ g.course }}</span>
                <div class="ct-head-actions">
                  <span class="ct-progress">{{ g.done }}/{{ g.total }}</span>
                  <button class="dh-add" :title="`在${g.course}中添加任务`" @click="addCourseTask(g.course)">＋</button>
                </div>
              </div>
              <div class="ct-board-body">
                <div v-for="t in g.items" :key="t.id" class="ct-item" :class="{ done: t.done }">
                  <input type="checkbox" :checked="t.done" @change="toggleCourseTask(t)" />
                  <span class="ct-name" @click="ctEdit(t)">{{ t.name }}</span>
                  <span v-if="t.due" class="ct-due">{{ t.due }}</span>
                  <button class="mini-btn del" title="删除" @click="removeCourseTask(t)">🗑</button>
                </div>
                <p v-if="!g.items.length" class="ct-empty">暂无任务，点上方「＋」添加</p>
              </div>
            </div>
            <p v-if="!courseGroups.length" class="empty-mini">还没有课程，点右上角「+ 添加课程」先添加一科</p>
          </div>

          <!-- 课程考核倒计时 -->
          <div v-else class="ex-wrap">
            <div v-for="e in examList" :key="e.id" class="ex-row" :class="countdownCls(e.date)">
              <div class="ex-left">
                <span class="ex-name">{{ e.name }}</span>
                <span v-if="e.course" class="ex-course">{{ e.course }}</span>
                <span v-if="e.type" class="ex-type">{{ e.type }}</span>
              </div>
              <div class="ex-right">
                <span class="ex-date">{{ e.date || '未定' }}</span>
                <span class="ex-cd">{{ countdownText(e.date) }}</span>
                <button class="mini-btn" title="编辑" @click="exEdit(e)">✎</button>
                <button class="mini-btn del" title="删除" @click="removeExam(e)">🗑</button>
              </div>
            </div>
            <p v-if="!examList.length" class="empty-mini">还没有考核记录，点右上角「+ 新建」添加</p>
          </div>
        </template>

        <!-- 实习 / 科研 / 考证：项目 → 小项 -->
        <template v-else-if="isProjectBoard(section)">
          <ProjectBoard ref="projectBoard" :key="section" :board="section" />
        </template>

        <template v-else>
          <section class="filters scroll-x">
            <div class="group">
              <span class="lbl">状态</span>
              <button class="chip" :class="{ on: !filters.status }" @click="filters.status = ''">全部</button>
              <button v-for="s in config.statuses" :key="s" class="chip"
                      :class="{ on: filters.status === s }" @click="filters.status = filters.status === s ? '' : s">{{ s }}</button>
            </div>
            <div class="group" v-if="section !== '竞赛'">
              <span class="lbl">优先级</span>
              <button class="chip" :class="{ on: !filters.priority }" @click="filters.priority = ''">全部</button>
              <button v-for="p in config.priorities" :key="p" class="chip"
                      :class="{ on: filters.priority === p }" @click="filters.priority = filters.priority === p ? '' : p">{{ p }}</button>
            </div>
          </section>

          <div v-if="!loading">
            <div v-if="view === 'list'" class="grid">
              <TaskCard v-for="t in visible" :key="t.id" :task="t" :statuses="config.statuses"
                        @edit="openEdit" @remove="removeTask" @set-status="(s) => setStatus(t, s)" />
              <p v-if="!visible.length" class="empty">没有符合条件的任务</p>
            </div>

            <div v-else class="kanban scroll-x">
              <div v-for="col in boardColumns" :key="col.status" class="col">
                <div class="col-head">
                  <span>{{ col.status }}</span>
                  <span class="count">{{ col.items.length }}</span>
                </div>
                <div class="col-body">
                  <TaskCard v-for="t in col.items" :key="t.id" :task="t" :statuses="config.statuses"
                            @edit="openEdit" @remove="removeTask" @set-status="(s) => setStatus(t, s)" />
                </div>
              </div>
            </div>
          </div>
          <div v-else class="loading">加载中…</div>
        </template>
      </template>

      <StatsView v-if="section === 'stats'" :admin="!!user.is_admin" />
    </main>
  </div>

  <TaskModal v-if="modal" :task="editing" :config="config" @close="modal = false" @save="saveTask" />
  <ScheduleModal v-if="schedModal" :event="schedEditing" :date="selectedDate" :todos="todos"
                 @close="schedModal = false" @save="saveSchedule" />
  <TodoModal v-if="todoModal" :todo="todoEditing" :date="selectedDate"
             @close="todoModal = false" @save="saveTodo" />

  <div v-if="toast" class="toast">
    <span>{{ toast.text }}</span>
    <button class="toast-undo" @click="undoToast">撤销</button>
  </div>
  <CompetitionModal v-if="compModal" :event="compEditing"
                    @close="compModal = false" @save="saveComp" />
  <PointModal v-if="pointModal" :event="pointEditing" :competitions="competitions" :date="pendingPointDate"
              @close="pointModal = false" @save="savePoint" @remove="removePointFromModal" />
  <TimetableModal v-if="ttModal" :event="ttEditing" :weekdays="WEEKDAYS_MON" :courses="courseNames"
                  @close="ttModal = false" @save="saveTimetable" @remove="removeTimetableFromModal" />
  <CourseTaskModal v-if="courseModal" course-only
                   @close="courseModal = false" @save="saveCourse" />
  <CourseTaskModal v-if="ctModal" :event="ctEditing" :courses="courseNames"
                   :lock-course="!!ctEditing?.course && !ctEditing?.id"
                   @close="ctModal = false" @save="saveCourseTask" @remove="removeCourseTaskFromModal" />
  <ExamModal v-if="exModal" :event="exEditing" :courses="courseNames" :types="EXAM_TYPES"
             @close="exModal = false" @save="saveExam" />
  </template>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { api, onUnauthorized } from './api'
import SplashScreen from './components/SplashScreen.vue'
import LoginView from './components/LoginView.vue'
import StatsView from './components/StatsView.vue'
import TaskCard from './components/TaskCard.vue'
import TaskModal from './components/TaskModal.vue'
import ScheduleModal from './components/ScheduleModal.vue'
import TodoModal from './components/TodoModal.vue'
import CompetitionModal from './components/CompetitionModal.vue'
import PointModal from './components/PointModal.vue'
import TimetableModal from './components/TimetableModal.vue'
import CourseTaskModal from './components/CourseTaskModal.vue'
import ExamModal from './components/ExamModal.vue'
import ProjectBoard from './components/ProjectBoard.vue'

const ICONS = { 学业: '📚', 竞赛: '🏆', 实习: '💼', 科研: '🔬', 考证: '🎓', 事务: '🏠', 时间线: '⏰', 留学: '✈️' }

/* ---------- 账号与设备 ---------- */
const user = ref(null)
const authLoading = ref(true)
const device = ref('desktop')
const showSplash = ref(true)

function onSplashDone() {
  showSplash.value = false
  // 开屏结束后再去校验登录态（避免开屏期间请求排队）
  onMountedAuth()
}

function syncDevice() {
  const w = window.innerWidth
  device.value = w < 768 ? 'mobile' : w < 1024 ? 'tablet' : 'desktop'
}

/* ---------- 侧栏折叠 / 手机端「更多」 ---------- */
const collapsed = ref(localStorage.getItem('campus.sidebarCollapsed') === '1')
const moreOpen = ref(false)
const MOBILE_CORE = ['学业', '竞赛']

function toggleSidebar() {
  collapsed.value = !collapsed.value
  localStorage.setItem('campus.sidebarCollapsed', collapsed.value ? '1' : '0')
}

function onLogin(u) {
  user.value = u
  loadConfig()
  reload()
}

async function doLogout() {
  try { await api.logout() } catch (e) { /* ignore */ }
  user.value = null
  section.value = 'overview'
}

onUnauthorized(() => { user.value = null })

/* 板块访问统计上报 */
const TRACKABLE = ['overview', 'all', '学业', '竞赛', '实习', '科研', '考证', '事务', '留学', 'stats']
function trackName(s) {
  if (s === 'overview') return '首页'
  if (s === 'all') return '全部任务'
  if (s === 'stats') return '统计'
  return s
}

const tasks = ref([])
const config = reactive({ boards: [], statuses: [], priorities: [], types: [] })
const filters = reactive({ status: '', priority: '' })
const stats = ref(null)
const section = ref('overview')
const view = ref('list')
const loading = ref(false)
const error = ref('')
const modal = ref(false)
const editing = ref(null)
const schedModal = ref(false)
const schedEditing = ref(null)
const todoModal = ref(false)
const todoEditing = ref(null)

/* ---------- 实习 / 科研 / 考证：项目制 ---------- */
const PROJECT_BOARDS = ['实习', '科研', '考证']
const projectBoard = ref(null)
const isProjectBoard = (s) => PROJECT_BOARDS.includes(s)
const projectNewLabel = computed(() => ({ 实习: '新建公司', 科研: '新建研究项目', 考证: '新建认证' }[section.value] || '新建项目'))

/* ---------- 竞赛（日历 + 列表） ---------- */
const competitions = ref([])
const compModal = ref(false)
const compEditing = ref(null)
const pointModal = ref(false)
const pointEditing = ref(null)
const comTab = ref('calendar')
const compFilter = ref('')            // 日历高亮筛选：竞赛 id 或 ''
const compMonth = ref(new Date(new Date().getFullYear(), new Date().getMonth(), 1))
const COMP_STATUSES = ['已报名', '备赛中', '进行中', '已完成', '已放弃']
const STAGE_STATUSES = ['未开始', '进行中', '已完成', '已放弃']
const DOW = ['一', '二', '三', '四', '五', '六', '日']
const compStatusCls = { 已报名: 'st-reg', 备赛中: 'st-prep', 进行中: 'st-do', 已完成: 'st-done', 已放弃: 'st-drop' }
const compStageCls = { 报名截止: 'pt-signup', 报名开始: 'pt-signup', 校赛: 'pt-first', 市赛: 'pt-second', 省赛: 'pt-final', 区域赛: 'pt-final', 国赛: 'pt-def', 初赛: 'pt-first', 复赛: 'pt-second', 决赛: 'pt-final', 答辩: 'pt-def' }

async function loadCompetitions() {
  try {
    competitions.value = (await api.competitions()).competitions || []
  } catch (e) { /* Notion 未通/未建库时不阻塞 */ }
}

const compById = computed(() => Object.fromEntries(competitions.value.map(c => [c.id, c])))
const compFilterName = computed(() => compById.value[compFilter.value]?.name || '')

const compMonthTitle = computed(() => `${compMonth.value.getFullYear()}年${compMonth.value.getMonth() + 1}月`)

function visiblePoints() {
  const out = []
  for (const c of competitions.value) {
    if (compFilter.value && c.id !== compFilter.value) continue
    for (const p of c.points || []) out.push({ ...p, compName: c.name })
  }
  return out
}

const compMonthDays = computed(() => {
  const y = compMonth.value.getFullYear(), m = compMonth.value.getMonth()
  const first = new Date(y, m, 1)
  const offset = (first.getDay() + 6) % 7
  const start = new Date(y, m, 1 - offset)
  const today = new Date(); today.setHours(0, 0, 0, 0)
  const byDate = {}
  for (const p of visiblePoints()) (byDate[p.date] = byDate[p.date] || []).push(p)
  const days = []
  for (let i = 0; i < 42; i++) {
    const d = new Date(start); d.setDate(start.getDate() + i)
    const iso = isoOf(d)
    days.push({
      key: iso, iso, num: d.getDate(), out: d.getMonth() !== m,
      isToday: iso === isoOf(today),
      events: (byDate[iso] || []).slice(0, 3).map(p => ({ ...p, key: p.id }))
    })
  }
  return days
})

function shiftCompMonth(n) {
  const d = new Date(compMonth.value); d.setMonth(d.getMonth() + n)
  compMonth.value = new Date(d.getFullYear(), d.getMonth(), 1)
}

function openComp() { compEditing.value = null; compModal.value = true }
function editComp(c) { compEditing.value = { ...c }; compModal.value = true }

const compSubmitting = ref(false)
async function saveComp(data) {
  if (compSubmitting.value) return   // 防连点：请求进行中直接忽略
  compSubmitting.value = true
  try {
    if (data.id) {
      const updated = await api.compUpdate(data.id, data)
      const i = competitions.value.findIndex(c => c.id === data.id)
      if (i >= 0) competitions.value[i] = updated
    } else {
      competitions.value.push(await api.compCreate(data))
    }
    compModal.value = false
  } catch (e) {
    error.value = e.message
    if (e.message.includes('同名')) await loadCompetitions()
    compModal.value = false   // 关闭弹窗，避免按钮卡在“保存中”
  } finally {
    compSubmitting.value = false
  }
}

async function removeComp(c) {
  if (!confirm(`删除竞赛「${c.name}」？`)) return
  try {
    await api.compRemove(c.id)
    competitions.value = competitions.value.filter(x => x.id !== c.id)
    if (compFilter.value === c.id) compFilter.value = ''
  } catch (e) { error.value = '删除失败：' + e.message }
}

async function setCompStatus(c, status) {
  try {
    const updated = await api.compUpdate(c.id, { status })
    const i = competitions.value.findIndex(x => x.id === c.id)
    if (i >= 0) competitions.value[i] = updated
  } catch (e) { error.value = '更新失败：' + e.message }
}

function openPoint(dayIso) {
  pointEditing.value = null
  pointModal.value = true
  pendingPointDate = dayIso
}
let pendingPointDate = ''
function editPoint(p) {
  pendingPointDate = p.date || ''
  pointEditing.value = { ...p }
  pointModal.value = true
}
function addStage(c) {
  pendingPointDate = ''
  pointEditing.value = { comp_id: c.id }
  pointModal.value = true
}

async function setPointStatus(c, point, status) {
  try {
    const updated = await api.compPointUpdate(point.id, { status })
    const index = c.points.findIndex(p => p.id === point.id)
    if (index >= 0) c.points[index] = updated
  } catch (e) { error.value = '更新阶段状态失败：' + e.message }
}

const pointSubmitting = ref(false)
async function savePoint(data) {
  if (pointSubmitting.value) return
  pointSubmitting.value = true
  try {
    if (data.id) {
      const updated = await api.compPointUpdate(data.id, data)
      const c = compById.value[data.comp_id]; if (!c) return
      const i = (c.points || []).findIndex(x => x.id === data.id)
      if (i >= 0) c.points[i] = updated
    } else {
      const created = await api.compPoint(data.comp_id, data)
      const c = compById.value[data.comp_id]; if (c) (c.points = c.points || []).push(created)
    }
    pointModal.value = false
  } catch (e) { error.value = '保存失败：' + e.message; pointModal.value = false }
  finally { pointSubmitting.value = false }
}

async function removePoint(p) {
  if (!confirm(`删除时间点「${p.name || p.stage || ''}」？`)) return
  try {
    await api.compPointRemove(p.id)
    for (const c of competitions.value) {
      if (c.points) c.points = c.points.filter(x => x.id !== p.id)
    }
  } catch (e) { error.value = '删除失败：' + e.message }
}

async function removePointFromModal(p) {
  try {
    await api.compPointRemove(p.id)
    for (const c of competitions.value) {
      if (c.points) c.points = c.points.filter(x => x.id !== p.id)
    }
    pointModal.value = false
  } catch (e) { error.value = '删除失败：' + e.message }
}

/* ---------- 学业板块：课程表 / 课程任务 / 课程考核 ---------- */
const WEEKDAYS_MON = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const EXAM_TYPES = ['考试', '报告', '答辩', '作业', '其他']
const studyTab = ref('timetable')
const timetable = ref([])
const courseCatalog = ref([])
const courseTasks = ref([])
const exams = ref([])
const ttModal = ref(false), ttEditing = ref(null)
const courseModal = ref(false)
const ctModal = ref(false), ctEditing = ref(null)
const exModal = ref(false), exEditing = ref(null)
const ttSubmitting = ref(false), courseSubmitting = ref(false), ctSubmitting = ref(false), exSubmitting = ref(false)

async function loadStudy() {
  try { courseCatalog.value = (await api.studyCourses()).items || [] } catch (e) { /* ignore */ }
  try { timetable.value = (await api.studyTimetable()).items || [] } catch (e) { /* ignore */ }
  try { courseTasks.value = (await api.studyTasks()).items || [] } catch (e) { /* ignore */ }
  try { exams.value = (await api.studyExams()).items || [] } catch (e) { /* ignore */ }
}

const courseNames = computed(() => {
  const s = new Set()
  for (const c of courseCatalog.value) if (c.name) s.add(c.name)
  for (const t of courseTasks.value) if (t.course) s.add(t.course)
  for (const it of timetable.value) if (it.course) s.add(it.course)
  for (const e of exams.value) if (e.course) s.add(e.course)
  return [...s].sort()
})

const timetableByDay = computed(() => {
  const map = {}
  for (const it of timetable.value) (map[it.day] = map[it.day] || []).push(it)
  for (const k in map) map[k].sort((a, b) => ((a.start || '') < (b.start || '') ? -1 : 1))
  return WEEKDAYS_MON.map(day => ({ day, items: map[day] || [] }))
})

const courseGroups = computed(() => {
  const map = new Map(courseNames.value.map(course => [course, []]))
  for (const t of courseTasks.value) {
    const k = t.course || '未分类'
    if (!map.has(k)) map.set(k, [])
    map.get(k).push(t)
  }
  return [...map.entries()].map(([course, items]) => ({
    course,
    items: items.sort((a, b) => ((a.due || '9999') < (b.due || '9999') ? -1 : 1)),
    done: items.filter(i => i.done).length,
    total: items.length
  })).sort((a, b) => a.course.localeCompare(b.course))
})

const examList = computed(() => [...exams.value].sort((a, b) => ((a.date || '9999') < (b.date || '9999') ? -1 : 1)))

function daysLeft(dateStr) {
  if (!dateStr) return null
  const d = new Date(dateStr + 'T00:00:00')
  const t = new Date(); t.setHours(0, 0, 0, 0)
  return Math.round((d - t) / 86400000)
}
function countdownText(dateStr) {
  const n = daysLeft(dateStr)
  if (n === null) return '未定'
  if (n > 0) return `还有 ${n} 天`
  if (n === 0) return '就是今天'
  return `已过 ${-n} 天`
}
function countdownCls(dateStr) {
  const n = daysLeft(dateStr)
  if (n === null) return ''
  if (n < 0) return 'cd-past'
  if (n <= 3) return 'cd-red'
  if (n <= 7) return 'cd-orange'
  return 'cd-normal'
}

function studyAdd() {
  if (studyTab.value === 'timetable') { ttEditing.value = null; ttModal.value = true }
  else if (studyTab.value === 'tasks') { courseModal.value = true }
  else { exEditing.value = null; exModal.value = true }
}

function addCourseTask(course) { ctEditing.value = { course }; ctModal.value = true }
function ttEdit(it) { ttEditing.value = { ...it }; ttModal.value = true }
function ctEdit(t) { ctEditing.value = { ...t }; ctModal.value = true }
function exEdit(e) { exEditing.value = { ...e }; exModal.value = true }

async function saveCourse(d) {
  if (courseSubmitting.value) return
  courseSubmitting.value = true
  try {
    courseCatalog.value.push(await api.studyCourseCreate(d))
    courseModal.value = false
  } catch (e) { error.value = e.message; courseModal.value = false }
  finally { courseSubmitting.value = false }
}

async function saveTimetable(d) {
  if (ttSubmitting.value) return
  ttSubmitting.value = true
  try {
    if (d.id) {
      const u = await api.studyTimetableUpdate(d.id, d)
      const i = timetable.value.findIndex(x => x.id === d.id); if (i >= 0) timetable.value[i] = u
    } else { timetable.value.push(await api.studyTimetableCreate(d)) }
    ttModal.value = false
  } catch (e) { error.value = e.message; if (e.message.includes('重复')) await loadStudy(); ttModal.value = false }
  finally { ttSubmitting.value = false }
}

async function saveCourseTask(d) {
  if (ctSubmitting.value) return
  ctSubmitting.value = true
  try {
    if (d.id) {
      const u = await api.studyTaskUpdate(d.id, d)
      const i = courseTasks.value.findIndex(x => x.id === d.id); if (i >= 0) courseTasks.value[i] = u
    } else { courseTasks.value.push(await api.studyTaskCreate(d)) }
    ctModal.value = false
  } catch (e) { error.value = e.message; if (e.message.includes('重复')) await loadStudy(); ctModal.value = false }
  finally { ctSubmitting.value = false }
}

async function saveExam(d) {
  if (exSubmitting.value) return
  exSubmitting.value = true
  try {
    if (d.id) {
      const u = await api.studyExamUpdate(d.id, d)
      const i = exams.value.findIndex(x => x.id === d.id); if (i >= 0) exams.value[i] = u
    } else { exams.value.push(await api.studyExamCreate(d)) }
    exModal.value = false
  } catch (e) { error.value = e.message; if (e.message.includes('重复')) await loadStudy(); exModal.value = false }
  finally { exSubmitting.value = false }
}

async function toggleCourseTask(t) {
  try {
    const u = await api.studyTaskUpdate(t.id, { done: !t.done })
    const i = courseTasks.value.findIndex(x => x.id === t.id); if (i >= 0) courseTasks.value[i] = u
  } catch (e) { error.value = '更新失败：' + e.message }
}

async function removeTimetableFromModal({ id }) {
  try {
    await api.studyTimetableRemove(id)
    timetable.value = timetable.value.filter(x => x.id !== id)
    ttModal.value = false
  } catch (e) { error.value = '删除失败：' + e.message }
}
async function removeCourseTask(t) {
  if (!confirm(`删除任务「${t.name}」？`)) return
  try { await api.studyTaskRemove(t.id); courseTasks.value = courseTasks.value.filter(x => x.id !== t.id) }
  catch (e) { error.value = '删除失败：' + e.message }
}
async function removeCourseTaskFromModal({ id }) {
  try {
    await api.studyTaskRemove(id)
    courseTasks.value = courseTasks.value.filter(x => x.id !== id)
    ctModal.value = false
  } catch (e) { error.value = '删除失败：' + e.message }
}
async function removeExam(e) {
  if (!confirm(`删除考核「${e.name}」？`)) return
  try { await api.studyExamRemove(e.id); exams.value = exams.value.filter(x => x.id !== e.id) }
  catch (e) { error.value = '删除失败：' + e.message }
}

const boardIcon = (b) => ICONS[b] || '📌'

/* ---------- 任务总览 / 提醒 ---------- */
const COLORS = ['#2dd4bf', '#60a5fa', '#f472b6', '#a78bfa', '#fbbf24', '#34d399', '#fb7185', '#22d3ee']

function isoOf(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
function colorOf(title) {
  let s = 0; for (const ch of (title || '')) s += ch.codePointAt(0)
  return COLORS[s % COLORS.length]
}

/* ---------- 日历 / 每日安排 ---------- */
const events = ref([])
const anchor = ref(mondayOf(new Date()))   // 本周周一
const selectedDate = ref(isoOf(new Date())) // 选中日期

const DAY_LABELS = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const HOUR_START = 6
const HOUR_END = 24
const HOUR_PX = 44
const hourLabels = Array.from({ length: HOUR_END - HOUR_START + 1 }, (_, i) => HOUR_START + i)

function mondayOf(d) {
  const x = new Date(d); x.setHours(0, 0, 0, 0)
  const offset = (x.getDay() + 6) % 7
  x.setDate(x.getDate() - offset)
  return x
}
function toMinute(t) {
  const [h, m] = (t || '00:00').split(':').map(Number)
  return (h || 0) * 60 + (m || 0)
}

const week = computed(() => {
  const m = mondayOf(anchor.value)
  return Array.from({ length: 7 }, (_, i) => {
    const d = new Date(m); d.setDate(m.getDate() + i)
    const iso = isoOf(d)
    return { date: d, iso, label: DAY_LABELS[i], isToday: iso === isoOf(new Date()) }
  })
})

const weekRangeLabel = computed(() => {
  const w = week.value
  const s = w[0].date, e = w[6].date
  const fmt = (d) => `${d.getMonth() + 1}.${d.getDate()}`
  return s.getMonth() === e.getMonth() ? `${fmt(s)} — ${e.getDate()}` : `${fmt(s)} — ${fmt(e)}`
})

const weekCount = computed(() => {
  const set = new Set(week.value.map(d => d.iso))
  return events.value.filter(e => set.has(e.date)).length
})

const todayArrCount = computed(() => events.value.filter(e => e.date === isoOf(new Date())).length)

function eventsOf(iso) {
  return events.value.filter(e => e.date === iso).sort((a, b) => toMinute(a.start) - toMinute(b.start))
}
const allDayOf = (iso) => eventsOf(iso).filter(e => !e.start)

const selectedEvents = computed(() => eventsOf(selectedDate.value))
const dayAll = computed(() => selectedEvents.value.filter(e => !e.start))
const dayTimed = computed(() => selectedEvents.value.filter(e => e.start))
const dayCourses = computed(() => coursesOf(selectedDate.value).sort((a, b) => toMinute(a.start) - toMinute(b.start)))
function goCourse() { section.value = '学业'; studyTab.value = 'timetable' }

const selectedHours = computed(() => {
  let mins = 0
  dayTimed.value.forEach(e => mins += Math.max(0, toMinute(e.end) - toMinute(e.start)))
  return (mins / 60).toFixed(1)
})

const selectedLabel = computed(() => {
  const d = new Date(selectedDate.value + 'T00:00:00')
  return `${d.getMonth() + 1}月${d.getDate()}日 · ${DAY_LABELS[(d.getDay() + 6) % 7]}`
})

// 每周课表 → 当前周某天的课程事件（只读，点击跳转学业板块）
function coursesOf(iso) {
  const label = week.value.find(d => d.iso === iso)?.label
  if (!label) return []
  return timetable.value
    .filter(t => t.day === label && t.start && t.end)
    .map(t => ({ id: 'tt-' + t.id, kind: 'course', title: t.course, start: t.start, end: t.end, note: t.place || '' }))
}

function layoutsFor(iso) {
  const list = [...eventsOf(iso).filter(e => e.start), ...coursesOf(iso)]
  const laneEnd = []
  const laneOf = {}
  for (const ev of list) {
    const s = toMinute(ev.start), e = Math.max(toMinute(ev.end), s + 1)
    let lane = 0
    while (lane < laneEnd.length && laneEnd[lane] > s) lane++
    if (lane >= laneEnd.length) laneEnd.push(e); else laneEnd[lane] = e
    laneOf[ev.id] = lane
  }
  const maxLane = Math.max(1, ...Object.values(laneOf).map(l => l + 1))
  const w = 100 / maxLane
  return list.map(ev => {
    const s = Math.max(toMinute(ev.start), HOUR_START * 60)
    const e = Math.min(Math.max(toMinute(ev.end), toMinute(ev.start)), HOUR_END * 60)
    const lane = laneOf[ev.id] || 0
    return {
      ev,
      top: (s - HOUR_START * 60) * HOUR_PX / 60,
      height: Math.max(26, (e - s) * HOUR_PX / 60),
      left: lane * w,
      width: w - 1
    }
  })
}
function evStyle(l) {
  const c = l.ev.kind === 'course' ? '#60a5fa' : colorOf(l.ev.title)
  return { top: l.top + 'px', height: l.height + 'px', left: l.left + '%', width: l.width + '%', background: c + '33', borderColor: c }
}
function onEvClick(l) {
  if (l.ev.kind === 'course') { section.value = '学业'; studyTab.value = 'timetable' }
  else editEvent(l.ev)
}

function selectDate(d) { selectedDate.value = d.iso; hlDate.value = '' }
function shiftWeek(n) {
  const m = mondayOf(anchor.value); m.setDate(m.getDate() + 7 * n)
  anchor.value = m
  selectedDate.value = isoOf(m)
  hlDate.value = ''
}
function goToday() {
  const t = new Date(); anchor.value = mondayOf(t); selectedDate.value = isoOf(t)
  hlDate.value = ''
}

function addAt(d) { selectedDate.value = d.iso; openScheduleAdd() }

function openScheduleAdd() { schedEditing.value = null; schedModal.value = true }
function editEvent(ev) { schedEditing.value = { ...ev }; schedModal.value = true }

const schedSubmitting = ref(false)
async function saveSchedule(data) {
  if (schedSubmitting.value) return   // 防连点
  schedSubmitting.value = true
  try {
    if (data.id) {
      const updated = await api.scheduleUpdate(data.id, data)
      const i = events.value.findIndex(e => e.id === data.id)
      if (i >= 0) events.value[i] = updated
    } else {
      const created = await api.scheduleCreate(data)
      events.value.push(created)
    }
    schedModal.value = false
  } catch (e) {
    error.value = e.message
    if (e.message.includes('同名')) await loadSchedule()
    schedModal.value = false
  } finally {
    schedSubmitting.value = false
  }
}

async function deleteEvent(ev) {
  if (!confirm(`删除安排「${ev.title}」？`)) return
  try {
    await api.scheduleRemove(ev.id)
    events.value = events.value.filter(e => e.id !== ev.id)
  } catch (e) { error.value = '删除失败：' + e.message }
}

async function loadSchedule() {
  try {
    const d = await api.schedule()
    events.value = d.events || []
  } catch (e) { error.value = '日程加载失败：' + e.message }
}

/* ---------- To-do 清单 ---------- */
const todos = ref([])
const hlDate = ref('')          // 点击 to-do 定位后高亮的日期（手动选日期/切周时清除）
const toast = ref(null)         // { text, undoId } 打勾后的撤销条
let toastTimer = null

async function loadTodos() {
  try {
    const d = await api.todos()
    todos.value = d.items || []
  } catch (e) { error.value = 'To-do 加载失败：' + e.message }
}

function openTodoAdd() { todoEditing.value = null; todoModal.value = true }
function editTodo(t) { todoEditing.value = { ...t }; todoModal.value = true }

async function saveTodo(data) {
  try {
    if (data.id) {
      const updated = await api.todoUpdate(data.id, data)
      const i = todos.value.findIndex(t => t.id === data.id)
      if (i >= 0) todos.value[i] = updated
    } else {
      const created = await api.todoCreate(data)
      todos.value.push(created)
    }
    todoModal.value = false
  } catch (e) { error.value = e.message }
}

async function toggleTodo(t) {
  const next = !t.done
  try {
    const updated = await api.todoUpdate(t.id, { done: next })
    const i = todos.value.findIndex(x => x.id === t.id)
    if (i >= 0) todos.value[i] = updated
    if (next) {
      clearTimeout(toastTimer)
      toast.value = { text: `已完成「${t.title}」`, undoId: t.id }
      toastTimer = setTimeout(() => { toast.value = null }, 5000)
    }
  } catch (e) { error.value = e.message }
}

async function undoToast() {
  const id = toast.value?.undoId
  if (!id) return
  clearTimeout(toastTimer)
  toast.value = null
  try {
    const updated = await api.todoUpdate(id, { done: false })
    const i = todos.value.findIndex(x => x.id === id)
    if (i >= 0) todos.value[i] = updated
  } catch (e) { error.value = e.message }
}

async function deleteTodo(t) {
  if (!confirm(`删除 To-do「${t.title}」？`)) return
  try {
    await api.todoRemove(t.id)
    todos.value = todos.value.filter(x => x.id !== t.id)
  } catch (e) { error.value = '删除失败：' + e.message }
}

function locateTodo(t, date) {
  const iso = date || t.plan_date
  if (!iso) return
  const d = new Date(iso + 'T00:00:00')
  anchor.value = mondayOf(d)
  selectedDate.value = iso
  hlDate.value = iso   // 持续高亮，直到手动选其他日期或切周
}

/* 类别分组展示 + 临期提醒；清单始终包含未来所有周 */
const TODO_CATS = ['学业', '竞赛', '科研', '生活', '其他']
const todoGroups = computed(() => {
  const cats = [...new Set([...TODO_CATS, ...todos.value.map(t => t.category || '其他')])]
  return cats
    .map(cat => ({ cat, items: todos.value.filter(t => (t.category || '其他') === cat) }))
    .filter(g => g.items.length)
})

function todoFlag(t) {
  if (t.done) return null
  const today = isoOf(new Date())
  const d = t.deadline || t.plan_date
  if (!d) return null
  if (d < today) return { text: '已过期', cls: 'over' }
  if (d === today) return { text: '今天', cls: 'now' }
  const diff = Math.round((new Date(d) - new Date(today)) / 86400000)
  if (diff === 1) return { text: '明天', cls: 'now' }
  if (diff <= 7) return { text: diff + ' 天后', cls: '' }
  return null
}

/* 当日详细日程：上半部列出当天待做，再排时间 */
const dayTodos = computed(() => todos.value.filter(t => t.plan_date === selectedDate.value))

function addFromTodo(t) {
  schedEditing.value = { title: t.title, todo_id: t.id, category: t.category || '其他' }
  schedModal.value = true
}

const reminders = ref(null)
const KIND_LABELS = { task: '任务', course_task: '课程任务', exam: '考核', comp_point: '竞赛' }
const kindLabel = (k) => KIND_LABELS[k] || '其他'

const hasReminders = computed(() => {
  const r = reminders.value
  return !!(r && (r.overdue.length || r.today.length || r.upcoming.length))
})
const reminderGroups = computed(() => {
  const r = reminders.value
  if (!r) return []
  return [
    { key: 'overdue', label: '已逾期', cls: 'overdue', items: r.overdue },
    { key: 'today', label: '今天', cls: 'today', items: r.today },
    { key: 'upcoming', label: '未来 7 天', cls: 'upcoming', items: r.upcoming }
  ]
})

const doingTasks = computed(() => tasks.value
  .filter(t => t.board !== '时间线' && t.status === '进行中')
  .sort(sortFn)
)

/* ---------- hero 日期 ---------- */
const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
const todayWeek = computed(() => WEEKDAYS[new Date().getDay()])
const heroDay = computed(() => new Date().getDate())
const heroMonth = computed(() => new Date().getMonth() + 1)
const heroYear = computed(() => new Date().getFullYear())

const prioRank = (p) => (p || '').includes('高') ? 0 : (p || '').includes('中') ? 1 : 2
const sortFn = (a, b) => {
  const ad = a.due || '9999', bd = b.due || '9999'
  if (ad !== bd) return ad < bd ? -1 : 1
  return prioRank(a.priority) - prioRank(b.priority)
}

const isBoard = (s) => config.boards.includes(s)

const sectionTitle = computed(() => {
  if (section.value === 'overview') return '首页'
  if (section.value === 'all') return '全部任务'
  if (section.value === 'stats') return user.value?.is_admin ? '后台管理' : '我的统计'
  return section.value
})

const visible = computed(() => tasks.value
  .filter(t => t.board !== '时间线'
            && (!isBoard(section.value) || t.board === section.value)
            && (!filters.status || t.status === filters.status)
            && (!filters.priority || t.priority === filters.priority))
  .sort(sortFn)
)

const sectionSub = computed(() => {
  if (section.value === 'overview') return '任务总览 · 提醒 · 进行中'
  if (section.value === 'stats') return '登录情况 · 在线 · 模块访问量'
  if (section.value === '实习') return '公司 → 岗位 · 跟踪求职进度'
  if (section.value === '科研') return '研究项目 → 子任务'
  if (section.value === '考证') return '认证 → 子任务'
  const n = visible.value.length
  const doing = visible.value.filter(t => t.status === '进行中').length
  const todo = visible.value.filter(t => t.status === '未开始').length
  return `共 ${n} 项 · 未开始 ${todo} · 进行中 ${doing}`
})

const boardColumns = computed(() => config.statuses.map(s => ({
  status: s,
  items: visible.value.filter(t => t.status === s)
})))

async function loadConfig() {
  try { Object.assign(config, await api.config()) } catch (e) { /* ignore */ }
}
async function loadReminders() {
  try {
    reminders.value = await api.reminders()
  } catch (e) { /* 提醒加载失败不阻塞 */ }
}
async function reload() {
  loading.value = true; error.value = ''
  try {
    tasks.value = await api.list()
    stats.value = await api.stats()
    await loadReminders()
    await loadSchedule()
    await loadTodos()
    await loadCompetitions()
    await loadStudy()
    if (isProjectBoard(section.value)) await projectBoard.value?.reload()
  } catch (e) { error.value = '加载失败：' + e.message }
  finally { loading.value = false }
}

function openNew() { editing.value = { id: null }; modal.value = true }
function openEdit(t) { editing.value = { ...t }; modal.value = true }

const taskSubmitting = ref(false)
async function saveTask(data) {
  if (taskSubmitting.value) return   // 防连点
  taskSubmitting.value = true
  try {
    if (data.id) {
      const updated = await api.update(data.id, data)
      const i = tasks.value.findIndex(t => t.id === data.id)
      if (i >= 0) tasks.value[i] = updated
    } else {
      const created = await api.create(data)
      tasks.value.push(created)
    }
    modal.value = false
    stats.value = await api.stats()
  } catch (e) {
    error.value = e.message
    if (e.message.includes('同名')) tasks.value = await api.list()
    modal.value = false
  } finally {
    taskSubmitting.value = false
  }
}

async function setStatus(task, status) {
  try {
    const updated = await api.update(task.id, { status })
    const i = tasks.value.findIndex(t => t.id === task.id)
    if (i >= 0) tasks.value[i] = updated
    stats.value = await api.stats()
  } catch (e) { error.value = '更新失败：' + e.message }
}

async function removeTask(task) {
  if (!confirm(`删除任务「${task.title}」？`)) return
  try {
    await api.remove(task.id)
    tasks.value = tasks.value.filter(t => t.id !== task.id)
    stats.value = await api.stats()
  } catch (e) { error.value = '删除失败：' + e.message }
}

onMounted(() => {
  syncDevice()
  window.addEventListener('resize', syncDevice)
  // 登录态校验延迟到开屏结束（onSplashDone → onMountedAuth）；
  // 若开屏组件因某种原因未触发 done，这里兜底不再执行。
})

async function onMountedAuth() {
  try {
    const res = await api.authMe()
    user.value = res.user
  } catch (e) {
    user.value = null
  }
  authLoading.value = false
  if (user.value) {
    await loadConfig()
    await reload()
  }
}

watch(section, (s) => {
  moreOpen.value = false
  if (!user.value || !TRACKABLE.includes(s)) return
  api.track({ module: trackName(s), device: device.value }).catch(() => {})
})
</script>

<style scoped>
@import './styles/desktop.css';
@import './styles/tablet.css';
@import './styles/mobile.css';
</style>
