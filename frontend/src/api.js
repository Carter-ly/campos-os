const BASE = '/api'

let unauthorizedHandler = null
export function onUnauthorized(fn) { unauthorizedHandler = fn }

async function http(method, path, body) {
  const res = await fetch(BASE + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: body ? JSON.stringify(body) : undefined
  })
  if (!res.ok) {
    let detail = res.statusText
    try { detail = (await res.json()).detail || detail } catch (e) {}
    if (res.status === 401 && unauthorizedHandler) unauthorizedHandler()
    const err = new Error(detail)
    err.status = res.status
    throw err
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  config: () => http('GET', '/config'),
  stats: () => http('GET', '/stats'),
  reminders: () => http('GET', '/reminders'),
  schedule: () => http('GET', '/schedule'),
  scheduleCreate: (d) => http('POST', '/schedule', d),
  scheduleUpdate: (id, d) => http('PATCH', '/schedule/' + id, d),
  scheduleRemove: (id) => http('DELETE', '/schedule/' + id),
  todos: () => http('GET', '/todos'),
  todoCreate: (d) => http('POST', '/todos', d),
  todoUpdate: (id, d) => http('PATCH', '/todos/' + id, d),
  todoRemove: (id) => http('DELETE', '/todos/' + id),
  list: (filters = {}) => {
    const q = new URLSearchParams()
    Object.entries(filters).forEach(([k, v]) => { if (v) q.append(k, v) })
    const qs = q.toString()
    return http('GET', '/tasks' + (qs ? '?' + qs : ''))
  },
  create: (task) => http('POST', '/tasks', task),
  update: (id, patch) => http('PATCH', '/tasks/' + id, patch),
  remove: (id) => http('DELETE', '/tasks/' + id),
  competitions: () => http('GET', '/competitions'),
  compCreate: (ev) => http('POST', '/competitions', ev),
  compUpdate: (id, patch) => http('PATCH', '/competitions/' + id, patch),
  compRemove: (id) => http('DELETE', '/competitions/' + id),
  compPoint: (cid, data) => http('POST', '/competitions/' + cid + '/points', data),
  compPointUpdate: (pid, patch) => http('PATCH', '/competitions/points/' + pid, patch),
  compPointRemove: (pid) => http('DELETE', '/competitions/points/' + pid),
  studyCourses: () => http('GET', '/study/courses'),
  studyCourseCreate: (d) => http('POST', '/study/courses', d),
  studyTimetable: () => http('GET', '/study/timetable'),
  studyTimetableCreate: (d) => http('POST', '/study/timetable', d),
  studyTimetableUpdate: (id, d) => http('PATCH', '/study/timetable/' + id, d),
  studyTimetableRemove: (id) => http('DELETE', '/study/timetable/' + id),
  studyTasks: () => http('GET', '/study/course-tasks'),
  studyTaskCreate: (d) => http('POST', '/study/course-tasks', d),
  studyTaskUpdate: (id, d) => http('PATCH', '/study/course-tasks/' + id, d),
  studyTaskRemove: (id) => http('DELETE', '/study/course-tasks/' + id),
  studyExams: () => http('GET', '/study/exams'),
  studyExamCreate: (d) => http('POST', '/study/exams', d),
  studyExamUpdate: (id, d) => http('PATCH', '/study/exams/' + id, d),
  studyExamRemove: (id) => http('DELETE', '/study/exams/' + id),
  // 实习 / 科研 / 考证：项目制
  projects: (board) => http('GET', '/projects?board=' + encodeURIComponent(board)),
  projectCreate: (d) => http('POST', '/projects', d),
  projectUpdate: (id, d) => http('PATCH', '/projects/' + id, d),
  projectRemove: (id) => http('DELETE', '/projects/' + id),
  projectItemCreate: (pid, d) => http('POST', '/projects/' + pid + '/items', d),
  projectItemUpdate: (id, d) => http('PATCH', '/projects/items/' + id, d),
  projectItemRemove: (id) => http('DELETE', '/projects/items/' + id),
  // 账号
  authMe: () => http('GET', '/auth/me'),
  register: (d) => http('POST', '/auth/register', d),
  login: (d) => http('POST', '/auth/login', d),
  logout: () => http('POST', '/auth/logout'),
  // 统计
  track: (d) => http('POST', '/track', d),
  myStats: () => http('GET', '/stats/me'),
  adminStats: (range = 'week') => http('GET', '/admin/stats?range=' + range)
}
