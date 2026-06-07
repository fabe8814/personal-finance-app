from datetime import datetime, time

from fastapi import APIRouter, Request, Depends, Query
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db

from app.services.analytics_service import (
    generate_expense_chart,
    generate_income_expense_chart,
    generate_balance_chart,
    get_top_expenses,
    get_analytics_summary,
)


router = APIRouter(prefix="/analytics", tags=["analytics"])
templates = Jinja2Templates(directory="app/templates")


def parse_date_from(value: str | None):
    if not value:
        return None

    return datetime.combine(
        datetime.fromisoformat(value).date(),
        time.min,
    )


def parse_date_to(value: str | None):
    if not value:
        return None

    return datetime.combine(
        datetime.fromisoformat(value).date(),
        time.max,
    )


@router.get("")
def analytics_page(
    request: Request,
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
):
    parsed_date_from = parse_date_from(date_from)
    parsed_date_to = parse_date_to(date_to)

    expense_chart = generate_expense_chart(
        db,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )

    income_expense_chart = generate_income_expense_chart(
        db,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )

    balance_chart = generate_balance_chart(
        db,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )

    top_expenses = get_top_expenses(
        db,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )

    income, expense, balance = get_analytics_summary(
        db,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )

    return templates.TemplateResponse(
        request,
        "analytics.html",
        {
            "expense_chart": expense_chart,
            "income_expense_chart": income_expense_chart,
            "balance_chart": balance_chart,
            "top_expenses": top_expenses,
            "income": income,
            "expense": expense,
            "balance": balance,
            "filters": {
                "date_from": date_from or "",
                "date_to": date_to or "",
            },
        }
    )