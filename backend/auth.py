# -*- coding: utf-8 -*-
"""账号与会话：密码哈希、会话令牌、鉴权依赖。"""
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, Response

from . import db

log = logging.getLogger("campus-os.auth")

SESSION_COOKIE = "campus_session"
SESSION_DAYS = 7
ONLINE_WINDOW = timedelta(minutes=5)

# scrypt 参数
_N, _R, _P = 16384, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt_hex, dk_hex = stored.split("$")
        if algo != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode("utf-8"), salt=bytes.fromhex(salt_hex),
            n=int(n), r=int(r), p=int(p), dklen=len(bytes.fromhex(dk_hex)),
        )
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, TypeError):
        return False


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def create_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = db._now()
    conn.execute(
        "INSERT INTO sessions (token, user_id, created_at, last_activity) VALUES (?, ?, ?, ?)",
        (token, user_id, now, now),
    )
    conn.execute("INSERT INTO login_log (user_id, created_at) VALUES (?, ?)", (user_id, now))
    return token


def is_secure_request(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", "")
    return request.url.scheme == "https" or proto.split(",")[0].strip() == "https"


def set_session_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE, token,
        max_age=SESSION_DAYS * 24 * 3600,
        httponly=True, samesite="lax", path="/",
        secure=is_secure_request(request),
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


def _user_dict(row) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "is_admin": bool(row["is_admin"]),
    }


def get_current_user(request: Request) -> dict:
    """解析会话 cookie，返回当前用户；未登录或过期抛 401。"""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")

    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT s.token, s.last_activity, u.id, u.username, u.is_admin "
            "FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?",
            (token,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=401, detail="登录已失效，请重新登录")

        last = _parse(row["last_activity"])
        if datetime.now(timezone.utc) - last > timedelta(days=SESSION_DAYS):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            raise HTTPException(status_code=401, detail="登录已过期，请重新登录")

        conn.execute(
            "UPDATE sessions SET last_activity = ? WHERE token = ?", (db._now(), token)
        )
        conn.commit()
        return _user_dict(row)
    finally:
        conn.close()


def require_admin(user: dict) -> dict:
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


def ensure_admin() -> None:
    """确保存在管理员账号；不存在时随机生成密码并打印到日志。"""
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT id FROM users WHERE is_admin = 1 LIMIT 1").fetchone()
        if row:
            # 已有管理员：补齐可能遗漏归属的历史数据
            db.backfill_owner(row["id"])
            return
        username = config_admin_username()
        password = secrets.token_urlsafe(12)
        conn.execute(
            "INSERT INTO users (username, password_hash, is_admin, created_at) VALUES (?, ?, 1, ?)",
            (username, hash_password(password), db._now()),
        )
        conn.commit()
        admin_id = conn.execute("SELECT id FROM users WHERE is_admin = 1 LIMIT 1").fetchone()["id"]
        db.backfill_owner(admin_id)
        banner = (
            "\n"
            "========================================\n"
            " Campus OS 管理员账号已创建\n"
            f" 用户名: {username}\n"
            f" 密码:   {password}\n"
            " 请登录后妥善保存，此密码只显示一次\n"
            "========================================\n"
        )
        log.warning(banner)
        print(banner, flush=True)
    finally:
        conn.close()


def config_admin_username() -> str:
    from . import config
    return config.ADMIN_USERNAME
