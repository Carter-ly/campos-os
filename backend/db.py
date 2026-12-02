# -*- coding: utf-8 -*-
"""SQLite storage layer for campus-os.

Single-file local database, no external services. Every business table carries
a user_id so each account only sees its own data.
"""
import sqlite3
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_admin      INTEGER DEFAULT 0,
    created_at    TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    token         TEXT PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at    TEXT,
    last_activity TEXT
);

CREATE TABLE IF NOT EXISTS login_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module     TEXT NOT NULL,
    device     TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    title       TEXT NOT NULL,
    board       TEXT,
    status      TEXT DEFAULT '未开始',
    priority    TEXT,
    type        TEXT,
    due         TEXT,
    note        TEXT,
    created_time TEXT,
    updated_time TEXT
);

CREATE TABLE IF NOT EXISTS competitions (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name    TEXT NOT NULL,
    status  TEXT,
    signup  TEXT,
    match   TEXT,
    note    TEXT
);

CREATE TABLE IF NOT EXISTS comp_points (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    comp_id INTEGER NOT NULL REFERENCES competitions(id) ON DELETE CASCADE,
    name    TEXT,
    stage   TEXT,
    date    TEXT,
    status  TEXT DEFAULT '未开始'
);

CREATE TABLE IF NOT EXISTS courses (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name    TEXT NOT NULL,
    UNIQUE(user_id, name)
);

CREATE TABLE IF NOT EXISTS timetable (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    course  TEXT NOT NULL,
    day     TEXT,
    start   TEXT,
    end     TEXT,
    place   TEXT,
    note    TEXT
);

CREATE TABLE IF NOT EXISTS course_tasks (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name    TEXT NOT NULL,
    course  TEXT,
    due     TEXT,
    done    INTEGER DEFAULT 0,
    note    TEXT
);

CREATE TABLE IF NOT EXISTS exams (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name    TEXT NOT NULL,
    course  TEXT,
    type    TEXT,
    date    TEXT,
    note    TEXT
);

CREATE TABLE IF NOT EXISTS schedule (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    date    TEXT NOT NULL,
    start   TEXT,
    end     TEXT,
    title   TEXT NOT NULL,
    note    TEXT,
    category TEXT,
    todo_id INTEGER
);

CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    title      TEXT NOT NULL,
    plan_date  TEXT,
    deadline   TEXT,
    done       INTEGER DEFAULT 0,
    category   TEXT DEFAULT '其他',
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS projects (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    board   TEXT NOT NULL,
    name    TEXT NOT NULL,
    UNIQUE(user_id, board, name)
);

CREATE TABLE IF NOT EXISTS project_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    status     TEXT NOT NULL,
    due        TEXT,
    note       TEXT,
    UNIQUE(project_id, name)
);

CREATE INDEX IF NOT EXISTS idx_projects_board ON projects(board);
CREATE INDEX IF NOT EXISTS idx_project_items_project ON project_items(project_id);
CREATE INDEX IF NOT EXISTS idx_tasks_board ON tasks(board);
CREATE INDEX IF NOT EXISTS idx_comp_points_comp ON comp_points(comp_id);
CREATE INDEX IF NOT EXISTS idx_schedule_date ON schedule(date);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_events_user_time ON events(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_events_module_time ON events(module, created_at);
CREATE INDEX IF NOT EXISTS idx_login_log_user ON login_log(user_id, created_at);
"""

# 需要按用户隔离的业务表（v2 迁移时补 user_id 列并回填）
USER_TABLES = [
    "tasks", "competitions", "comp_points", "courses", "timetable",
    "course_tasks", "exams", "schedule", "todos", "projects", "project_items",
]

SCHEMA_VERSION = 2


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _cols(conn, table: str) -> list:
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def _get_version(conn) -> int:
    if not table_exists(conn, "meta"):
        return 1
    row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    return int(row["value"]) if row else 1


def _set_version(conn, version: int) -> None:
    conn.execute(
        "INSERT INTO meta (key, value) VALUES ('schema_version', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (str(version),),
    )


def _admin_id(conn) -> int:
    row = conn.execute("SELECT id FROM users WHERE is_admin = 1 ORDER BY id LIMIT 1").fetchone()
    return row["id"] if row else 0


def _migrate_v2(conn) -> None:
    """老库升级：业务表补 user_id，历史数据归属管理员，修正课程/项目唯一约束。"""
    admin_id = _admin_id(conn)

    for table in USER_TABLES:
        if "user_id" not in _cols(conn, table):
            conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
        conn.execute(f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL", (admin_id,))
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_user ON {table}(user_id)")

    # 课程：name 原为全局唯一，需改为 (user_id, name) 唯一
    if not _has_unique_on(conn, "courses", ["user_id", "name"]):
        conn.execute("ALTER TABLE courses RENAME TO courses_old")
        conn.execute(
            "CREATE TABLE courses (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
            "name TEXT NOT NULL, UNIQUE(user_id, name))"
        )
        conn.execute(
            "INSERT INTO courses (id, user_id, name) "
            "SELECT id, COALESCE(user_id, ?), name FROM courses_old", (admin_id,)
        )
        conn.execute("DROP TABLE courses_old")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_courses_user ON courses(user_id)")

    # 项目：原 UNIQUE(board, name) 改为 (user_id, board, name)
    if not _has_unique_on(conn, "projects", ["user_id", "board", "name"]):
        # 关闭 legacy 改写：SQLite 默认会把其他表指向 projects 的外键
        # 自动改写成 projects_old，DROP 之后外键悬空（写入报 no such table）。
        conn.execute("PRAGMA legacy_alter_table = ON")
        conn.execute("ALTER TABLE projects RENAME TO projects_old")
        conn.execute(
            "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
            "board TEXT NOT NULL, name TEXT NOT NULL, UNIQUE(user_id, board, name))"
        )
        conn.execute(
            "INSERT INTO projects (id, user_id, board, name) "
            "SELECT id, COALESCE(user_id, ?), board, name FROM projects_old", (admin_id,)
        )
        conn.execute("DROP TABLE projects_old")
        conn.execute("PRAGMA legacy_alter_table = OFF")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_board ON projects(board)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id)")


def _repair_dangling_fks(conn) -> None:
    """修复 RENAME + DROP 迁移遗留的外键指向（project_items -> projects_old）。"""
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'project_items'"
    ).fetchone()
    if not row or not row["sql"] or "projects_old" not in row["sql"]:
        return
    conn.execute("ALTER TABLE project_items RENAME TO project_items_old")
    conn.execute(
        "CREATE TABLE project_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
        "project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE, "
        "name TEXT NOT NULL, status TEXT NOT NULL, due TEXT, note TEXT, "
        "UNIQUE(project_id, name))"
    )
    conn.execute(
        "INSERT INTO project_items (id, user_id, project_id, name, status, due, note) "
        "SELECT id, user_id, project_id, name, status, due, note FROM project_items_old"
    )
    conn.execute("DROP TABLE project_items_old")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_project_items_project ON project_items(project_id)"
    )


def _has_unique_on(conn, table: str, columns: list) -> bool:
    """判断表上是否已有与给定列完全一致的唯一索引。"""
    for idx in conn.execute(f"PRAGMA index_list({table})").fetchall():
        if not idx["unique"]:
            continue
        name = idx["name"]
        cols = [r[2] for r in conn.execute(f"PRAGMA index_info({name})").fetchall()]
        if cols == columns:
            return True
    return False


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        # 轻量迁移：老库补列
        for table, col, ddl in (
            ("todos", "category", "TEXT DEFAULT '其他'"),
            ("schedule", "category", "TEXT"),
            ("schedule", "todo_id", "INTEGER"),
            ("comp_points", "status", "TEXT DEFAULT '未开始'"),
        ):
            if table_exists(conn, table) and col not in _cols(conn, table):
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        conn.execute("UPDATE tasks SET board = '竞赛' WHERE board = '竞赛情况'")

        if _get_version(conn) < SCHEMA_VERSION:
            _migrate_v2(conn)
            _set_version(conn, SCHEMA_VERSION)

        # 修复历史迁移遗留的悬空外键（幂等，仅命中时重建 project_items）
        _repair_dangling_fks(conn)


def row_to_dict(row: sqlite3.Row) -> dict:
    return {k: row[k] for k in row.keys()}


def backfill_owner(admin_id: int) -> None:
    """把无归属（NULL/0）的历史数据归到管理员账号，幂等。"""
    if not admin_id:
        return
    with get_conn() as conn:
        for table in USER_TABLES:
            if "user_id" in _cols(conn, table):
                conn.execute(
                    f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL OR user_id = 0",
                    (admin_id,),
                )


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    cur = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    )
    return cur.fetchone() is not None
