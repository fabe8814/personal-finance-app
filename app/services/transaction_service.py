from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models.user import User
from app.models.category import Category
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate, TransactionUpdate


def get_or_create_user(db: Session, telegram_id: str | None = None) -> User:
    if telegram_id:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()

        if user:
            return user

        user = User(
            username=f"telegram_{telegram_id}",
            telegram_id=telegram_id,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    user = db.query(User).first()

    if user:
        return user

    user = User(username="default_user")
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_transactions(
    db: Session,
    type: str | None = None,
    category_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = None,
):
    query = db.query(Transaction).options(joinedload(Transaction.category))

    if type:
        query = query.filter(Transaction.type == type)

    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    if date_from:
        query = query.filter(Transaction.operation_date >= date_from)

    if date_to:
        query = query.filter(Transaction.operation_date <= date_to)

    if search:
        query = query.filter(Transaction.description.ilike(f"%{search}%"))

    return query.order_by(Transaction.operation_date.desc()).all()


def create_transaction(db: Session, data: TransactionCreate) -> Transaction:
    category = db.query(Category).filter(Category.id == data.category_id).first()

    if not category:
        raise ValueError("Категория не найдена")

    if category.type != data.type:
        raise ValueError("Тип операции не соответствует типу категории")

    user = get_or_create_user(db, data.telegram_id)

    transaction = Transaction(
        user_id=user.id,
        category_id=data.category_id,
        type=data.type,
        amount=data.amount,
        description=data.description,
        operation_date=data.operation_date,
    )

    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return transaction


def update_transaction(
    db: Session,
    transaction_id: int,
    data: TransactionUpdate,
) -> Transaction | None:
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    if not transaction:
        return None

    category = db.query(Category).filter(Category.id == data.category_id).first()

    if not category:
        raise ValueError("Категория не найдена")

    if category.type != data.type:
        raise ValueError("Тип операции не соответствует типу категории")

    transaction.type = data.type
    transaction.amount = data.amount
    transaction.category_id = data.category_id
    transaction.description = data.description
    transaction.operation_date = data.operation_date

    db.commit()
    db.refresh(transaction)

    return transaction


def delete_transaction(db: Session, transaction_id: int) -> bool:
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    if not transaction:
        return False

    db.delete(transaction)
    db.commit()

    return True