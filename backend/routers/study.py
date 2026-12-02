# -*- coding: utf-8 -*-
"""学业板块：课程表 / 课程任务 / 课程考核 三库 CRUD（按用户隔离）。"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel

from .. import auth, config, db

router = APIRouter(prefix="/api/study", tags=["study"])


class CourseCreate(BaseModel):
    name: str


class TimetableIn(BaseModel):
    course: Optional[str] = None
    day: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    place: Optional[str] = None
    note: Optional[str] = None


class TimetableCreate(TimetableIn):
    course: str


class CourseTaskIn(BaseModel):
    name: Optional[str] = None
    course: Optional[str] = None
    due: Optional[str] = None
    done: Optional[bool] = None
    note: Optional[str] = None


class CourseTaskCreate(CourseTaskIn):
    name: str


class ExamIn(BaseModel):
    name: Optional[str] = None
    course: Optional[str] = None
    type: Optional[str] = None
    date: Optional[str] = None
    note: Optional[str] = None


class ExamCreate(ExamIn):
    name: str


def _check_day(day):
    if day and day not in config.WEEKDAYS:
        raise HTTPException(status_code=400, detail="星期无效")


def _check_type(t):
    if t and t not in config.EXAM_TYPES:
        raise HTTPException(status_code=400, detail="考核类型无效")


# ---------------- 课程 ----------------
@router.get("/courses")
def list_courses(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM courses WHERE user_id = ? ORDER BY name", (user["id"],)
        ).fetchall()
    items = [db.row_to_dict(r) for r in rows]
    for item in items:
        item["id"] = str(item["id"])
    return {"items": items}


@router.post("/courses")
def create_course(it: CourseCreate, user: dict = Depends(auth.get_current_user)):
    name = it.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请填写课程名称")
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM courses WHERE user_id = ? AND name = ?", (user["id"], name)
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="该课程已存在，无需重复添加")
        cur = conn.execute(
            "INSERT INTO courses (user_id, name) VALUES (?, ?)", (user["id"], name)
        )
        row = conn.execute("SELECT * FROM courses WHERE id = ?", (cur.lastrowid,)).fetchone()
    item = db.row_to_dict(row)
    item["id"] = str(item["id"])
    return item


# ---------------- 📅 课程表 ----------------
@router.get("/timetable")
def list_timetable(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM timetable WHERE user_id = ?", (user["id"],)
        ).fetchall()
    order = {d: i for i, d in enumerate(config.WEEKDAYS)}
    items = [db.row_to_dict(r) for r in rows]
    items.sort(key=lambda e: (order.get(e.get("day") or "", 9), e.get("start") or ""))
    for it in items:
        it["id"] = str(it["id"])
    return {"items": items}


@router.post("/timetable")
def create_timetable(it: TimetableCreate, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_none=True)
    _check_day(data.get("day"))
    course = (data.get("course") or "").strip()
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM timetable WHERE user_id = ? AND course = ? AND day = ? AND start = ?",
            (user["id"], course, data.get("day"), data.get("start")),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="该课程同一时段已存在，无需重复添加")
        cur = conn.execute(
            "INSERT INTO timetable (user_id, course, day, start, end, place, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], course, data.get("day"), data.get("start"), data.get("end"),
             data.get("place"), data.get("note")),
        )
        row = conn.execute("SELECT * FROM timetable WHERE id = ?", (cur.lastrowid,)).fetchone()
    d = db.row_to_dict(row); d["id"] = str(d["id"])
    return d


@router.patch("/timetable/{item_id}")
def update_timetable(item_id: int, it: TimetableIn, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_unset=True, exclude_none=True)
    _check_day(data.get("day"))
    _update("timetable", item_id, data, ("course", "day", "start", "end", "place", "note"), user["id"])
    return _get("timetable", item_id, user["id"])


@router.delete("/timetable/{item_id}")
def delete_timetable(item_id: int, user: dict = Depends(auth.get_current_user)):
    return _delete("timetable", item_id, user["id"])


# ---------------- 📚 课程任务 ----------------
@router.get("/course-tasks")
def list_course_tasks(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM course_tasks WHERE user_id = ?", (user["id"],)
        ).fetchall()
    items = [db.row_to_dict(r) for r in rows]
    for t in items:
        t["id"] = str(t["id"])
        t["done"] = bool(t["done"])
    items.sort(key=lambda e: (e.get("course") or "", e.get("due") or "9999", e.get("name") or ""))
    return {"items": items}


@router.post("/course-tasks")
def create_course_task(it: CourseTaskCreate, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_none=True)
    name = (data.get("name") or "").strip()
    course = (data.get("course") or "").strip()
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM course_tasks WHERE user_id = ? AND course = ? AND name = ?",
            (user["id"], course, name),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="该课程下已存在同名任务，无需重复添加")
        cur = conn.execute(
            "INSERT INTO course_tasks (user_id, name, course, due, done, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, course, data.get("due"), int(bool(data.get("done"))), data.get("note")),
        )
        row = conn.execute("SELECT * FROM course_tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    d = db.row_to_dict(row); d["id"] = str(d["id"]); d["done"] = bool(d["done"])
    return d


@router.patch("/course-tasks/{item_id}")
def update_course_task(item_id: int, it: CourseTaskIn, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_unset=True, exclude_none=True)
    if "done" in data:
        data["done"] = int(bool(data["done"]))
    _update("course_tasks", item_id, data, ("name", "course", "due", "done", "note"), user["id"])
    d = _get("course_tasks", item_id, user["id"])
    d["done"] = bool(d["done"])
    return d


@router.delete("/course-tasks/{item_id}")
def delete_course_task(item_id: int, user: dict = Depends(auth.get_current_user)):
    return _delete("course_tasks", item_id, user["id"])


# ---------------- 📝 课程考核 ----------------
@router.get("/exams")
def list_exams(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM exams WHERE user_id = ?", (user["id"],)
        ).fetchall()
    items = [db.row_to_dict(r) for r in rows]
    for e in items:
        e["id"] = str(e["id"])
    items.sort(key=lambda e: e.get("date") or "9999")
    return {"items": items}


@router.post("/exams")
def create_exam(it: ExamCreate, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_none=True)
    _check_type(data.get("type"))
    name = (data.get("name") or "").strip()
    course = (data.get("course") or "").strip()
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM exams WHERE user_id = ? AND course = ? AND name = ? AND date = ?",
            (user["id"], course, name, data.get("date")),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="该课程已存在同名同日的考核，无需重复添加")
        cur = conn.execute(
            "INSERT INTO exams (user_id, name, course, type, date, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, course, data.get("type"), data.get("date"), data.get("note")),
        )
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (cur.lastrowid,)).fetchone()
    d = db.row_to_dict(row); d["id"] = str(d["id"])
    return d


@router.patch("/exams/{item_id}")
def update_exam(item_id: int, it: ExamIn, user: dict = Depends(auth.get_current_user)):
    data = it.model_dump(exclude_unset=True, exclude_none=True)
    _check_type(data.get("type"))
    _update("exams", item_id, data, ("name", "course", "type", "date", "note"), user["id"])
    return _get("exams", item_id, user["id"])


@router.delete("/exams/{item_id}")
def delete_exam(item_id: int, user: dict = Depends(auth.get_current_user)):
    return _delete("exams", item_id, user["id"])


# ---------------- shared helpers ----------------
def _update(table: str, item_id: int, data: dict, allowed, user_id: int) -> None:
    fields = {k: data[k] for k in allowed if k in data}
    if not fields:
        return
    sets = ", ".join(f"{k} = ?" for k in fields)
    with db.get_conn() as conn:
        cur = conn.execute(
            f"UPDATE {table} SET {sets} WHERE id = ? AND user_id = ?",
            list(fields.values()) + [item_id, user_id],
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="记录不存在")


def _get(table: str, item_id: int, user_id: int) -> dict:
    with db.get_conn() as conn:
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND user_id = ?", (item_id, user_id)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    d = db.row_to_dict(row); d["id"] = str(d["id"])
    return d


def _delete(table: str, item_id: int, user_id: int) -> dict:
    with db.get_conn() as conn:
        cur = conn.execute(
            f"DELETE FROM {table} WHERE id = ? AND user_id = ?", (item_id, user_id)
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True, "id": str(item_id)}
