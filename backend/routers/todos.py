from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models import Todo, Task
from schemas import TodoCreate, TodoUpdate, TodoOrderUpdate, TodoOut

router = APIRouter(tags=["todos"])


@router.post("/api/tasks/{task_id}/todos", response_model=TodoOut)
async def create_todo(task_id: str, data: TodoCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Task not found")

    # Auto-assign order if not set
    if data.order == 0:
        count_result = await db.execute(select(Todo).where(Todo.task_id == task_id))
        existing = count_result.scalars().all()
        data.order = len(existing)

    todo = Todo(task_id=task_id, content=data.content, order=data.order)
    db.add(todo)
    await db.commit()
    await db.refresh(todo)
    return todo


@router.put("/api/todos/{todo_id}", response_model=TodoOut)
async def update_todo(todo_id: str, data: TodoUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Todo).where(Todo.id == todo_id))
    todo = result.scalar_one_or_none()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(todo, field, value)

    await db.commit()
    await db.refresh(todo)
    return todo


@router.delete("/api/todos/{todo_id}")
async def delete_todo(todo_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Todo).where(Todo.id == todo_id))
    todo = result.scalar_one_or_none()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    await db.delete(todo)
    await db.commit()
    return {"ok": True}


@router.put("/api/tasks/{task_id}/todos/order")
async def reorder_todos(task_id: str, data: TodoOrderUpdate, db: AsyncSession = Depends(get_db)):
    for item in data.orders:
        result = await db.execute(select(Todo).where(Todo.id == item["id"]))
        todo = result.scalar_one_or_none()
        if todo:
            todo.order = item["order"]
    await db.commit()
    return {"ok": True}
