# -*- coding: utf-8 -*-
"""提醒：汇总当前用户的任务 / 课程任务 / 考核 / 竞赛阶段的截止日期。"""
from datetime import date, timedelta

from fastapi import APIRouter, Depends

from .. import auth, db

router = APIRouter(prefix="/api", tags=["reminders"])


def _iso(d: date) -> str:
    return d.isoformat()


@router.get("/reminders")
def reminders(user: dict = Depends(auth.get_current_user)):
    today = date.today()
    horizon = today + timedelta(days=7)

    out = {"overdue": [], "today": [], "upcoming": [], "count": {}}

    def bucket(due: str, item: dict):
        if not due:
            return
        if due < _iso(today):
            out["overdue"].append(item)
        elif due == _iso(today):
            out["today"].append(item)
        elif due <= _iso(horizon):
            out["upcoming"].append(item)

    with db.get_conn() as conn:
        # 任务（未完成/未搁置）
        for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND due IS NOT NULL "
            "AND status NOT IN ('已完成','已搁置')",
            (user["id"],),
        ).fetchall():
            d = db.row_to_dict(r)
            bucket(d["due"], {
                "key": f"task-{d['id']}", "kind": "task", "title": d["title"],
                "subtitle": d.get("board") or "", "date": d["due"],
            })
        # 课程任务（未完成）
        for r in conn.execute(
            "SELECT * FROM course_tasks WHERE user_id = ? AND due IS NOT NULL AND done = 0",
            (user["id"],),
        ).fetchall():
            d = db.row_to_dict(r)
            bucket(d["due"], {
                "key": f"ct-{d['id']}", "kind": "course_task", "title": d["name"],
                "subtitle": d.get("course") or "", "date": d["due"],
            })
        # 课程考核
        for r in conn.execute(
            "SELECT * FROM exams WHERE user_id = ? AND date IS NOT NULL", (user["id"],)
        ).fetchall():
            d = db.row_to_dict(r)
            sub = " ".join(x for x in (d.get("course") or "", d.get("type") or "") if x)
            bucket(d["date"], {
                "key": f"exam-{d['id']}", "kind": "exam", "title": d["name"],
                "subtitle": sub, "date": d["date"],
            })
        # 竞赛阶段
        for r in conn.execute(
            "SELECT p.*, c.name AS comp_name FROM comp_points p "
            "JOIN competitions c ON c.id = p.comp_id "
            "WHERE p.user_id = ? AND p.date IS NOT NULL",
            (user["id"],),
        ).fetchall():
            d = db.row_to_dict(r)
            bucket(d["date"], {
                "key": f"point-{d['id']}", "kind": "comp_point",
                "title": d.get("name") or d.get("stage") or "",
                "subtitle": d.get("comp_name") or "", "date": d["date"],
            })

    for k in ("overdue", "today", "upcoming"):
        out[k].sort(key=lambda x: x["date"])
        out["count"][k] = len(out[k])
    return out
