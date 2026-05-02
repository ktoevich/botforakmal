import asyncio
import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from datetime import datetime

import database

# Вставьте сюда токен вашего бота
BOT_TOKEN = "8655081332:AAGdWrq1LR9_9yEm546CFxkdoGHFqe1Gxsg"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Состояния FSM (Конечный автомат)
class FinanceState(StatesGroup):
    waiting_for_amount = State()

# Главная клавиатура
def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="🟢 Доход")
    builder.button(text="🔴 Расход")
    builder.button(text="📊 Итоги за месяц")
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)

# Клавиатура категорий доходов
def get_income_categories_keyboard():
    builder = InlineKeyboardBuilder()
    categories = ["Зарплата", "Фриланс", "Подарки", "Инвестиции", "Другое"]
    for cat in categories:
        builder.button(text=cat, callback_data=f"cat_income_{cat}")
    builder.adjust(2)
    return builder.as_markup()

# Клавиатура категорий расходов
def get_expense_categories_keyboard():
    builder = InlineKeyboardBuilder()
    categories = ["Еда", "Одежда", "Транспорт", "Развлечения", "ЖКХ", "Связь", "Другое"]
    for cat in categories:
        builder.button(text=cat, callback_data=f"cat_expense_{cat}")
    builder.adjust(2)
    return builder.as_markup()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Я бот для учета доходов и расходов 💰\n\n"
        "Выбери действие на клавиатуре ниже:",
        reply_markup=get_main_keyboard()
    )

@dp.message(F.text == "🟢 Доход")
async def process_income_btn(message: types.Message):
    await message.answer("Выбери категорию дохода:", reply_markup=get_income_categories_keyboard())

@dp.message(F.text == "🔴 Расход")
async def process_expense_btn(message: types.Message):
    await message.answer("Выбери категорию расхода:", reply_markup=get_expense_categories_keyboard())

@dp.callback_query(F.data.startswith("cat_"))
async def process_category_selection(callback: types.CallbackQuery, state: FSMContext):
    # Данные имеют вид cat_income_Зарплата
    _, t_type, category = callback.data.split("_", 2)
    
    # Сохраняем во временное хранилище
    await state.update_data(type=t_type, category=category)
    await state.set_state(FinanceState.waiting_for_amount)
    
    action_text = "дохода" if t_type == "income" else "расхода"
    await callback.message.answer(f"Категория: {category}\nВведите сумму {action_text}:")
    await callback.answer()

@dp.message(FinanceState.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    try:
        # Заменяем запятую на точку для правильной конвертации
        amount = float(message.text.replace(',', '.'))
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число больше нуля.")
        return

    user_data = await state.get_data()
    t_type = user_data['type']
    category = user_data['category']
    
    # Сохраняем в БД
    database.add_transaction(message.from_user.id, t_type, category, amount)
    
    action_text = "Доход" if t_type == "income" else "Расход"
    await message.answer(f"✅ {action_text} на сумму {amount} успешно добавлен в категорию «{category}».")
    
    # Сбрасываем состояние
    await state.clear()

@dp.message(F.text == "📊 Итоги за месяц")
async def process_summary(message: types.Message):
    now = datetime.now()
    summary = database.get_monthly_summary(message.from_user.id, now.year, now.month)
    
    income = summary['income']
    expense = summary['expense']
    balance = income - expense
    
    text = (
        f"📊 <b>Итоги за текущий месяц ({now.strftime('%m.%Y')}):</b>\n\n"
        f"🟢 Доходы: <code>{income:.2f}</code>\n"
        f"🔴 Расходы: <code>{expense:.2f}</code>\n"
        f"➖➖➖➖➖➖➖➖➖➖\n"
        f"⚖️ Баланс: <code>{balance:.2f}</code>"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Подробно", callback_data="summary_details")
    
    await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())

@dp.callback_query(F.data == "summary_details")
async def process_summary_details(callback: types.CallbackQuery):
    now = datetime.now()
    details = database.get_monthly_details(callback.from_user.id, now.year, now.month)
    
    text = f"📋 <b>Детализация за {now.strftime('%m.%Y')}</b>\n\n"
    
    text += "🟢 <b>Доходы:</b>\n"
    if not details["income"]:
        text += "Нет доходов\n"
    else:
        for category, amount in details["income"]:
            text += f"— {category}: <code>{amount:.2f}</code>\n"
        
    text += "\n🔴 <b>Расходы:</b>\n"
    if not details["expense"]:
        text += "Нет расходов\n"
    else:
        for category, amount in details["expense"]:
            text += f"— {category}: <code>{amount:.2f}</code>\n"
        
    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()

async def main():
    database.init_db()
    logging.basicConfig(level=logging.INFO)
    print("Бот запущен...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
