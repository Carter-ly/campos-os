# -*- coding: utf-8 -*-
"""Task + stats REST endpoints (backed by local SQLite, per user)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import auth, config, db
from ..models import TaskCreate, TaskIn

router = APIRouter(prefix="/api", tags=["tasks"])


def _task_dict(row) -> dict:
    d = db.row_to_dict(row)
    return {
        "id": str(d["id"]),
        "title": d["title"],
        "board": d["board"],
        "status": d["status"],
        "priority": d["priority"],
        "type": d["type"],
        "due": d["due"],
        "note": d["note"],
        "created_time": d["created_time"],
        "last_edited_time": d["updated_time"],
    }


@router.get("/config")
def get_config():
    return {
        "boards": config.BOARDS,
        "statuses": config.STATUSES,
        "priorities": config.PRIORITIES,
        "types": config.TYPES,
    }


@router.get("/tasks")
def list_tasks(board: Optional[str] = Query(None), status: Optional[str] = Query(None),
               priority: Optional[str] = Query(None), type: Optional[str] = Query(None),
               user: dict = Depends(auth.get_current_user)):
    sql = "SELECT * FROM tasks WHERE user_id = ?"
    params = [user["id"]]
    if board:
        sql += " AND board = ?"; params.append(board)
    if status:
        sql += " AND status = ?"; params.append(status)
    if priority:
        sql += " AND priority = ?"; params.append(priority)
    if type:
        sql += " AND type = ?"; params.append(type)
    sql += " ORDER BY (due IS NULL), due, id"
    with db.get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_task_dict(r) for r in rows]


@router.post("/tasks")
def create_task(task: TaskCreate, user: dict = Depends(auth.get_current_user)):
    data = task.model_dump(exclude_none=True)
    title = (data.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="任务标题不能为空")
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM tasks WHERE user_id = ? AND title = ?", (user["id"], title)
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="已存在同名任务，无需重复添加")
        now = db._now()
        cur = conn.execute(
            "INSERT INTO tasks (user_id, title, board, status, priority, type, due, note, created_time, updated_time) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, data.get("board"), data.get("status", "未开始"), data.get("priority"),
             data.get("type"), data.get("due"), data.get("note"), now, now),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _task_dict(row)


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, task: TaskIn, user: dict = Depends(auth.get_current_user)):
    data = task.model_dump(exclude_unset=True, exclude_none=True)
    fields = {k: data[k] for k in ("title", "board", "status", "priority", "type", "due", "note") if k in data}
    if not fields:
        return _get_task(task_id, user)
    sets = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values()) + [db._now(), task_id, user["id"]]
    with db.get_conn() as conn:
        cur = conn.execute(
            f"UPDATE tasks SET {sets}, updated_time = ? WHERE id = ? AND user_id = ?", vals
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="任务不存在")
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _task_dict(row)


def _get_task(task_id: int, user: dict):
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _task_dict(row)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"ok": True, "id": str(task_id)}


@router.get("/stats")
def stats(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT status, board FROM tasks WHERE user_id = ?", (user["id"],)
        ).fetchall()
    by_status, by_board = {}, {}
    for r in rows:
        s = r["status"] or "未分类"
        b = r["board"] or "未分类"
        by_status[s] = by_status.get(s, 0) + 1
        by_board[b] = by_board.get(b, 0) + 1
    return {"total": len(rows), "by_status": by_status, "by_board": by_board}
