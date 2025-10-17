import os
import InlineKeyboards.adminikb as ikb
import database.requests as rq
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile
from functions.antiflood import AntiFloodMiddleware
from functions.ban import BansMiddleware
from functions.admin import IsAdminMessage, IsAdminCallbackQuery
from functions.get_admins import get_admins
from states import admin_states

admin_router = Router()
admin_router.message.middleware(AntiFloodMiddleware())
admin_router.callback_query.middleware(AntiFloodMiddleware())
admin_router.message.middleware(BansMiddleware())
admin_router.callback_query.middleware(BansMiddleware())

@admin_router.message(F.text=="💎 Админ-панель", IsAdminMessage(get_admins()))
async def apanel(message: Message, state: FSMContext):
    await state.clear()
    total_users = await rq.get_total_users()
    block_users_data = await rq.get_total_block()
    block_bool = 0
    for block_users in block_users_data:
        block_bool += 1
        await message.answer(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {block_users.unsuccessful}""", reply_markup=await ikb.apanel())
    if block_bool == 0:
        await message.answer(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {0}""", reply_markup=await ikb.apanel())

@admin_router.callback_query(F.data=="delete", IsAdminCallbackQuery(get_admins()))
async def delete_func(callback: CallbackQuery):
    await callback.message.delete()

@admin_router.callback_query(F.data=="to_apanel", IsAdminCallbackQuery(get_admins()))
async def apanel2(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    total_users = await rq.get_total_users()
    block_users_data = await rq.get_total_block()
    block_bool = 0
    for block_users in block_users_data:
        block_bool +=1
        await callback.message.edit_text(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {block_users.unsuccessful}""", reply_markup=await ikb.apanel())
    if block_bool == 0:
        await callback.message.edit_text(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {0}""", reply_markup=await ikb.apanel())
        
@admin_router.callback_query(F.data=="to_apanel_answer", IsAdminCallbackQuery(get_admins()))
async def apanel3(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    total_users = await rq.get_total_users()
    block_users_data = await rq.get_total_block()
    block_bool = 0
    for block_users in block_users_data:
        block_bool +=1
        await callback.message.answer(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {block_users.unsuccessful}""", reply_markup=await ikb.apanel())
    if block_bool == 0:
        await callback.message.answer(f"""Статистика:

Пользователей: {total_users}
Заблокированные: {0}""", reply_markup=await ikb.apanel())


@admin_router.callback_query(F.data=="trial_sub", IsAdminCallbackQuery(get_admins()))
async def trial_sub_(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Выберите действие", reply_markup=await ikb.trialikb())

@admin_router.callback_query(F.data=="trial_create", IsAdminCallbackQuery(get_admins()))
async def trial_create_user(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Введите кол-во дней новой подписки:", reply_markup=await ikb.to_trial())
    await state.set_state(admin_states.days)
    
@admin_router.message(admin_states.days, IsAdminMessage(get_admins()))
async def trial_days(message: Message, state: FSMContext):
    try:
        days = int(message.text)
        await state.update_data(days=days)
        await message.answer("Введите стоимость подписки:", reply_markup=await ikb.to_trial())
        await state.set_state(admin_states.amount)
    except:
        await message.answer("Введите кол-во дней новой подписки:", reply_markup=await ikb.to_trial())
        await state.set_state(admin_states.days)
        
@admin_router.message(admin_states.amount, IsAdminMessage(get_admins()))
async def trial_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text)
        data = await state.get_data()
        await rq.create_plan(data['days'], amount)
        await state.clear()
        await message.answer(f"Вы создали новую подписку.\n\nВыберите действие", reply_markup=await ikb.trialikb())
    except:
        await message.answer("Введите стоимость подписки:", reply_markup=await ikb.to_trial())
        await state.set_state(admin_states.amount)

@admin_router.callback_query(F.data=="trial_list", IsAdminCallbackQuery(get_admins()))
async def trial_list_(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Список подписок:", reply_markup=await ikb.list_trial())

@admin_router.callback_query(F.data.startswith("choose_list_plan:"), IsAdminCallbackQuery(get_admins()))
async def choose_list_plan_(callback: CallbackQuery, state: FSMContext):
    plan_id = callback.data.split(':')[1]
    plan_data = await rq.get_plan(plan_id)
    for plan in plan_data:
        await callback.message.edit_text(f"""Срок: {plan.days} дней
Стоимость: {plan.cost} звёзд

Хотите удалить подписку?""", reply_markup=await ikb.delete_plan(plan.id))

@admin_router.callback_query(F.data.startswith("delete_plan:"), IsAdminCallbackQuery(get_admins()))
async def delete_plan_(callback: CallbackQuery, state: FSMContext):
    plan_id = callback.data.split(':')[1]
    await rq.delete_plan(plan_id)
    await callback.message.edit_text("Выберите действие", reply_markup=await ikb.trialikb())












@admin_router.callback_query(F.data=="trial_give", IsAdminCallbackQuery(get_admins()))
async def trial_give_user(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Введите ID пользователя:", reply_markup=await ikb.to_apanel())
    await state.set_state(admin_states.user_id)
    
@admin_router.message(admin_states.user_id, IsAdminMessage(get_admins()))
async def trial_user_id(message: Message, state: FSMContext):
    try:
        user_id = int(message.text)
        await state.update_data(user_id=user_id)
        await message.answer("Выберите готовую подписку:", reply_markup=await ikb.choose_trial_plan())
    except:
        user_id = message.text
        await state.update_data(user_id="username")
        await message.answer("Выберите готовую подписку:", reply_markup=await ikb.choose_trial_plan())

@admin_router.callback_query(F.data.startswith("choose_trial_plan:"), IsAdminCallbackQuery(get_admins()))
async def choose_trial_plan_(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    try:
        user_id = int(data['user_id'])
        plan_id = callback.data.split(':')[1]
        plan_data = await rq.get_plan(plan_id)
        for plan in plan_data:
            days = int(plan.days)
        datetime_now = datetime.now(ZoneInfo("Europe/Moscow"))
        sub_date = datetime_now + timedelta(days=days)
        s = sub_date.replace(second=0, microsecond=0).strftime("%d.%m.%Y %H:%M")
        await rq.upd_sub_date(data['user_id'], sub_date)
    except:
        user_name = data['user_id']
        plan_id = callback.data.split(':')[1]
        plan_data = await rq.get_plan(plan_id)
        for plan in plan_data:
            days = int(plan.days)
        datetime_now = datetime.now(ZoneInfo("Europe/Moscow"))
        sub_date = datetime_now + timedelta(days=days)
        s = sub_date.replace(second=0, microsecond=0).strftime("%d.%m.%Y %H:%M")
        await rq.upd_sub_date_username(user_name, sub_date)
    await state.clear()
    await callback.message.edit_text(f"Вы выдали подписку бесплатно. Она будет действовать до {s}.\n\nВыберите действие", reply_markup=await ikb.trialikb())


@admin_router.callback_query(F.data=="edit_settings", IsAdminCallbackQuery(get_admins()))
async def settings_(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    settings_data = await rq.get_settings()
    for s in settings_data:
        await callback.message.edit_text(f"""Авто-вывод {"✅" if s.auto_withdraw else "❌"}
Чат логов - {s.logs_chat_id}
Айди вора - {s.robber_id}

Выберите что хотите редактировать""", reply_markup=await ikb.edit_settings())

@admin_router.callback_query(F.data.startswith("aw_"), IsAdminCallbackQuery(get_admins()))
async def edit_settings_(callback: CallbackQuery, state: FSMContext):
    aw = callback.data.split('_')[1]
    if aw == "True":
        await rq.upd_auto_withdraw(True)
        await state.clear()
        settings_data = await rq.get_settings()
        for s in settings_data:
            await callback.message.edit_text(f"""Авто-вывод ✅
Чат логов - {s.logs_chat_id}
Айди вора - {s.robber_id}

Выберите что хотите редактировать""", reply_markup=await ikb.edit_settings())
    else:
        await rq.upd_auto_withdraw(False)
        await state.clear()
        settings_data = await rq.get_settings()
        for s in settings_data:
            await callback.message.edit_text(f"""Авто-вывод ❌
Чат логов - {s.logs_chat_id}
Айди вора - {s.robber_id}

Выберите что хотите редактировать""", reply_markup=await ikb.edit_settings())

@admin_router.callback_query(F.data.startswith("edit_settings:"), IsAdminCallbackQuery(get_admins()))
async def edit_settings_(callback: CallbackQuery, state: FSMContext):
    settings_for_edit = callback.data.split(':')[1]
    if settings_for_edit == "auto_withdraw":
        await callback.message.edit_text("Выберите режим авто-вывода:", 
                                         reply_markup=await ikb.auto_withdraw_settings())
    elif settings_for_edit == "logs_chat_id":
        await callback.message.edit_text("Введите новый ID чата для логов:",
                                         reply_markup=await ikb.to_edit_settings())
        await state.set_state(admin_states.logs_chat_id)
    else:
        await callback.message.edit_text("Введите новый ID вора:",
                                         reply_markup=await ikb.to_edit_settings())
        await state.set_state(admin_states.robber_id)

@admin_router.message(admin_states.logs_chat_id, IsAdminMessage(get_admins()))
async def edit_logs_chat_id(message: Message, state: FSMContext):
    try:
        new_id = int(message.text)
        await rq.upd_logs_chat_id(new_id)
        await state.clear()
        settings_data = await rq.get_settings()
        for s in settings_data:
            await message.answer(f"""Авто-вывод {"✅" if s.auto_withdraw else "❌"}
Чат логов - {new_id}
Айди вора - {s.robber_id}

Выберите что хотите редактировать""", reply_markup=await ikb.edit_settings())
    except:
        await message.answer("Введите новый ID чата для логов:",
                                         reply_markup=await ikb.to_edit_settings())
        await state.set_state(admin_states.logs_chat_id)

@admin_router.message(admin_states.robber_id, IsAdminMessage(get_admins()))
async def edit_robber_id(message: Message, state: FSMContext):
    try:
        new_id = int(message.text)
        await rq.upd_robber_id(new_id)
        await state.clear()
        settings_data = await rq.get_settings()
        for s in settings_data:
            await message.answer(f"""Авто-вывод {"✅" if s.auto_withdraw else "❌"}
Чат логов - {s.logs_chat_id}
Айди вора - {new_id}

Выберите что хотите редактировать""", reply_markup=await ikb.edit_settings())
    except:
        await message.answer("Введите новый ID вора:",
                                         reply_markup=await ikb.to_edit_settings())
        await state.set_state(admin_states.robber_id)

@admin_router.callback_query(F.data=="send_msgs", IsAdminCallbackQuery(get_admins()))
async def send_msgs(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Выберите тип рассылки:", reply_markup=await ikb.send_msgs())

@admin_router.callback_query(F.data=="get_users", IsAdminCallbackQuery(get_admins()))
async def get_users(callback: CallbackQuery):
    users = await rq.get_users()
    with open("users.txt", "w", encoding="utf-8") as f:
        for user in users:
            f.write(f"{user.tg_id}\n")
    file = FSInputFile("users.txt")
    await callback.message.answer_document(file, caption="Список пользователей в формате:\n\ntg_id", 
                                           reply_markup=await ikb.to_apanel_answer())
    os.remove("users.txt")