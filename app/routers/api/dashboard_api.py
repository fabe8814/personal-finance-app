from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.models.transaction import Transaction


router = APIRouter(prefix="/api/dashboard", tags=["api dashboard"])


@router.get("")
def api_dashboard(db: Session = Depends(get_db)):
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

    return {
        "income": float(income),
        "expense": float(expense),
        "balance": float(balance),
        "transaction_count": transaction_count,
        "last_transactions": [
            {
                "id": transaction.id,
                "type": transaction.type,
                "amount": float(transaction.amount),
                "description": transaction.description,
                "operation_date": transaction.operation_date,
                "category": {
                    "id": transaction.category.id,
                    "name": transaction.category.name,
                    "type": transaction.category.type,
                },
            }
            for transaction in last_transactions
        ],
    }