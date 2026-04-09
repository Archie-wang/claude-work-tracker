from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class TaskCreate(BaseModel):
    name: str
    directory: str
    description: str = ""
    status: str = "active"
    priority: str = "medium"
    type: str = "temporary"
    tags: str = ""


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    directory: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    type: Optional[str] = None
    tags: Optional[str] = None
    hidden: Optional[bool] = None


class TodoCreate(BaseModel):
    content: str
    order: int = 0


class TodoUpdate(BaseModel):
    content: Optional[str] = None
    done: Optional[bool] = None
    order: Optional[int] = None


class TodoOrderUpdate(BaseModel):
    orders: list[dict]  # [{"id": "xxx", "order": 0}, ...]


class LogCreate(BaseModel):
    content: str
    type: str = "manual_note"


class ReminderCreate(BaseModel):
    message: str
    remind_at: datetime


class TodoOut(BaseModel):
    id: str
    task_id: str
    content: str
    done: bool
    order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class LogOut(BaseModel):
    id: str
    task_id: str
    type: str
    content: str
    timestamp: datetime

    model_config = {"from_attributes": True}


class ReminderOut(BaseModel):
    id: str
    task_id: str
    message: str
    remind_at: datetime
    fired: bool

    model_config = {"from_attributes": True}


class TaskOut(BaseModel):
    id: str
    name: str
    directory: str
    description: str
    status: str
    priority: str
    type: str
    tags: str
    hidden: bool = False
    created_at: datetime
    updated_at: datetime
    todos: list[TodoOut] = []
    logs: list[LogOut] = []
    reminders: list[ReminderOut] = []

    model_config = {"from_attributes": True}


class TaskSummary(BaseModel):
    id: str
    name: str
    directory: str
    description: str
    status: str
    priority: str
    type: str
    tags: str
    hidden: bool = False
    created_at: datetime
    updated_at: datetime
    todo_total: int = 0
    todo_done: int = 0
    latest_log: Optional[LogOut] = None

    model_config = {"from_attributes": True}
