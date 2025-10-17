from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

async def start():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="💳 Приобрести подписку", callback_data=f"top_up"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="🎦 Демонстрация работы бота", callback_data=f"show_work"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def next(msg_id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="💳 Приобрести подписку", callback_data=f"top_up:{msg_id}"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="📋 Инструкция к подключению", callback_data=f"to_menu:{msg_id}"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def back():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_menu"))
    row.append(1)
    return kb.adjust(*row).as_markup()