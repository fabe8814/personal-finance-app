from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
)
from app.services.transaction_service import (
    get_transactions,
    create_transaction,
    update_transaction,
    delete_transaction,
)


router = APIRouter(prefix="/api/transactions", tags=["api transactions"])


@router.get("", response_model=list[TransactionResponse])
def api_get_transactions(
    type: str | None = Query(None),
    category_id: int | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    return get_transactions(
        db=db,
        type=type,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )


@router.post("", response_model=TransactionResponse)
def api_create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_transaction(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{transaction_id}", response_model=TransactionResponse)
def api_update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
):
    try:
        transaction = update_transaction(db, transaction_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not transaction:
        raise HTTPException(status_code=404, detail="Операция не найдена")

    return transaction


@router.delete("/{transaction_id}")
def api_delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
):
    deleted = delete_transaction(db, transaction_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Операция не найдена")

    return {
        "status": "success",
        "message": "Операция удалена",
    }