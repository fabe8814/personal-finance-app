from datetime import datetime, time

from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction


router = APIRouter(prefix="/budgets", tags=["budgets"])
templates = Jinja2Templates(directory="app/templates")


@router.get("")
def list_budgets(request: Request, db: Session = Depends(get_db)):
    categories = db.query(Category) \
        .filter(Category.type == "expense") \
        .order_by(Category.name) \
        .all()

    budgets = db.query(Budget).all()

    now = datetime.now()
    month_start = datetime.combine(now.replace(day=1).date(), time.min)

    budget_items = []

    for budget in budgets:
        spent = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
            .filter(Transaction.type == "expense") \
            .filter(Transaction.category_id == budget.category_id) \
            .filter(Transaction.operation_date >= month_start) \
            .scalar()

        limit_amount = float(budget.limit_amount)
        spent_amount = float(spent)
        remaining = limit_amount - spent_amount

        progress = 0

        if limit_amount > 0:
            progress = min(round((spent_amount / limit_amount) * 100), 100)

        budget_items.append({
            "budget": budget,
            "spent": spent_amount,
            "remaining": remaining,
            "progress": progress,
        })

    return templates.TemplateResponse(
        request,
        "budgets.html",
        {
            "categories": categories,
            "budget_items": budget_items,
        }
    )


@router.post("/add")
def add_budget(
    category_id: int = Form(...),
    limit_amount: float = Form(...),
    db: Session = Depends(get_db),
):
    existing_budget = db.query(Budget) \
        .filter(Budget.category_id == category_id) \
        .first()

    if existing_budget:
        existing_budget.limit_amount = limit_amount
    else:
        budget = Budget(
            category_id=category_id,
            limit_amount=limit_amount,
            period="month",
        )
        db.add(budget)

    db.commit()

    return RedirectResponse(url="/budgets", status_code=303)


@router.post("/{budget_id}/delete")
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
):
    budget = db.query(Budget).filter(Budget.id == budget_id).first()

    if budget:
        db.delete(budget)
        db.commit()

    return RedirectResponse(url="/budgets", status_code=303)