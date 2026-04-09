import asyncio
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.dirname(__file__))

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import tasks, todos, logs, reminders
from routers import claude_sessions
from services.websocket import ws_connect
from services.git_monitor import git_monitor_loop
from services.reminder_service import reminder_loop
from services.session_monitor import claude_session_monitor_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    git_task = asyncio.create_task(git_monitor_loop())
    reminder_task = asyncio.create_task(reminder_loop())
    session_task = asyncio.create_task(claude_session_monitor_loop())
    yield
    git_task.cancel()
    reminder_task.cancel()
    session_task.cancel()


app = FastAPI(title="Claude Work Tracker", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks.router)
app.include_router(todos.router)
app.include_router(logs.router)
app.include_router(reminders.router)
app.include_router(claude_sessions.router)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_connect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
