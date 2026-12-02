# -*- coding: utf-8 -*-
"""Pydantic schemas."""
from typing import Optional

from pydantic import BaseModel


class TaskIn(BaseModel):
    title: Optional[str] = None
    board: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    type: Optional[str] = None
    due: Optional[str] = None
    note: Optional[str] = None


class TaskCreate(BaseModel):
    title: str
    board: Optional[str] = None
    status: Optional[str] = "未开始"
    priority: Optional[str] = None
    type: Optional[str] = None
    due: Optional[str] = None
    note: Optional[str] = None
