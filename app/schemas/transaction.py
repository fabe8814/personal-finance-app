from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    type: Literal["income", "expense"]
    amount: float = Field(gt=0)
    category_id: int
    description: str | None = None
    operation_date: datetime
    telegram_id: str | None = None


class TransactionUpdate(BaseModel):
    type: Literal["income", "expense"]
    amount: float = Field(gt=0)
    category_id: int
    description: str | None = None
    operation_date: datetime


class CategoryInfo(BaseModel):
    id: int
    name: str
    type: str

    model_config = {
        "from_attributes": True
    }


class TransactionResponse(BaseModel):
    id: int
    type: str
    amount: float
    description: str | None
    operation_date: datetime
    category: CategoryInfo

    model_config = {
        "from_attributes": True
    }