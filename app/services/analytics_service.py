import os
from collections import defaultdict
from datetime import datetime

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.transaction import Transaction
from app.models.category import Category


CHARTS_DIR = "app/static/charts"

os.makedirs(CHARTS_DIR, exist_ok=True)


def apply_period_filter(query, date_from: datetime | None, date_to: datetime | None):
    if date_from:
        query = query.filter(Transaction.operation_date >= date_from)

    if date_to:
        query = query.filter(Transaction.operation_date <= date_to)

    return query


def generate_expense_chart(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> str:
    query = db.query(
        Category.name,
        func.sum(Transaction.amount)
    ).join(
        Transaction,
        Transaction.category_id == Category.id
    ).filter(
        Transaction.type == "expense"
    )

    query = apply_period_filter(query, date_from, date_to)

    result = query.group_by(Category.name).all()

    labels = [row[0] for row in result]
    values = [float(row[1]) for row in result]

    chart_file = "expenses_by_category.png"
    chart_path = os.path.join(CHARTS_DIR, chart_file)

    plt.figure(figsize=(7, 5))

    if values:
        plt.pie(values, labels=labels, autopct="%1.1f%%")
        plt.title("Расходы по категориям")
    else:
        plt.text(0.5, 0.5, "Нет данных", ha="center")

    plt.tight_layout()
    plt.savefig(chart_path)
    plt.close()

    return f"/static/charts/{chart_file}"


def generate_income_expense_chart(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> str:
    query = db.query(Transaction).order_by(Transaction.operation_date)
    query = apply_period_filter(query, date_from, date_to)

    transactions = query.all()

    monthly_income = defaultdict(float)
    monthly_expense = defaultdict(float)

    for transaction in transactions:
        month = transaction.operation_date.strftime("%Y-%m")

        if transaction.type == "income":
            monthly_income[month] += float(transaction.amount)
        else:
            monthly_expense[month] += float(transaction.amount)

    months = sorted(set(monthly_income.keys()) | set(monthly_expense.keys()))

    incomes = [monthly_income[month] for month in months]
    expenses = [monthly_expense[month] for month in months]

    chart_file = "income_expense_by_month.png"
    chart_path = os.path.join(CHARTS_DIR, chart_file)

    x = range(len(months))

    plt.figure(figsize=(9, 5))

    if months:
        plt.bar(x, incomes, width=0.4, label="Доходы")
        plt.bar([i + 0.4 for i in x], expenses, width=0.4, label="Расходы")
        plt.xticks([i + 0.2 for i in x], months, rotation=20)
        plt.title("Доходы и расходы по месяцам")
        plt.legend()
    else:
        plt.text(0.5, 0.5, "Нет данных", ha="center")

    plt.tight_layout()
    plt.savefig(chart_path)
    plt.close()

    return f"/static/charts/{chart_file}"


def generate_balance_chart(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> str:
    query = db.query(Transaction).order_by(Transaction.operation_date)
    query = apply_period_filter(query, date_from, date_to)

    transactions = query.all()

    labels = []
    balances = []

    current_balance = 0

    for transaction in transactions:
        if transaction.type == "income":
            current_balance += float(transaction.amount)
        else:
            current_balance -= float(transaction.amount)

        labels.append(transaction.operation_date.strftime("%d.%m"))
        balances.append(current_balance)

    chart_file = "balance_chart.png"
    chart_path = os.path.join(CHARTS_DIR, chart_file)

    plt.figure(figsize=(9, 5))

    if balances:
        plt.plot(labels, balances)
        plt.xticks(rotation=30)
        plt.title("Динамика баланса")
    else:
        plt.text(0.5, 0.5, "Нет данных", ha="center")

    plt.tight_layout()
    plt.savefig(chart_path)
    plt.close()

    return f"/static/charts/{chart_file}"


def get_top_expenses(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
):
    query = db.query(Transaction).filter(Transaction.type == "expense")
    query = apply_period_filter(query, date_from, date_to)

    return query.order_by(Transaction.amount.desc()).limit(5).all()


def get_analytics_summary(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
):
    income_query = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "income")

    expense_query = db.query(func.coalesce(func.sum(Transaction.amount), 0)) \
        .filter(Transaction.type == "expense")

    income_query = apply_period_filter(income_query, date_from, date_to)
    expense_query = apply_period_filter(expense_query, date_from, date_to)

    income = income_query.scalar()
    expense = expense_query.scalar()
    balance = income - expense

    return income, expense, balance