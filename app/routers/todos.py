from datetime import date
from enum import StrEnum
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import case, func, or_, select

from app.deps import CurrentUser, DbSession
from app.models import Priority, Todo
from app.schemas import TodoCreate, TodoOut, TodoPage, TodoStats, TodoUpdate

router = APIRouter(prefix="/api/todos", tags=["todos"])

NOT_NULLABLE = {"title", "completed", "priority"}


class SortField(StrEnum):
    created_at = "created_at"
    due_date = "due_date"
    priority = "priority"
    title = "title"


def _is_overdue(todo: Todo) -> bool:
    return bool(todo.due_date and not todo.completed and todo.due_date < date.today())


def _out(todo: Todo) -> TodoOut:
    out = TodoOut.model_validate(todo)
    out.overdue = _is_overdue(todo)
    return out


def _get_owned(db: DbSession, user: CurrentUser, todo_id: int) -> Todo:
    todo = db.get(Todo, todo_id)
    if todo is None or todo.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Todo not found")
    return todo


@router.get("", response_model=TodoPage)
def list_todos(
    db: DbSession,
    user: CurrentUser,
    completed: bool | None = None,
    priority: Priority | None = None,
    q: Annotated[str | None, Query(max_length=100, description="Search in title and description")] = None,
    overdue: bool | None = None,
    sort: SortField = SortField.created_at,
    desc: bool = True,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TodoPage:
    stmt = select(Todo).where(Todo.owner_id == user.id)
    if completed is not None:
        stmt = stmt.where(Todo.completed == completed)
    if priority is not None:
        stmt = stmt.where(Todo.priority == priority)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Todo.title.ilike(like), Todo.description.ilike(like)))
    if overdue is True:
        stmt = stmt.where(Todo.completed.is_(False), Todo.due_date < date.today())

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    if sort is SortField.priority:  # rank low < medium < high instead of alphabetical
        column = case({Priority.low: 0, Priority.medium: 1, Priority.high: 2}, value=Todo.priority)
    else:
        column = getattr(Todo, sort.value)
    order = column.desc() if desc else column.asc()
    rows = db.scalars(stmt.order_by(order, Todo.id.desc()).limit(limit).offset(offset)).all()
    return TodoPage(items=[_out(t) for t in rows], total=total, limit=limit, offset=offset)


@router.get("/stats", response_model=TodoStats)
def stats(db: DbSession, user: CurrentUser) -> TodoStats:
    todos = db.scalars(select(Todo).where(Todo.owner_id == user.id)).all()
    total = len(todos)
    done = sum(t.completed for t in todos)
    return TodoStats(
        total=total,
        completed=done,
        pending=total - done,
        overdue=sum(_is_overdue(t) for t in todos),
        completion_rate=round(done / total * 100, 1) if total else 0.0,
        by_priority={p.value: sum(1 for t in todos if t.priority == p) for p in Priority},
    )


@router.post("", response_model=TodoOut, status_code=status.HTTP_201_CREATED)
def create_todo(data: TodoCreate, db: DbSession, user: CurrentUser) -> TodoOut:
    todo = Todo(**data.model_dump(), owner_id=user.id)
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return _out(todo)


@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: DbSession, user: CurrentUser) -> TodoOut:
    return _out(_get_owned(db, user, todo_id))


@router.patch("/{todo_id}", response_model=TodoOut)
def update_todo(todo_id: int, data: TodoUpdate, db: DbSession, user: CurrentUser) -> TodoOut:
    todo = _get_owned(db, user, todo_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        if field in NOT_NULLABLE and value is None:
            raise HTTPException(422, f"Field '{field}' cannot be null")
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return _out(todo)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, db: DbSession, user: CurrentUser) -> Response:
    db.delete(_get_owned(db, user, todo_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
