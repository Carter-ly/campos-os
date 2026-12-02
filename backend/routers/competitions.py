# -*- coding: utf-8 -*-
"""Competitions endpoints: competition tracking + stages (per user)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import auth, config, db

router = APIRouter(prefix="/api/competitions", tags=["competitions"])


class CompCreate(BaseModel):
    name: str
    status: Optional[str] = None
    signup: Optional[str] = None   # 报名截止
    match: Optional[str] = None    # 比赛日期
    note: Optional[str] = None


class CompIn(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    signup: Optional[str] = None
    match: Optional[str] = None
    note: Optional[str] = None


class PointIn(BaseModel):
    name: Optional[str] = None
    stage: Optional[str] = None
    date: Optional[str] = None
    status: Optional[str] = None


class PointCreate(PointIn):
    pass


def _normalize(data: dict) -> dict:
    if data.get("status") and data["status"] not in config.COMP_STATUSES:
        raise HTTPException(status_code=400, detail="状态无效")
    for k in ("signup", "match"):
        if k in data:
            data[k] = (data[k] or "").strip() or None
    return data


def _comp_dict(row, points=None) -> dict:
    d = db.row_to_dict(row)
    return {
        "id": str(d["id"]),
        "name": d["name"],
        "status": d["status"],
        "signup": d["signup"],
        "match": d["match"],
        "note": d["note"],
        "points": points if points is not None else [],
    }


def _point_dict(row) -> dict:
    d = db.row_to_dict(row)
    return {
        "id": str(d["id"]),
        "name": d["name"],
        "stage": d["stage"],
        "date": d["date"],
        "status": d["status"] or "未开始",
        "comp_id": str(d["comp_id"]),
    }


def _points_for(comp_id: int, user_id: int) -> list:
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM comp_points WHERE comp_id = ? AND user_id = ?", (comp_id, user_id)
        ).fetchall()
    pts = [_point_dict(r) for r in rows]
    pts.sort(key=lambda p: p.get("date") or "9999")
    return pts


def _get_comp(comp_id: int, user_id: int, with_points=True) -> dict:
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM competitions WHERE id = ? AND user_id = ?", (comp_id, user_id)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="竞赛不存在")
    return _comp_dict(row, _points_for(comp_id, user_id) if with_points else [])


@router.get("")
def list_competitions(user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM competitions WHERE user_id = ?", (user["id"],)
        ).fetchall()
    comps = [_comp_dict(r, _points_for(r["id"], user["id"])) for r in rows]
    comps.sort(key=lambda c: (c["points"][0]["date"] if c["points"] else "9999"))
    return {"competitions": comps}


@router.post("")
def create_competition(ev: CompCreate, user: dict = Depends(auth.get_current_user)):
    data = _normalize(ev.model_dump(exclude_none=True))
    name = (data.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="竞赛名称不能为空")
    with db.get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM competitions WHERE user_id = ? AND name = ?", (user["id"], name)
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="已存在同名竞赛，无需重复添加")
        cur = conn.execute(
            "INSERT INTO competitions (user_id, name, status, signup, match, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, data.get("status"), data.get("signup"),
             data.get("match"), data.get("note")),
        )
        row = conn.execute("SELECT * FROM competitions WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _comp_dict(row, [])


@router.patch("/{comp_id}")
def update_competition(comp_id: int, ev: CompIn, user: dict = Depends(auth.get_current_user)):
    data = _normalize(ev.model_dump(exclude_unset=True, exclude_none=True))
    fields = {k: data[k] for k in ("name", "status", "signup", "match", "note") if k in data}
    if fields:
        sets = ", ".join(f"{k} = ?" for k in fields)
        with db.get_conn() as conn:
            cur = conn.execute(
                f"UPDATE competitions SET {sets} WHERE id = ? AND user_id = ?",
                list(fields.values()) + [comp_id, user["id"]],
            )
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="竞赛不存在")
    return _get_comp(comp_id, user["id"])


@router.delete("/{comp_id}")
def delete_competition(comp_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM competitions WHERE id = ? AND user_id = ?", (comp_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="竞赛不存在")
    return {"ok": True, "id": str(comp_id)}


@router.post("/{comp_id}/points")
def create_point(comp_id: int, pt: PointCreate, user: dict = Depends(auth.get_current_user)):
    data = pt.model_dump(exclude_none=True)
    if not data.get("stage"):
        raise HTTPException(status_code=400, detail="请选择比赛阶段")
    status = data.get("status") or "未开始"
    if status not in config.STAGE_STATUSES:
        raise HTTPException(status_code=400, detail="阶段状态无效")
    with db.get_conn() as conn:
        if conn.execute(
            "SELECT 1 FROM competitions WHERE id = ? AND user_id = ?", (comp_id, user["id"])
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="竞赛不存在")
        dup = conn.execute(
            "SELECT id FROM comp_points WHERE comp_id = ? AND stage = ? AND date = ? AND name = ?",
            (comp_id, data.get("stage"), data.get("date"), data.get("name")),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="该比赛已存在相同的时间点，无需重复添加")
        cur = conn.execute(
            "INSERT INTO comp_points (user_id, comp_id, name, stage, date, status) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], comp_id, data.get("name"), data.get("stage"), data.get("date"), status),
        )
        row = conn.execute("SELECT * FROM comp_points WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _point_dict(row)


@router.patch("/points/{point_id}")
def update_point(point_id: int, pt: PointIn, user: dict = Depends(auth.get_current_user)):
    data = pt.model_dump(exclude_unset=True, exclude_none=True)
    if data.get("status") and data["status"] not in config.STAGE_STATUSES:
        raise HTTPException(status_code=400, detail="阶段状态无效")
    fields = {k: data[k] for k in ("name", "stage", "date", "status") if k in data}
    if fields:
        sets = ", ".join(f"{k} = ?" for k in fields)
        with db.get_conn() as conn:
            cur = conn.execute(
                f"UPDATE comp_points SET {sets} WHERE id = ? AND user_id = ?",
                list(fields.values()) + [point_id, user["id"]],
            )
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="时间点不存在")
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM comp_points WHERE id = ? AND user_id = ?", (point_id, user["id"])
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="时间点不存在")
    return _point_dict(row)


@router.delete("/points/{point_id}")
def delete_point(point_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM comp_points WHERE id = ? AND user_id = ?", (point_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="时间点不存在")
    return {"ok": True, "id": str(point_id)}
