import asyncio
import subprocess
import os
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import async_session
from models import Task, TaskStatus, ActivityLog, LogType
from services.websocket import ws_broadcast


async def check_git_updates(task: Task, db: AsyncSession) -> list[dict]:
    """Check for new git commits in the task's directory."""
    directory = task.directory
    if not os.path.isdir(directory):
        return []

    git_dir = os.path.join(directory, ".git")
    if not os.path.isdir(git_dir):
        return []

    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "-20", "--format=%H|%s|%an|%ai"],
            cwd=directory, capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return []

        lines = result.stdout.strip().split("\n")
        if not lines or lines == [""]:
            return []

        new_commits = []
        last_hash = task.last_git_hash

        for line in lines:
            parts = line.split("|", 3)
            if len(parts) < 4:
                continue
            commit_hash, message, author, date_str = parts

            if commit_hash == last_hash:
                break

            # Get diff stats for this commit
            stat_result = subprocess.run(
                ["git", "diff", "--shortstat", f"{commit_hash}~1", commit_hash],
                cwd=directory, capture_output=True, text=True, timeout=10,
            )
            stats = stat_result.stdout.strip() if stat_result.returncode == 0 else ""

            new_commits.append({
                "hash": commit_hash,
                "message": message,
                "author": author,
                "date": date_str,
                "stats": stats,
            })

        if new_commits:
            # Update the last known hash
            task.last_git_hash = new_commits[0]["hash"]
            task.updated_at = datetime.now(timezone.utc)

            for commit in reversed(new_commits):
                content = f'{commit["message"]}'
                if commit["stats"]:
                    content += f' ({commit["stats"]})'

                log = ActivityLog(
                    task_id=task.id,
                    type=LogType.git_commit,
                    content=content,
                )
                db.add(log)

        return new_commits

    except (subprocess.TimeoutExpired, Exception):
        return []


async def git_monitor_loop():
    """Background loop that checks all active tasks for git changes."""
    while True:
        try:
            async with async_session() as db:
                result = await db.execute(
                    select(Task).where(Task.status == TaskStatus.active)
                )
                tasks = result.scalars().all()

                for task in tasks:
                    new_commits = await check_git_updates(task, db)
                    if new_commits:
                        await db.commit()
                        for commit in new_commits:
                            await ws_broadcast("git_commit", {
                                "task_id": task.id,
                                "task_name": task.name,
                                "commit": commit,
                            })
        except Exception as e:
            print(f"Git monitor error: {e}")

        await asyncio.sleep(60)
