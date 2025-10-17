import database.requests as rq
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

async def back():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_menu"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choose_plan():
    kb = InlineKeyboardBuilder()
    row = []
    plans_data = await rq.get_plans()
    for p in plans_data:
        kb.add(InlineKeyboardButton(text=f"Срок: {p.days} дней | Цена: {p.cost} ⭐️", callback_data=f"choose_plan:{p.id}"))
        row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_menu"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choose_plan_show_work():
    kb = InlineKeyboardBuilder()
    row = []
    plans_data = await rq.get_plans()
    for p in plans_data:
        kb.add(InlineKeyboardButton(text=f"Срок: {p.days} дней | Цена: {p.cost} ⭐️", callback_data=f"choose_plan:{p.id}"))
        row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="show_work"))
    row.append(1)
    return kb.adjust(*row).as_markup()

def pay_stars(stars):
    kb = InlineKeyboardBuilder()
    kb.button(text=f"Оплатить ⭐️ {stars}", pay=True)
    return kb.as_markup()
