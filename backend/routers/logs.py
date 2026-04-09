from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from database import get_db
from models import ActivityLog, Task, LogType
from schemas import LogCreate, LogOut

router = APIRouter(tags=["logs"])


@router.get("/api/tasks/{task_id}/logs", response_model=list[LogOut])
async def get_task_logs(task_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Task not found")

    result = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.task_id == task_id)
        .order_by(ActivityLog.timestamp.desc())
    )
    return result.scalars().all()


@router.get("/api/logs", response_model=list[LogOut])
async def get_all_logs(
    limit: int = Query(50, le=200),
    type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(ActivityLog).order_by(ActivityLog.timestamp.desc()).limit(limit)
    if type:
        query = query.where(ActivityLog.type == LogType(type))
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/api/tasks/{task_id}/logs", response_model=LogOut)
async def add_note(task_id: str, data: LogCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Task not found")

    log = ActivityLog(
        task_id=task_id,
        type=LogType(data.type),
        content=data.content,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log
