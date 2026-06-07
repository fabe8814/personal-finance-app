from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.transaction import Transaction
from app.models.category import Category


router = APIRouter(prefix="/api/analytics", tags=["api analytics"])


@router.get("/summary")
def api_analytics_summary(db: Session = Depends(get_db)):
    income = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "income") \
        .scalar()

    expense = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "expense") \
        .scalar()

    expenses_by_category = db.query(
        Category.name,
        func.sum(Transaction.amount)
    ).join(
        Transaction,
        Transaction.category_id == Category.id
    ).filter(
        Transaction.type == "expense"
    ).group_by(
        Category.name
    ).all()

    transactions = db.query(Transaction).order_by(Transaction.operation_date).all()

    monthly_income = defaultdict(float)
    monthly_expense = defaultdict(float)

    current_balance = 0
    balance_history = []

    for transaction in transactions:
        month = transaction.operation_date.strftime("%Y-%m")

        if transaction.type == "income":
            monthly_income[month] += float(transaction.amount)
            current_balance += float(transaction.amount)
        else:
            monthly_expense[month] += float(transaction.amount)
            current_balance -= float(transaction.amount)

        balance_history.append({
            "date": transaction.operation_date,
            "balance": current_balance,
        })

    months = sorted(set(monthly_income.keys()) | set(monthly_expense.keys()))

    return {
        "income": float(income),
        "expense": float(expense),
        "balance": float(income - expense),
        "expenses_by_category": [
            {
                "category": category_name,
                "amount": float(amount),
            }
            for category_name, amount in expenses_by_category
        ],
        "income_expense_by_month": [
            {
                "month": month,
                "income": monthly_income[month],
                "expense": monthly_expense[month],
            }
            for month in months
        ],
        "balance_history": balance_history,
    }