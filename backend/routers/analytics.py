# -*- coding: utf-8 -*-
"""访问统计：前端上报、个人统计、管理员全局统计。"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from .. import auth, config, db

router = APIRouter(prefix="/api", tags=["analytics"])

RANGES = {
    "day": timedelta(days=1),
    "week": timedelta(days=7),
    "month": timedelta(days=30),
}


class TrackIn(BaseModel):
    module: str
    device: Optional[str] = None


def _range_start(range_key: str) -> str:
    delta = RANGES.get(range_key)
    if delta is None:
        raise HTTPException(status_code=400, detail="时间范围无效")
    return (datetime.now(timezone.utc) - delta).isoformat()


@router.post("/track")
def track(body: TrackIn, user: dict = Depends(auth.get_current_user)):
    module = (body.module or "").strip()
    if module not in config.TRACK_MODULES:
        raise HTTPException(status_code=400, detail="模块无效")
    device = (body.device or "").strip()
    if device not in config.TRACK_DEVICES:
        device = "desktop"
    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO events (user_id, module, device, created_at) VALUES (?, ?, ?, ?)",
            (user["id"], module, device, db._now()),
        )
    return {"ok": True}


def _module_counts(conn, since: str, user_id: Optional[int] = None) -> list:
    sql = "SELECT module, COUNT(*) AS n FROM events WHERE created_at >= ?"
    params = [since]
    if user_id is not None:
        sql += " AND user_id = ?"
        params.append(user_id)
    sql += " GROUP BY module ORDER BY n DESC"
    return [{"module": r["module"], "count": r["n"]} for r in conn.execute(sql, params).fetchall()]


def _login_stats(conn, user_id: Optional[int] = None) -> list:
    sql = (
        "SELECT u.username, u.is_admin, COUNT(l.id) AS login_count, MAX(l.created_at) AS last_login "
        "FROM users u LEFT JOIN login_log l ON l.user_id = u.id"
    )
    params = []
    if user_id is not None:
        sql += " WHERE u.id = ?"
        params.append(user_id)
    sql += " GROUP BY u.id ORDER BY login_count DESC, u.username"
    return [
        {
            "username": r["username"],
            "is_admin": bool(r["is_admin"]),
            "login_count": r["login_count"],
            "last_login": r["last_login"],
        }
        for r in conn.execute(sql, params).fetchall()
    ]


@router.get("/stats/me")
def my_stats(user: dict = Depends(auth.get_current_user)):
    since = _range_start("month")
    with db.get_conn() as conn:
        logins = _login_stats(conn, user_id=user["id"])
        modules = _module_counts(conn, since, user_id=user["id"])
    login_count = logins[0]["login_count"] if logins else 0
    last_login = logins[0]["last_login"] if logins else None
    return {
        "user": user["username"],
        "login_count": login_count,
        "last_login": last_login,
        "modules": modules,
        "total_visits": sum(m["count"] for m in modules),
    }


@router.get("/admin/stats")
def admin_stats(
    range: str = Query("week"),
    user: dict = Depends(auth.get_current_user),
):
    auth.require_admin(user)
    since = _range_start(range)
    online_since = (datetime.now(timezone.utc) - auth.ONLINE_WINDOW).isoformat()
    with db.get_conn() as conn:
        users = _login_stats(conn)
        modules = _module_counts(conn, since)
        online = [
            {"username": r["username"]}
            for r in conn.execute(
                "SELECT DISTINCT u.username FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.last_activity >= ? ORDER BY u.username",
                (online_since,),
            ).fetchall()
        ]
        total_users = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        total_events = conn.execute(
            "SELECT COUNT(*) AS n FROM events WHERE created_at >= ?", (since,)
        ).fetchone()["n"]
        total_logins = conn.execute(
            "SELECT COUNT(*) AS n FROM login_log WHERE created_at >= ?", (since,)
        ).fetchone()["n"]
    return {
        "range": range,
        "totals": {
            "users": total_users,
            "online": len(online),
            "visits": total_events,
            "logins": total_logins,
        },
        "users": users,
        "online": online,
        "modules": modules,
    }
