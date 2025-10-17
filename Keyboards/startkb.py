from aiogram.types import KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from functions.get_admins import get_admins

async def menu(user_id):
    kb = ReplyKeyboardBuilder()
    admins_list = get_admins()
    row = []
    kb.add(KeyboardButton(text="🏠 Меню"))
    row.append(1)
    if user_id in admins_list:  
        kb.add(KeyboardButton(text="💎 Админ-панель"))
        row.append(1)
    return kb.adjust(*row).as_markup(resize_keyboard=True)