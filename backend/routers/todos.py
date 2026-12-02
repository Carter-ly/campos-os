# -*- coding: utf-8 -*-
"""首页轻量 To-do 清单：打勾完成/撤回，可设『哪天做』和 DDL（按用户隔离）。"""
import datetime as dt
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import auth, db

router = APIRouter(prefix="/api/todos", tags=["todos"])


class TodoIn(BaseModel):
    title: Optional[str] = None
    plan_date: Optional[str] = None
    deadline: Optional[str] = None
    done: Optional[bool] = None
    category: Optional[str] = None


def _row(r) -> dict:
    d = db.row_to_dict(r)
    d["id"] = str(d["id"])
    d["done"] = bool(d["done"])
    return d


def _get(todo_id: int, user_id: int) -> dict:
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM todos WHERE id = ? AND user_id = ?", (todo_id, user_id)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return _row(row)


@router.get("")
def list_todos(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM todos WHERE user_id = ? ORDER BY done, COALESCE(plan_date, deadline, '9999'), id",
            (user["id"],),
        ).fetchall()
    return {"items": [_row(r) for r in rows]}


@router.post("")
def create_todo(todo: TodoIn, user: dict = Depends(auth.get_current_user)):
    title = (todo.title or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    with db.get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO todos (user_id, title, plan_date, deadline, done, category, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?, ?)",
            (user["id"], title, todo.plan_date, todo.deadline,
             todo.category or "其他", dt.date.today().isoformat()),
        )
        todo_id = cur.lastrowid
    return _get(todo_id, user["id"])


@router.patch("/{todo_id}")
def update_todo(todo_id: int, todo: TodoIn, user: dict = Depends(auth.get_current_user)):
    _get(todo_id, user["id"])
    data = todo.model_dump(exclude_unset=True)
    if not data:
        return _get(todo_id, user["id"])
    if "title" in data:
        data["title"] = (data["title"] or "").strip()
        if not data["title"]:
            raise HTTPException(status_code=400, detail="标题不能为空")
    if "done" in data:
        data["done"] = 1 if data["done"] else 0
    with db.get_conn() as conn:
        sets = ", ".join(f"{k} = ?" for k in data)
        conn.execute(
            f"UPDATE todos SET {sets} WHERE id = ? AND user_id = ?",
            list(data.values()) + [todo_id, user["id"]],
        )
    return _get(todo_id, user["id"])


@router.delete("/{todo_id}")
def delete_todo(todo_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM todos WHERE id = ? AND user_id = ?", (todo_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True, "id": str(todo_id)}
