# -*- coding: utf-8 -*-
"""每日日程：按用户隔离存储。"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import auth, db

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


class ScheduleCreate(BaseModel):
    date: str
    start: Optional[str] = None
    end: Optional[str] = None
    title: str
    note: Optional[str] = None
    category: Optional[str] = None
    todo_id: Optional[int] = None


class ScheduleIn(BaseModel):
    date: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    title: Optional[str] = None
    note: Optional[str] = None
    category: Optional[str] = None
    todo_id: Optional[int] = None


def _normalize_time(data: dict) -> dict:
    """开始/结束需成对填写，或都留空表示『时间未定』（只记某天）。"""
    s = (data.get("start") or "").strip()
    e = (data.get("end") or "").strip()
    if bool(s) != bool(e):
        raise HTTPException(status_code=400, detail="开始和结束时间需成对填写，或都留空表示时间未定")
    if s and e and e <= s:
        raise HTTPException(status_code=400, detail="结束时间需晚于开始时间")
    data["start"] = s
    data["end"] = e
    return data


def _check_dup(conn, user_id: int, date: str, start: str, title: str, exclude_id: int = 0):
    row = conn.execute(
        "SELECT id FROM schedule WHERE user_id = ? AND date = ? AND start = ? AND title = ? AND id != ?",
        (user_id, date, start, title, exclude_id),
    ).fetchone()
    if row:
        raise HTTPException(status_code=409, detail="该时间已存在同名安排，无需重复添加")


def _get(ev_id: int, user_id: int) -> dict:
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM schedule WHERE id = ? AND user_id = ?", (ev_id, user_id)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    d = db.row_to_dict(row)
    d["id"] = str(d["id"])
    return d


@router.get("")
def list_schedule(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM schedule WHERE user_id = ? ORDER BY date, COALESCE(start, ''), id",
            (user["id"],),
        ).fetchall()
    events = []
    for r in rows:
        d = db.row_to_dict(r)
        d["id"] = str(d["id"])
        events.append(d)
    return {"events": events}


@router.post("")
def create_schedule(ev: ScheduleCreate, user: dict = Depends(auth.get_current_user)):
    data = _normalize_time(ev.model_dump(exclude_none=True))
    title = (data.get("title") or "").strip()
    with db.get_conn() as conn:
        _check_dup(conn, user["id"], data["date"], data["start"], title)
        cur = conn.execute(
            "INSERT INTO schedule (user_id, date, start, end, title, note, category, todo_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], data["date"], data["start"], data["end"], title,
             data.get("note"), data.get("category"), data.get("todo_id")),
        )
        ev_id = cur.lastrowid
    return _get(ev_id, user["id"])


@router.patch("/{ev_id}")
def update_schedule(ev_id: int, ev: ScheduleIn, user: dict = Depends(auth.get_current_user)):
    data = ev.model_dump(exclude_unset=True, exclude_none=True)
    old = _get(ev_id, user["id"])
    merged = {**old, **data}
    if "start" in data or "end" in data:
        _normalize_time(merged)
    if "title" in data:
        merged["title"] = (merged["title"] or "").strip()
    fields = {k: merged[k] for k in ("date", "start", "end", "title", "note", "category", "todo_id") if k in data}
    if fields:
        with db.get_conn() as conn:
            _check_dup(conn, user["id"], merged["date"], merged["start"], merged["title"], exclude_id=ev_id)
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                f"UPDATE schedule SET {sets} WHERE id = ? AND user_id = ?",
                list(fields.values()) + [ev_id, user["id"]],
            )
    return _get(ev_id, user["id"])


@router.delete("/{ev_id}")
def delete_schedule(ev_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM schedule WHERE id = ? AND user_id = ?", (ev_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True, "id": str(ev_id)}
