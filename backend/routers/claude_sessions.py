import subprocess
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.claude_monitor import get_all_sessions, get_session_by_id, scan_directory, focus_terminal
from database import get_db
from models import SessionTodo

router = APIRouter(prefix="/api/claude", tags=["claude"])


class ClaudeTaskOut(BaseModel):
    id: str
    subject: str
    description: str
    status: str
    active_form: str


class ClaudeSessionOut(BaseModel):
    session_id: str
    project_dir: str
    tasks: list[ClaudeTaskOut]
    is_running: bool
    pid: int | None
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    output_status: str  # running / idle / stopped


@router.get("/sessions", response_model=list[ClaudeSessionOut])
async def list_sessions():
    sessions = get_all_sessions()
    return [
        ClaudeSessionOut(
            session_id=s.session_id,
            project_dir=s.project_dir,
            tasks=[ClaudeTaskOut(
                id=t.id, subject=t.subject, description=t.description,
                status=t.status, active_form=t.active_form,
            ) for t in s.tasks],
            is_running=s.is_running,
            pid=s.pid,
            total_tasks=len(s.tasks),
            completed_tasks=sum(1 for t in s.tasks if t.status == "completed"),
            in_progress_tasks=sum(1 for t in s.tasks if t.status == "in_progress"),
            output_status=s.output_status,
        )
        for s in sessions
    ]


class OpenVSCodeRequest(BaseModel):
    project_dir: str
    editor: str = "auto"  # auto / vscode / cursor


class DetectEditorRequest(BaseModel):
    project_dir: str


class ScanDirRequest(BaseModel):
    directory: str


class ScanDirResult(BaseModel):
    directory: str
    name: str


class FocusTerminalRequest(BaseModel):
    session_id: str


def _detect_editor_for_dir(project_dir: str) -> str:
    """Detect whether a project directory is associated with VS Code or Cursor.

    Priority:
    1. .cursor/ folder present → cursor
    2. .vscode/ folder present → vscode
    3. Running process has project_dir open → cursor or vscode
    4. Default → vscode
    """
    import os
    if os.path.isdir(os.path.join(project_dir, ".cursor")):
        return "cursor"
    if os.path.isdir(os.path.join(project_dir, ".vscode")):
        return "vscode"

    # Check running processes
    try:
        ps_out = subprocess.run(
            ["ps", "-eo", "pid,comm"], capture_output=True, text=True, timeout=5
        )
        cursor_pids = []
        vscode_pids = []
        for line in ps_out.stdout.strip().split("\n"):
            parts = line.strip().split(None, 1)
            if len(parts) < 2:
                continue
            pid, comm = parts
            comm_lower = comm.lower()
            if "cursor" in comm_lower:
                cursor_pids.append(pid)
            elif comm in ("code", "code helper", "Code Helper") or "/code" in comm:
                vscode_pids.append(pid)

        norm_dir = os.path.normpath(project_dir)
        for editor, pids in [("cursor", cursor_pids), ("vscode", vscode_pids)]:
            for pid in pids:
                try:
                    lsof_out = subprocess.run(
                        ["lsof", "-p", pid],
                        capture_output=True, text=True, timeout=5,
                    )
                    for lline in lsof_out.stdout.split("\n"):
                        if norm_dir in lline:
                            return editor
                except Exception:
                    continue
    except Exception:
        pass

    return "vscode"


@router.post("/detect-editor")
async def detect_editor(req: DetectEditorRequest):
    """Detect which editor (vscode or cursor) is associated with a project directory."""
    import os
    if not os.path.isdir(req.project_dir):
        return {"editor": "vscode"}
    return {"editor": _detect_editor_for_dir(req.project_dir)}


@router.post("/focus-terminal")
async def focus_terminal_endpoint(req: FocusTerminalRequest):
    """Focus the terminal window running a Claude Code session."""
    session = get_session_by_id(req.session_id)
    if not session or not session.pid:
        raise HTTPException(status_code=404, detail="Session not found or no PID")
    if not session.is_running:
        raise HTTPException(status_code=400, detail="Session is not running")
    ok = focus_terminal(session.pid)
    if not ok:
        raise HTTPException(status_code=500, detail="Could not focus terminal window")
    return {"ok": True}


@router.post("/scan-dir", response_model=list[ScanDirResult])
async def scan_dir(req: ScanDirRequest):
    """Scan a directory for subdirectories with Claude Code sessions."""
    import os
    if not os.path.isdir(req.directory):
        raise HTTPException(status_code=400, detail="Directory not found")
    results = scan_directory(req.directory)
    return results


@router.post("/open-vscode")
async def open_vscode(req: OpenVSCodeRequest):
    """Open VS Code or Cursor at the given project directory."""
    import os
    import platform
    if not os.path.isdir(req.project_dir):
        raise HTTPException(status_code=400, detail="Directory not found")

    editor = req.editor
    if editor == "auto":
        editor = _detect_editor_for_dir(req.project_dir)

    try:
        if platform.system() == "Darwin":
            if editor == "cursor":
                subprocess.Popen(["/usr/local/bin/cursor", req.project_dir])
            else:
                subprocess.Popen(["open", "-a", "Visual Studio Code", req.project_dir])
        else:
            cmd = "cursor" if editor == "cursor" else "code"
            subprocess.Popen([cmd, req.project_dir])
        return {"ok": True, "editor": editor}
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail=f"{editor} not found.")


@router.get("/sessions/{session_id}", response_model=ClaudeSessionOut)
async def get_session(session_id: str):
    s = get_session_by_id(session_id)
    if not s:
        return {"error": "Session not found"}
    return ClaudeSessionOut(
        session_id=s.session_id,
        project_dir=s.project_dir,
        tasks=[ClaudeTaskOut(
            id=t.id, subject=t.subject, description=t.description,
            status=t.status, active_form=t.active_form,
        ) for t in s.tasks],
        is_running=s.is_running,
        pid=s.pid,
        total_tasks=len(s.tasks),
        completed_tasks=sum(1 for t in s.tasks if t.status == "completed"),
        in_progress_tasks=sum(1 for t in s.tasks if t.status == "in_progress"),
        output_status=s.output_status,
    )


# ── Session Todos ──

class SessionTodoCreate(BaseModel):
    content: str


class SessionTodoOut(BaseModel):
    id: str
    session_id: str
    content: str
    done: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/sessions/{session_id}/todos", response_model=list[SessionTodoOut])
async def list_session_todos(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SessionTodo)
        .where(SessionTodo.session_id == session_id)
        .order_by(SessionTodo.created_at)
    )
    return result.scalars().all()


@router.post("/sessions/{session_id}/todos", response_model=SessionTodoOut)
async def create_session_todo(session_id: str, body: SessionTodoCreate, db: AsyncSession = Depends(get_db)):
    todo = SessionTodo(session_id=session_id, content=body.content)
    db.add(todo)
    await db.commit()
    await db.refresh(todo)
    return todo


@router.put("/session-todos/{todo_id}", response_model=SessionTodoOut)
async def update_session_todo(todo_id: str, body: dict, db: AsyncSession = Depends(get_db)):
    todo = await db.get(SessionTodo, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    if "done" in body:
        todo.done = body["done"]
    if "content" in body:
        todo.content = body["content"]
    await db.commit()
    await db.refresh(todo)
    return todo


@router.delete("/session-todos/{todo_id}")
async def delete_session_todo(todo_id: str, db: AsyncSession = Depends(get_db)):
    todo = await db.get(SessionTodo, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    await db.delete(todo)
    await db.commit()
    return {"ok": True}
