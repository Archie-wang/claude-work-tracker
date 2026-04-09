from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models import Reminder, Task
from schemas import ReminderCreate, ReminderOut

router = APIRouter(tags=["reminders"])


@router.post("/api/tasks/{task_id}/reminders", response_model=ReminderOut)
async def create_reminder(task_id: str, data: ReminderCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Task not found")

    reminder = Reminder(
        task_id=task_id,
        message=data.message,
        remind_at=data.remind_at,
    )
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return reminder


@router.get("/api/reminders", response_model=list[ReminderOut])
async def list_reminders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Reminder)
        .where(Reminder.fired == False)
        .order_by(Reminder.remind_at.asc())
    )
    return result.scalars().all()


@router.delete("/api/reminders/{reminder_id}")
async def delete_reminder(reminder_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Reminder).where(Reminder.id == reminder_id))
    reminder = result.scalar_one_or_none()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    await db.delete(reminder)
    await db.commit()
    return {"ok": True}
