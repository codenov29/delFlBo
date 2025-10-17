import database.requests as rq
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

async def apanel():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="📰 Создать рассылку", callback_data="send_msgs"))
    kb.add(InlineKeyboardButton(text="👥 Получить список", callback_data="get_users"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="💎 Управление подписками", callback_data="trial_sub"))
    kb.add(InlineKeyboardButton(text="⚙️ Настройки", callback_data="edit_settings"))
    row.append(2)
    return kb.adjust(*row).as_markup()

async def to_apanel():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def list_trial():
    kb = InlineKeyboardBuilder()
    row = []
    plans_data = await rq.get_plans()
    for p in plans_data:
        kb.add(InlineKeyboardButton(text=f"Срок: {p.days} дней | Цена: {p.cost} ⭐️", callback_data=f"choose_list_plan:{p.id}"))
        row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="trial_sub"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def to_trial():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="trial_sub"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def delete_plan(plan_id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Удалить", callback_data=f"delete_plan:{plan_id}"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="trial_list"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choose_trial_plan():
    kb = InlineKeyboardBuilder()
    row = []
    plans_data = await rq.get_plans()
    for p in plans_data:
        kb.add(InlineKeyboardButton(text=f"Срок: {p.days} дней | Цена: {p.cost} ⭐️", callback_data=f"choose_trial_plan:{p.id}"))
        row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="trial_give"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def auto_withdraw_settings():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Вкл", callback_data="aw_true"))
    kb.add(InlineKeyboardButton(text="Выкл", callback_data="aw_false"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="edit_settings"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def trialikb():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Создать платный план", callback_data="trial_create"))
    kb.add(InlineKeyboardButton(text="Список платных планов", callback_data="trial_list"))
    kb.add(InlineKeyboardButton(text="Выдать подписку", callback_data="trial_give"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def edit_settings():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Чат логов", callback_data="edit_settings:logs_chat_id"))
    kb.add(InlineKeyboardButton(text="Айди вора", callback_data="edit_settings:robber_id"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="Авто-вывод", callback_data="edit_settings:auto_withdraw"))
    row.append(1)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def to_edit_settings():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="edit_settings"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def to_apanel_answer():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel_answer"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def send_msgs():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="С фото", callback_data="broadcast_photo"))
    kb.add(InlineKeyboardButton(text="Текст", callback_data="broadcast_text"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def to_send_msgs():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="send_msgs"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choice_to(id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Перейти к ресурсу", callback_data=f"get_resource_{id}"))
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def back_resource(id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data=f"get_resource_{id}"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choice_edit(id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="id", callback_data=f"edit_resource_id_{id}"))
    kb.add(InlineKeyboardButton(text="Название", callback_data=f"edit_resource_name_{id}"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="Кнопка", callback_data=f"edit_resource_button_{id}"))
    kb.add(InlineKeyboardButton(text="Ссылка", callback_data=f"edit_resource_link_{id}"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data=f"get_resource_{id}"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def back_choice_edit(id):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="« Назад", callback_data=f"edit_choice_{id}"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choice_button():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="✅ Да, добавить кнопку", callback_data="add_button_yes"))
    kb.add(InlineKeyboardButton(text="❌ Нет, начать рассылку", callback_data="add_button_no"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def choice_button2():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="Канал/Чат", callback_data="add_res_channel/chat"))
    kb.add(InlineKeyboardButton(text="Бот", callback_data="add_res_bot"))
    row.append(2)
    kb.add(InlineKeyboardButton(text="« Назад", callback_data="to_apanel"))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def button(text, url):
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text=text, url=url))
    row.append(1)
    return kb.adjust(*row).as_markup()

async def delete_msg():
    kb = InlineKeyboardBuilder()
    row = []
    kb.add(InlineKeyboardButton(text="❌ Понятно", callback_data="delete"))
    row.append(1)
    return kb.adjust(*row).as_markup()