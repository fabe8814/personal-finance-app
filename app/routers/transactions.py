from datetime import datetime

from fastapi import APIRouter, Request, Depends, Form, Query
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.transaction import Transaction
from app.models.category import Category
from app.models.user import User


router = APIRouter(prefix="/transactions", tags=["transactions"])
templates = Jinja2Templates(directory="app/templates")


@router.get("")
def list_transactions(
    request: Request,
    type: str | None = Query(None),
    category_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Transaction).options(joinedload(Transaction.category))

    if type:
        query = query.filter(Transaction.type == type)

    selected_category_id = None

    if category_id:
        selected_category_id = int(category_id)
        query = query.filter(Transaction.category_id == selected_category_id)

    if date_from:
        query = query.filter(Transaction.operation_date >= datetime.fromisoformat(date_from))

    if date_to:
        query = query.filter(Transaction.operation_date <= datetime.fromisoformat(date_to))

    if search:
        query = query.filter(Transaction.description.ilike(f"%{search}%"))

    transactions = query.order_by(Transaction.operation_date.desc()).all()
    categories = db.query(Category).order_by(Category.type, Category.name).all()

    return templates.TemplateResponse(
        request,
        "transactions.html",
        {
            "transactions": transactions,
            "categories": categories,
            "filters": {
                "type": type or "",
                "category_id": selected_category_id or "",
                "date_from": date_from or "",
                "date_to": date_to or "",
                "search": search or "",
            },
        }
    )


@router.get("/add")
def add_transaction_page(request: Request, db: Session = Depends(get_db)):
    categories = db.query(Category).order_by(Category.type, Category.name).all()

    return templates.TemplateResponse(
        request,
        "add_transaction.html",
        {
            "categories": categories,
            "transaction": None,
            "form_action": "/transactions/add",
            "page_title": "Добавить операцию",
        }
    )


@router.post("/add")
def add_transaction(
    type: str = Form(...),
    amount: float = Form(...),
    category_id: int = Form(...),
    description: str = Form(""),
    operation_date: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).first()

    if not user:
        user = User(username="default_user")
        db.add(user)
        db.commit()
        db.refresh(user)

    transaction = Transaction(
        user_id=user.id,
        category_id=category_id,
        type=type,
        amount=amount,
        description=description,
        operation_date=datetime.fromisoformat(operation_date),
    )

    db.add(transaction)
    db.commit()

    return RedirectResponse(url="/transactions", status_code=303)


@router.get("/{transaction_id}/edit")
def edit_transaction_page(
    transaction_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    categories = db.query(Category).order_by(Category.type, Category.name).all()

    if not transaction:
        return RedirectResponse(url="/transactions", status_code=303)

    return templates.TemplateResponse(
        request,
        "add_transaction.html",
        {
            "categories": categories,
            "transaction": transaction,
            "form_action": f"/transactions/{transaction_id}/edit",
            "page_title": "Редактировать операцию",
        }
    )


@router.post("/{transaction_id}/edit")
def edit_transaction(
    transaction_id: int,
    type: str = Form(...),
    amount: float = Form(...),
    category_id: int = Form(...),
    description: str = Form(""),
    operation_date: str = Form(...),
    db: Session = Depends(get_db),
):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    if transaction:
        transaction.type = type
        transaction.amount = amount
        transaction.category_id = category_id
        transaction.description = description
        transaction.operation_date = datetime.fromisoformat(operation_date)

        db.commit()

    return RedirectResponse(url="/transactions", status_code=303)


@router.post("/{transaction_id}/delete")
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    if transaction:
        db.delete(transaction)
        db.commit()

    return RedirectResponse(url="/transactions", status_code=303)