from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.models.transaction import Transaction


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
def index(request: Request, db: Session = Depends(get_db)):
    income = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "income") \
        .scalar()

    expense = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "expense") \
        .scalar()

    balance = income - expense

    transaction_count = db.query(Transaction).count()

    last_transactions = db.query(Transaction) \
        .options(joinedload(Transaction.category)) \
        .order_by(Transaction.operation_date.desc()) \
        .limit(5) \
        .all()

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "income": income,
            "expense": expense,
            "balance": balance,
            "transaction_count": transaction_count,
            "last_transactions": last_transactions,
        }
    )