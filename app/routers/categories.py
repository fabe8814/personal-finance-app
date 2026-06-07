from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.category import Category
from app.models.transaction import Transaction


router = APIRouter(prefix="/categories", tags=["categories"])
templates = Jinja2Templates(directory="app/templates")


@router.get("")
def list_categories(request: Request, db: Session = Depends(get_db)):
    categories = db.query(
        Category,
        func.count(Transaction.id).label("transaction_count")
    ).outerjoin(
        Transaction,
        Transaction.category_id == Category.id
    ).group_by(
        Category.id
    ).order_by(
        Category.type,
        Category.name
    ).all()

    return templates.TemplateResponse(
        request,
        "categories.html",
        {
            "categories": categories,
            "error": None,
        }
    )


@router.post("/add")
def add_category(
    name: str = Form(...),
    type: str = Form(...),
    db: Session = Depends(get_db),
):
    category = Category(
        name=name.strip(),
        type=type,
    )

    db.add(category)
    db.commit()

    return RedirectResponse(url="/categories", status_code=303)


@router.post("/{category_id}/delete")
def delete_category(
    category_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    category = db.query(Category).filter(Category.id == category_id).first()

    if not category:
        return RedirectResponse(url="/categories", status_code=303)

    transaction_count = db.query(Transaction) \
        .filter(Transaction.category_id == category_id) \
        .count()

    if transaction_count > 0:
        categories = db.query(
            Category,
            func.count(Transaction.id).label("transaction_count")
        ).outerjoin(
            Transaction,
            Transaction.category_id == Category.id
        ).group_by(
            Category.id
        ).order_by(
            Category.type,
            Category.name
        ).all()

        return templates.TemplateResponse(
            request,
            "categories.html",
            {
                "categories": categories,
                "error": f"Категорию «{category.name}» нельзя удалить, потому что она используется в операциях.",
            }
        )

    db.delete(category)
    db.commit()

    return RedirectResponse(url="/categories", status_code=303)