# -*- coding: utf-8 -*-
"""campus-os backend: FastAPI serving the task board API + (built) frontend.

All data lives in a local SQLite file (backend/data/campus.sqlite3 by default),
no external services required.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import auth, db
from .routers import (
    tasks, study, competitions, reminders, schedule, todos, projects,
    auth as auth_router, analytics,
)

app = FastAPI(title="campus-os", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# 启动即确保数据库与表结构就绪（幂等，可重复执行）
db.init_db()
# 确保存在管理员账号（首次启动打印随机密码）
auth.ensure_admin()


@app.middleware("http")
async def cache_headers(request, call_next):
    """HTML 不缓存（保证拿到最新页面/资源引用），带哈希的静态资源长缓存。"""
    response = await call_next(request)
    if request.url.path.startswith("/assets/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response

app.include_router(tasks.router)
app.include_router(study.router)
app.include_router(competitions.router)
app.include_router(reminders.router)
app.include_router(schedule.router)
app.include_router(todos.router)
app.include_router(projects.router)
app.include_router(auth_router.router)
app.include_router(analytics.router)


@app.get("/health")
def health():
    return {"status": "ok"}


# serve built frontend if present (frontend/dist)
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=str(DIST), html=True), name="frontend")
