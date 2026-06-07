from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.models.user import User
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.goal import Goal

from app.routers import web, transactions, analytics, categories, budgets, goals
from app.routers.api import transactions_api, categories_api, dashboard_api, analytics_api


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Personal Finance App")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(web.router)
app.include_router(transactions.router)
app.include_router(analytics.router)
app.include_router(categories.router)
app.include_router(budgets.router)
app.include_router(goals.router)
app.include_router(transactions_api.router)
app.include_router(categories_api.router)
app.include_router(dashboard_api.router)
app.include_router(analytics_api.router)