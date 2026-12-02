# -*- coding: utf-8 -*-
"""注册、登录、登出与当前用户信息。"""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from .. import auth, config, db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterIn(BaseModel):
    username: str
    password: str


class LoginIn(BaseModel):
    username: str
    password: str


def _clean_username(username: str) -> str:
    username = (username or "").strip()
    if not (config.MIN_USERNAME_LEN <= len(username) <= config.MAX_USERNAME_LEN):
        raise HTTPException(
            status_code=400,
            detail=f"用户名需 {config.MIN_USERNAME_LEN}-{config.MAX_USERNAME_LEN} 个字符",
        )
    if any(c.isspace() for c in username):
        raise HTTPException(status_code=400, detail="用户名不能包含空格")
    return username


def _check_password(password: str) -> str:
    if not password or len(password) < config.MIN_PASSWORD_LEN:
        raise HTTPException(
            status_code=400, detail=f"密码至少 {config.MIN_PASSWORD_LEN} 位"
        )
    return password


@router.post("/register")
def register(body: RegisterIn):
    username = _clean_username(body.username)
    password = _check_password(body.password)
    with db.get_conn() as conn:
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, is_admin, created_at) VALUES (?, ?, 0, ?)",
                (username, auth.hash_password(password), db._now()),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="该用户名已被占用")
    return {"ok": True, "username": username}


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response):
    username = (body.username or "").strip()
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        # 用户名不存在与密码错误返回相同提示，避免泄露账号是否存在
        if row is None or not auth.verify_password(body.password or "", row["password_hash"]):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        token = auth.create_session(conn, row["id"])
        user = {"id": row["id"], "username": row["username"], "is_admin": bool(row["is_admin"])}
    auth.set_session_cookie(response, request, token)
    return {"ok": True, "user": user}


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(auth.SESSION_COOKIE)
    if token:
        with db.get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    auth.clear_session_cookie(response)
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(auth.get_current_user)):
    return {"user": user}
