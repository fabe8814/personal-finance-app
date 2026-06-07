from sqlalchemy import Column, Integer, Numeric, ForeignKey, String
from sqlalchemy.orm import relationship

from app.database import Base


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)

    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    limit_amount = Column(Numeric(12, 2), nullable=False)
    period = Column(String, nullable=False, default="month")

    category = relationship("Category")