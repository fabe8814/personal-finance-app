from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.category import Category
from app.models.transaction import Transaction
from app.schemas.category import CategoryCreate


def get_categories_with_count(db: Session):
    result = db.query(
        Category,
        func.count(Transaction.id).label("transaction_count"),
        func.coalesce(func.sum(Transaction.amount), 0).label("total_amount"),
    ).outerjoin(
        Transaction,
        Transaction.category_id == Category.id
    ).group_by(
        Category.id
    ).order_by(
        Category.type,
        Category.name
    ).all()

    return [
        {
            "id": category.id,
            "name": category.name,
            "type": category.type,
            "transaction_count": transaction_count,
            "total_amount": float(total_amount),
        }
        for category, transaction_count, total_amount in result
    ]


def create_category(db: Session, data: CategoryCreate) -> Category:
    category = Category(
        name=data.name.strip(),
        type=data.type,
    )

    db.add(category)
    db.commit()
    db.refresh(category)

    return category


def delete_category(db: Session, category_id: int) -> tuple[bool, str | None]:
    category = db.query(Category).filter(Category.id == category_id).first()

    if not category:
        return False, "Категория не найдена"

    transaction_count = db.query(Transaction) \
        .filter(Transaction.category_id == category_id) \
        .count()

    if transaction_count > 0:
        return False, "Категория используется в операциях"

    db.delete(category)
    db.commit()

    return True, None