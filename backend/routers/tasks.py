from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel as PydanticBaseModel

from database import get_db
from models import Task, TaskStatus, TaskPriority, TaskType, ActivityLog, LogType
from schemas import TaskCreate, TaskUpdate, TaskOut, TaskSummary

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("", response_model=TaskOut)
async def create_task(data: TaskCreate, db: AsyncSession = Depends(get_db)):
    task = Task(
        name=data.name,
        directory=data.directory,
        description=data.description,
        status=TaskStatus(data.status),
        priority=TaskPriority(data.priority),
        type=TaskType(data.type),
        tags=data.tags,
    )
    db.add(task)
    await db.flush()

    log = ActivityLog(
        task_id=task.id,
        type=LogType.status_change,
        content=f"Task created with status: {data.status}",
    )
    db.add(log)
    await db.commit()

    result = await db.execute(
        select(Task).where(Task.id == task.id).options(
            selectinload(Task.todos),
            selectinload(Task.logs),
            selectinload(Task.reminders),
        )
    )
    return result.scalar_one()


@router.get("", response_model=list[TaskSummary])
async def list_tasks(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Task).options(selectinload(Task.todos), selectinload(Task.logs))
    query = query.where(Task.hidden == False)

    if status:
        query = query.where(Task.status == TaskStatus(status))
    if priority:
        query = query.where(Task.priority == TaskPriority(priority))
    if type:
        query = query.where(Task.type == TaskType(type))
    if tag:
        query = query.where(Task.tags.contains(tag))

    query = query.order_by(Task.updated_at.desc())
    result = await db.execute(query)
    tasks = result.scalars().all()

    summaries = []
    for t in tasks:
        latest_log = t.logs[0] if t.logs else None
        summaries.append(TaskSummary(
            id=t.id,
            name=t.name,
            directory=t.directory,
            description=t.description,
            status=t.status.value,
            priority=t.priority.value,
            type=t.type.value,
            tags=t.tags,
            created_at=t.created_at,
            updated_at=t.updated_at,
            todo_total=len(t.todos),
            todo_done=sum(1 for td in t.todos if td.done),
            latest_log=latest_log,
        ))
    return summaries


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(
            selectinload(Task.todos),
            selectinload(Task.logs),
            selectinload(Task.reminders),
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, data: TaskUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    old_status = task.status.value

    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "status":
            setattr(task, field, TaskStatus(value))
        elif field == "priority":
            setattr(task, field, TaskPriority(value))
        elif field == "type":
            setattr(task, field, TaskType(value))
        else:
            setattr(task, field, value)

    task.updated_at = datetime.now(timezone.utc)

    if data.status and data.status != old_status:
        log = ActivityLog(
            task_id=task.id,
            type=LogType.status_change,
            content=f"Status changed: {old_status} → {data.status}",
        )
        db.add(log)

    await db.commit()

    result = await db.execute(
        select(Task).where(Task.id == task_id).options(
            selectinload(Task.todos),
            selectinload(Task.logs),
            selectinload(Task.reminders),
        )
    )
    return result.scalar_one()


@router.delete("/{task_id}")
async def delete_task(task_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.delete(task)
    await db.commit()
    return {"ok": True}


class BatchTaskItem(PydanticBaseModel):
    name: str
    directory: str
    priority: str = "high"


class BatchCreateRequest(PydanticBaseModel):
    tasks: List[BatchTaskItem]


@router.post("/batch", response_model=list[TaskOut])
async def batch_create_tasks(data: BatchCreateRequest, db: AsyncSession = Depends(get_db)):
    """Batch create tasks, skipping directories that already exist."""
    # Get all existing task directories (including hidden)
    existing = await db.execute(select(Task.directory))
    existing_dirs = {row[0] for row in existing.fetchall()}

    created = []
    for item in data.tasks:
        if item.directory in existing_dirs:
            continue
        task = Task(
            name=item.name,
            directory=item.directory,
            priority=TaskPriority(item.priority),
            status=TaskStatus.active,
            type=TaskType.temporary,
        )
        db.add(task)
        await db.flush()
        log = ActivityLog(
            task_id=task.id,
            type=LogType.status_change,
            content=f"Task created with status: active",
        )
        db.add(log)
        created.append(task.id)

    await db.commit()

    if not created:
        return []

    result = await db.execute(
        select(Task).where(Task.id.in_(created)).options(
            selectinload(Task.todos),
            selectinload(Task.logs),
            selectinload(Task.reminders),
        )
    )
    return result.scalars().all()
