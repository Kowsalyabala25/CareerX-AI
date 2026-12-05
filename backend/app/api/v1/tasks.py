from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.dashboard import DailyTask
from app.models.user import StudentProfile, User
from app.schemas.dashboard import DailyTaskCreate, DailyTaskOut, DailyTaskUpdate

router = APIRouter(prefix="/tasks", tags=["Daily Tasks"])


def _recalculate_readiness(db: Session, user_id: int) -> None:
    """Adjust overall readiness slightly based on daily task completion progress."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return
    base_score = (
        profile.coding_score * 0.35
        + profile.aptitude_score * 0.25
        + profile.interview_score * 0.20
        + profile.resume_score * 0.20
    )
    tasks = db.query(DailyTask).filter(DailyTask.user_id == user_id).all()
    if tasks:
        completed_ratio = sum(1 for t in tasks if t.is_completed) / len(tasks)
        profile.overall_readiness_score = round(min(100.0, base_score + completed_ratio * 3.0), 1)


@router.get("", response_model=list[DailyTaskOut])
def list_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DailyTaskOut]:
    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == current_user.id)
        .order_by(DailyTask.is_completed.asc(), DailyTask.id.asc())
        .all()
    )
    return [DailyTaskOut.model_validate(task) for task in tasks]


@router.post("", response_model=DailyTaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: DailyTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyTaskOut:
    task = DailyTask(
        user_id=current_user.id,
        title=payload.title.strip(),
        category=payload.category,
        priority=payload.priority,
        estimated_minutes=payload.estimated_minutes,
        route_path=payload.route_path,
        is_completed=False,
    )
    db.add(task)
    db.flush()
    _recalculate_readiness(db, current_user.id)
    db.commit()
    db.refresh(task)
    return DailyTaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=DailyTaskOut)
def update_task(
    task_id: int,
    payload: DailyTaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyTaskOut:
    task = (
        db.query(DailyTask)
        .filter(DailyTask.id == task_id, DailyTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )

    if payload.is_completed is not None:
        task.is_completed = payload.is_completed
    if payload.title is not None:
        task.title = payload.title.strip()
    if payload.priority is not None:
        task.priority = payload.priority

    _recalculate_readiness(db, current_user.id)
    db.commit()
    db.refresh(task)
    return DailyTaskOut.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    task = (
        db.query(DailyTask)
        .filter(DailyTask.id == task_id, DailyTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )

    db.delete(task)
    _recalculate_readiness(db, current_user.id)
    db.commit()
