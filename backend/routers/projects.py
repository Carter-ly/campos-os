# -*- coding: utf-8 -*-
"""Internship, research and certificate projects with nested tracking items."""
import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from .. import auth, config, db

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    board: str
    name: str


class ProjectIn(BaseModel):
    name: Optional[str] = None


class ItemCreate(BaseModel):
    name: str
    status: Optional[str] = None
    due: Optional[str] = None
    note: Optional[str] = None


class ItemIn(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    due: Optional[str] = None
    note: Optional[str] = None


def _check_board(board: str) -> None:
    if board not in config.PROJECT_BOARDS:
        raise HTTPException(status_code=400, detail="板块无效")


def _statuses(board: str) -> list:
    return config.INTERNSHIP_STATUSES if board == "实习" else config.PROJECT_STATUSES


def _clean_name(name: Optional[str], label: str) -> str:
    name = (name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail=f"{label}名称不能为空")
    return name


def _clean_optional(value: Optional[str]) -> Optional[str]:
    return (value or "").strip() or None


def _project_dict(row, items=None) -> dict:
    return {
        "id": str(row["id"]),
        "board": row["board"],
        "name": row["name"],
        "items": items if items is not None else [],
    }


def _item_dict(row) -> dict:
    return {
        "id": str(row["id"]),
        "project_id": str(row["project_id"]),
        "name": row["name"],
        "status": row["status"],
        "due": row["due"],
        "note": row["note"],
    }


def _get_project(conn, project_id: int, user_id: int):
    row = conn.execute(
        "SELECT * FROM projects WHERE id = ? AND user_id = ?", (project_id, user_id)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return row


def _get_item(conn, item_id: int, user_id: int):
    row = conn.execute(
        "SELECT i.*, p.board FROM project_items i "
        "JOIN projects p ON p.id = i.project_id WHERE i.id = ? AND i.user_id = ?",
        (item_id, user_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="项目小项不存在")
    return row


@router.get("")
def list_projects(board: str = Query(...), user: dict = Depends(auth.get_current_user)):
    _check_board(board)
    with db.get_conn() as conn:
        projects = conn.execute(
            "SELECT * FROM projects WHERE board = ? AND user_id = ? ORDER BY id",
            (board, user["id"]),
        ).fetchall()
        items = conn.execute(
            "SELECT i.* FROM project_items i JOIN projects p ON p.id = i.project_id "
            "WHERE p.board = ? AND p.user_id = ? ORDER BY (i.due IS NULL), i.due, i.id",
            (board, user["id"]),
        ).fetchall()
    by_project = {row["id"]: [] for row in projects}
    for row in items:
        by_project[row["project_id"]].append(_item_dict(row))
    return {"projects": [_project_dict(row, by_project[row["id"]]) for row in projects]}


@router.post("")
def create_project(project: ProjectCreate, user: dict = Depends(auth.get_current_user)):
    _check_board(project.board)
    name = _clean_name(project.name, "项目")
    with db.get_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO projects (user_id, board, name) VALUES (?, ?, ?)",
                (user["id"], project.board, name),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="该板块已存在同名项目")
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _project_dict(row)


@router.patch("/{project_id}")
def update_project(project_id: int, project: ProjectIn, user: dict = Depends(auth.get_current_user)):
    name = _clean_name(project.name, "项目")
    with db.get_conn() as conn:
        _get_project(conn, project_id, user["id"])
        try:
            conn.execute(
                "UPDATE projects SET name = ? WHERE id = ? AND user_id = ?",
                (name, project_id, user["id"]),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="该板块已存在同名项目")
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return _project_dict(row)


@router.delete("/{project_id}")
def delete_project(project_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM projects WHERE id = ? AND user_id = ?", (project_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="项目不存在")
    return {"ok": True, "id": str(project_id)}


@router.post("/{project_id}/items")
def create_item(project_id: int, item: ItemCreate, user: dict = Depends(auth.get_current_user)):
    name = _clean_name(item.name, "小项")
    with db.get_conn() as conn:
        project = _get_project(conn, project_id, user["id"])
        status = item.status or _statuses(project["board"])[0]
        if status not in _statuses(project["board"]):
            raise HTTPException(status_code=400, detail="状态无效")
        try:
            cur = conn.execute(
                "INSERT INTO project_items (user_id, project_id, name, status, due, note) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], project_id, name, status,
                 _clean_optional(item.due), _clean_optional(item.note)),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="该项目已存在同名小项")
        row = conn.execute("SELECT * FROM project_items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _item_dict(row)


@router.patch("/items/{item_id}")
def update_item(item_id: int, item: ItemIn, user: dict = Depends(auth.get_current_user)):
    data = item.model_dump(exclude_unset=True)
    with db.get_conn() as conn:
        current = _get_item(conn, item_id, user["id"])
        fields = {}
        if "name" in data:
            fields["name"] = _clean_name(data["name"], "小项")
        if "status" in data:
            if data["status"] not in _statuses(current["board"]):
                raise HTTPException(status_code=400, detail="状态无效")
            fields["status"] = data["status"]
        for key in ("due", "note"):
            if key in data:
                fields[key] = _clean_optional(data[key])
        if fields:
            try:
                sets = ", ".join(f"{key} = ?" for key in fields)
                conn.execute(
                    f"UPDATE project_items SET {sets} WHERE id = ? AND user_id = ?",
                    list(fields.values()) + [item_id, user["id"]],
                )
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail="该项目已存在同名小项")
        row = conn.execute("SELECT * FROM project_items WHERE id = ?", (item_id,)).fetchone()
    return _item_dict(row)


@router.delete("/items/{item_id}")
def delete_item(item_id: int, user: dict = Depends(auth.get_current_user)):
    with db.get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM project_items WHERE id = ? AND user_id = ?", (item_id, user["id"])
        )
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="项目小项不存在")
    return {"ok": True, "id": str(item_id)}
