import asyncio
from datetime import datetime, timezone

from sqlalchemy import select

from database import async_session
from models import Reminder
from services.websocket import ws_broadcast


async def reminder_loop():
    """Background loop that checks for due reminders."""
    while True:
        try:
            async with async_session() as db:
                now = datetime.now(timezone.utc)
                result = await db.execute(
                    select(Reminder).where(
                        Reminder.fired == False,
                        Reminder.remind_at <= now,
                    )
                )
                due_reminders = result.scalars().all()

                for reminder in due_reminders:
                    reminder.fired = True
                    await ws_broadcast("reminder", {
                        "id": reminder.id,
                        "task_id": reminder.task_id,
                        "message": reminder.message,
                    })

                if due_reminders:
                    await db.commit()

        except Exception as e:
            print(f"Reminder service error: {e}")

        await asyncio.sleep(15)
