from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.goal import Goal


router = APIRouter(prefix="/goals", tags=["goals"])
templates = Jinja2Templates(directory="app/templates")


@router.get("")
def list_goals(request: Request, db: Session = Depends(get_db)):
    goals = db.query(Goal).order_by(Goal.created_at.desc()).all()

    goal_items = []

    for goal in goals:
        target_amount = float(goal.target_amount)
        current_amount = float(goal.current_amount)

        progress = 0

        if target_amount > 0:
            progress = min(round((current_amount / target_amount) * 100), 100)

        remaining = target_amount - current_amount

        goal_items.append({
            "goal": goal,
            "progress": progress,
            "remaining": remaining,
        })

    return templates.TemplateResponse(
        request,
        "goals.html",
        {
            "goal_items": goal_items,
        }
    )


@router.post("/add")
def add_goal(
    name: str = Form(...),
    target_amount: float = Form(...),
    current_amount: float = Form(0),
    db: Session = Depends(get_db),
):
    goal = Goal(
        name=name.strip(),
        target_amount=target_amount,
        current_amount=current_amount,
    )

    db.add(goal)
    db.commit()

    return RedirectResponse(url="/goals", status_code=303)


@router.post("/{goal_id}/update")
def update_goal(
    goal_id: int,
    current_amount: float = Form(...),
    db: Session = Depends(get_db),
):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal:
        goal.current_amount = current_amount
        db.commit()

    return RedirectResponse(url="/goals", status_code=303)


@router.post("/{goal_id}/delete")
def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal:
        db.delete(goal)
        db.commit()

    return RedirectResponse(url="/goals", status_code=303)