"""
Background monitor that tracks Claude Code session state changes.
Detects when sessions finish (process stops running or all tasks completed)
and broadcasts notifications via WebSocket.
"""
import asyncio
from services.claude_monitor import get_all_sessions
from services.websocket import ws_broadcast

# Track previously known states to detect transitions
_prev_states: dict[str, dict] = {}


async def claude_session_monitor_loop():
    """Poll Claude Code sessions every 15 seconds, detect completion."""
    global _prev_states

    while True:
        try:
            sessions = get_all_sessions()

            for session in sessions:
                sid = session.session_id
                total = len(session.tasks)
                completed = sum(1 for t in session.tasks if t.status == "completed")
                in_progress = sum(1 for t in session.tasks if t.status == "in_progress")

                prev = _prev_states.get(sid)

                if prev is not None:
                    # Detect: was running, now stopped
                    was_running = prev.get("is_running", False)
                    if was_running and not session.is_running:
                        await ws_broadcast("claude_session_done", {
                            "session_id": sid,
                            "project_dir": session.project_dir,
                            "total_tasks": total,
                            "completed_tasks": completed,
                            "message": f"Claude Code finished in {session.project_dir}",
                        })

                    # Detect: new task completed
                    prev_completed = prev.get("completed", 0)
                    if completed > prev_completed:
                        # Find newly completed tasks
                        prev_task_states = {t["id"]: t["status"] for t in prev.get("tasks", [])}
                        for task in session.tasks:
                            if task.status == "completed" and prev_task_states.get(task.id) != "completed":
                                await ws_broadcast("claude_task_completed", {
                                    "session_id": sid,
                                    "project_dir": session.project_dir,
                                    "task_subject": task.subject,
                                    "completed": completed,
                                    "total": total,
                                })

                    # Detect: all tasks completed
                    if total > 0 and completed == total and prev.get("completed", 0) < total:
                        await ws_broadcast("claude_all_tasks_done", {
                            "session_id": sid,
                            "project_dir": session.project_dir,
                            "total_tasks": total,
                            "message": f"All {total} tasks completed in {session.project_dir}!",
                        })

                # Update state
                _prev_states[sid] = {
                    "is_running": session.is_running,
                    "completed": completed,
                    "in_progress": in_progress,
                    "total": total,
                    "tasks": [{"id": t.id, "status": t.status} for t in session.tasks],
                }

            # Clean up sessions that no longer exist
            current_ids = {s.session_id for s in sessions}
            for old_sid in list(_prev_states.keys()):
                if old_sid not in current_ids:
                    del _prev_states[old_sid]

        except Exception as e:
            print(f"Claude session monitor error: {e}")

        await asyncio.sleep(15)
