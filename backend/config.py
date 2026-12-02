# -*- coding: utf-8 -*-
"""Config: reads optional settings from env / .env file."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # campus-os/


def _load_dotenv():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


_load_dotenv()

# 本地 SQLite 数据库文件位置（默认 data/campus.sqlite3）
DB_PATH = Path(os.environ.get("CAMPUS_DB_PATH", BASE_DIR / "data" / "campus.sqlite3"))

# select option values (must match the frontend / existing data)
# 注意：时间线不放网页端（任务里 board=时间线 会被前端过滤掉）
BOARDS = ["学业", "竞赛", "实习", "科研", "考证", "事务", "留学"]
STATUSES = ["未开始", "进行中", "已完成", "已搁置"]
COMP_STATUSES = ["已报名", "备赛中", "进行中", "已完成", "已放弃"]
STAGE_STATUSES = ["未开始", "进行中", "已完成", "已放弃"]
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
EXAM_TYPES = ["考试", "报告", "答辩", "作业", "其他"]
PRIORITIES = ["🔴 高", "🟡 中", "🟢 低"]
TYPES = ["任务", "考试", "申请", "比赛", "学习", "其他"]

PROJECT_BOARDS = ["实习", "科研", "考证"]
INTERNSHIP_STATUSES = ["未投递", "已投递", "笔试", "面试", "Offer", "已结束"]
PROJECT_STATUSES = ["未开始", "进行中", "已完成"]

# 账号
ADMIN_USERNAME = os.environ.get("CAMPUS_ADMIN_USERNAME", "admin")
MIN_PASSWORD_LEN = 6
MIN_USERNAME_LEN = 3
MAX_USERNAME_LEN = 32

# 访问统计的模块标识（前端上报）
TRACK_MODULES = [
    "首页", "全部任务", "学业", "竞赛", "实习", "科研", "考证", "事务", "留学", "统计",
]
TRACK_DEVICES = ["mobile", "tablet", "desktop"]
