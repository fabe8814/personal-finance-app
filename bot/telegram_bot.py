import os
from datetime import datetime

import httpx
from dotenv import load_dotenv
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)


load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
WEB_APP_URL = os.getenv("WEB_APP_URL", "http://127.0.0.1:8000")


(
    SELECT_CATEGORY,
    ENTER_AMOUNT,
    ENTER_DESCRIPTION,
    ENTER_NEW_CATEGORY_NAME,
    CREATE_CATEGORY_SELECT_TYPE,
    CREATE_CATEGORY_ENTER_NAME,
) = range(6)


MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["Добавить расход", "Добавить доход"],
        ["Баланс", "Категории"],
        ["Создать категорию", "Открыть веб-приложение"],
    ],
    resize_keyboard=True,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я помогу вести учет личных финансов.\n\n"
        "Выбери действие в меню ниже.",
        reply_markup=MAIN_MENU,
    )


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Выбери действие:",
        reply_markup=MAIN_MENU,
    )


async def add_expense_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    context.user_data["transaction_type"] = "expense"

    await show_category_selection(update, "expense")

    return SELECT_CATEGORY


async def add_income_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    context.user_data["transaction_type"] = "income"

    await show_category_selection(update, "income")

    return SELECT_CATEGORY


async def show_category_selection(update: Update, category_type: str):
    categories = await get_categories()

    filtered_categories = [
        category for category in categories
        if category["type"] == category_type
    ]

    buttons = []

    for category in filtered_categories:
        buttons.append([
            InlineKeyboardButton(
                category["name"],
                callback_data=f"category:{category['id']}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "Создать новую категорию",
            callback_data=f"new_category:{category_type}",
        )
    ])

    keyboard = InlineKeyboardMarkup(buttons)

    type_text = "расхода" if category_type == "expense" else "дохода"

    await update.message.reply_text(
        f"Выбери категорию для {type_text}:",
        reply_markup=keyboard,
    )


async def category_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("category:"):
        category_id = int(data.split(":")[1])
        context.user_data["category_id"] = category_id

        await query.message.reply_text("Введи сумму операции:")
        return ENTER_AMOUNT

    if data.startswith("new_category:"):
        category_type = data.split(":")[1]
        context.user_data["new_category_type"] = category_type

        await query.message.reply_text("Введи название новой категории:")
        return ENTER_NEW_CATEGORY_NAME


async def create_category_for_transaction(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    category_name = update.message.text.strip()
    category_type = context.user_data["new_category_type"]

    if not category_name:
        await update.message.reply_text("Название категории не может быть пустым.")
        return ENTER_NEW_CATEGORY_NAME

    category = await create_category(category_name, category_type)

    if not category:
        await update.message.reply_text("Не удалось создать категорию.")
        return ConversationHandler.END

    context.user_data["category_id"] = category["id"]

    await update.message.reply_text(
        f"Категория «{category['name']}» создана.\n"
        "Теперь введи сумму операции:"
    )

    return ENTER_AMOUNT


async def enter_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount_raw = update.message.text.strip().replace(",", ".")

    try:
        amount = float(amount_raw)
    except ValueError:
        await update.message.reply_text("Сумма должна быть числом. Например: 500 или 1200.50")
        return ENTER_AMOUNT

    if amount <= 0:
        await update.message.reply_text("Сумма должна быть больше нуля.")
        return ENTER_AMOUNT

    context.user_data["amount"] = amount

    await update.message.reply_text(
        "Введи описание операции.\n"
        "Например: магазин, зарплата, кафе.\n\n"
        "Если описание не нужно — напиши `-`."
    )

    return ENTER_DESCRIPTION


async def enter_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    description = update.message.text.strip()

    if description == "-":
        description = ""

    payload = {
        "type": context.user_data["transaction_type"],
        "amount": context.user_data["amount"],
        "category_id": context.user_data["category_id"],
        "description": description,
        "operation_date": datetime.now().isoformat(),
        "telegram_id": str(update.effective_user.id),
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/api/transactions",
            json=payload,
        )

    if response.status_code not in (200, 201):
        await update.message.reply_text(
            f"Не удалось сохранить операцию.\n{response.text}",
            reply_markup=MAIN_MENU,
        )
        return ConversationHandler.END

    transaction_type = context.user_data["transaction_type"]
    type_text = "Доход" if transaction_type == "income" else "Расход"

    await update.message.reply_text(
        f"{type_text} сохранен.\n"
        f"Сумма: {context.user_data['amount']} ₽\n"
        f"Описание: {description or '-'}",
        reply_markup=MAIN_MENU,
    )

    context.user_data.clear()

    return ConversationHandler.END


async def show_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/api/dashboard")

    if response.status_code != 200:
        await update.message.reply_text("Не удалось получить баланс.")
        return

    data = response.json()

    await update.message.reply_text(
        f"Баланс: {data['balance']} ₽\n"
        f"Доходы: {data['income']} ₽\n"
        f"Расходы: {data['expense']} ₽\n"
        f"Операций: {data['transaction_count']}",
        reply_markup=MAIN_MENU,
    )


async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    categories = await get_categories()

    if not categories:
        await update.message.reply_text("Категории пока не созданы.")
        return

    income = []
    expense = []

    for category in categories:
        amount = category.get("total_amount", 0)

        line = (
            f"- {category['name']}: "
            f"{amount:.2f} ₽ "
            f"({category['transaction_count']} оп.)"
        )

        if category["type"] == "income":
            income.append(line)
        else:
            expense.append(line)

    text = "Категории:\n\n"

    if income:
        text += "Доходы:\n" + "\n".join(income) + "\n\n"

    if expense:
        text += "Расходы:\n" + "\n".join(expense)

    await update.message.reply_text(text, reply_markup=MAIN_MENU)


async def create_category_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [
            InlineKeyboardButton("Расход", callback_data="create_category_type:expense"),
            InlineKeyboardButton("Доход", callback_data="create_category_type:income"),
        ]
    ]

    await update.message.reply_text(
        "Выбери тип категории:",
        reply_markup=InlineKeyboardMarkup(buttons),
    )

    return CREATE_CATEGORY_SELECT_TYPE


async def create_category_type_selected(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    query = update.callback_query
    await query.answer()

    category_type = query.data.split(":")[1]
    context.user_data["create_category_type"] = category_type

    await query.message.reply_text("Введи название категории:")

    return CREATE_CATEGORY_ENTER_NAME


async def create_category_name_entered(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    name = update.message.text.strip()
    category_type = context.user_data["create_category_type"]

    if not name:
        await update.message.reply_text("Название категории не может быть пустым.")
        return CREATE_CATEGORY_ENTER_NAME

    category = await create_category(name, category_type)

    if not category:
        await update.message.reply_text(
            "Не удалось создать категорию.",
            reply_markup=MAIN_MENU,
        )
        return ConversationHandler.END

    type_text = "Доход" if category_type == "income" else "Расход"

    await update.message.reply_text(
        f"Категория создана.\n"
        f"Название: {category['name']}\n"
        f"Тип: {type_text}",
        reply_markup=MAIN_MENU,
    )

    context.user_data.clear()

    return ConversationHandler.END


async def open_web(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Веб-приложение: {WEB_APP_URL}",
        reply_markup=MAIN_MENU,
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "Действие отменено.",
        reply_markup=MAIN_MENU,
    )

    return ConversationHandler.END


async def get_categories() -> list[dict]:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/api/categories")

    if response.status_code != 200:
        return []

    return response.json()


async def create_category(name: str, category_type: str) -> dict | None:
    payload = {
        "name": name,
        "type": category_type,
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/api/categories",
            json=payload,
        )

    if response.status_code not in (200, 201):
        return None

    return response.json()


def main():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN в .env")

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    transaction_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Добавить расход$"), add_expense_start),
            MessageHandler(filters.Regex("^Добавить доход$"), add_income_start),
        ],
        states={
            SELECT_CATEGORY: [
                CallbackQueryHandler(category_selected, pattern="^(category|new_category):")
            ],
            ENTER_NEW_CATEGORY_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, create_category_for_transaction)
            ],
            ENTER_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_amount)
            ],
            ENTER_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_description)
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex("^Отмена$"), cancel),
        ],
    )

    category_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Создать категорию$"), create_category_start),
        ],
        states={
            CREATE_CATEGORY_SELECT_TYPE: [
                CallbackQueryHandler(
                    create_category_type_selected,
                    pattern="^create_category_type:",
                )
            ],
            CREATE_CATEGORY_ENTER_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, create_category_name_entered)
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex("^Отмена$"), cancel),
        ],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", main_menu))

    app.add_handler(transaction_conversation)
    app.add_handler(category_conversation)

    app.add_handler(MessageHandler(filters.Regex("^Баланс$"), show_balance))
    app.add_handler(MessageHandler(filters.Regex("^Категории$"), show_categories))
    app.add_handler(MessageHandler(filters.Regex("^Открыть веб-приложение$"), open_web))

    print("Telegram bot started")
    app.run_polling()


if __name__ == "__main__":
    main()