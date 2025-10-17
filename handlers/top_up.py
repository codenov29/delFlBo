import random
import json
import time
import asyncio
import database.requests as rq
import InlineKeyboards.top_upikb as ikb
from uuid import uuid4
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta
from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, LabeledPrice, PreCheckoutQuery
from functions.antiflood import AntiFloodMiddleware
from functions.ban import BansMiddleware

top_up_router = Router()
top_up_router.message.middleware(AntiFloodMiddleware())
top_up_router.callback_query.middleware(AntiFloodMiddleware())
top_up_router.message.middleware(BansMiddleware())
top_up_router.callback_query.middleware(BansMiddleware())

EXP_SECONDS = 20 * 60

INVOICE_TASKS: dict[str, asyncio.Task] = {}
INVOICE_MSG: dict[str, tuple[int, int]] = {}   # iid -> (chat_id, message_id)
PAID_INVOICES: set[str] = set()                # iid, которые уже оплачены

async def _expire_invoice_message(bot: Bot, chat_id: int, msg_id: int, exp_ts: int, iid: str):
    """Через exp_ts удаляем инвойс и пишем пользователю, что счёт истёк — если он ещё не оплачен."""
    delay = max(0, exp_ts - int(time.time()))
    try:
        await asyncio.sleep(delay)
        # если уже оплатили — молча выходим
        if iid in PAID_INVOICES:
            return

        try:
            await bot.delete_message(chat_id=chat_id, message_id=msg_id)
        except Exception:
            pass

        try:
            await bot.send_message(chat_id, "⏰ Счёт истёк.")
        except Exception:
            pass
    finally:
        # уборка трекинга
        INVOICE_TASKS.pop(iid, None)
        INVOICE_MSG.pop(iid, None)
        PAID_INVOICES.discard(iid)

@top_up_router.callback_query(F.data=="top_up")
async def top_up_(callback: CallbackQuery):
    await callback.message.delete()
    user_data = await rq.get_user(callback.from_user.id)
    for user in user_data:
        if user.subscribe_date != None and user.subscribe_date > datetime.now():
            sub_date = user.subscribe_date
            s = sub_date.replace(second=0, microsecond=0).strftime("%d.%m.%Y %H:%M")
            await callback.message.answer(f"Ваша текущая подписка действительна до {s}\n\n<b>💸 Выберите платный план:</b>", 
                                          reply_markup=await ikb.choose_plan())
        else:
            await callback.message.answer("<b>💸 Выберите платный план:</b>", reply_markup=await ikb.choose_plan())

@top_up_router.callback_query(F.data.startswith("top_up:"))
async def top_up_show_work(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    msg_id = callback.data.split(':')[1]
    await callback.message.delete()
    await bot.delete_messages(user_id, [int(msg_id), int(msg_id)+1, int(msg_id)+2])
    user_data = await rq.get_user(callback.from_user.id)
    for user in user_data:
        if user.subscribe_date != None and user.subscribe_date > datetime.now():
            sub_date = user.subscribe_date
            s = sub_date.replace(second=0, microsecond=0).strftime("%d.%m.%Y %H:%M")
            await callback.message.answer(f"Ваша текущая подписка действительна до {s}\n\n<b>💸 Выберите платный план:</b>", 
                                          reply_markup=await ikb.choose_plan_show_work())
        else:
            await callback.message.answer("<b>💸 Выберите платный план:</b>", reply_markup=await ikb.choose_plan_show_work())

@top_up_router.callback_query(F.data.startswith("choose_plan:"))
async def stars(callback: CallbackQuery, state: FSMContext, bot: Bot):
    user_id = callback.from_user.id
    message_id = callback.message.message_id
    await bot.delete_message(chat_id=user_id, message_id=message_id)

    plan_id_str = callback.data.split(':')[1]
    plan_data = await rq.get_plan(plan_id_str)

    try:
        for p in plan_data:
            plan_id_db = getattr(p, "id", plan_id_str)
            top_up_stars = int(p.cost)

            prices = [LabeledPrice(label="XTR", amount=top_up_stars)]

            exp_ts = int(time.time()) + EXP_SECONDS
            iid = uuid4().hex  # уникальный id инвойса

            payload = json.dumps(
                {"iid": iid, "u": user_id, "plan_id": plan_id_db, "stars": top_up_stars, "exp": exp_ts},
                separators=(',', ':')
            )

            sent = await callback.message.answer_invoice(
                title="Пополнение",
                description=f"Пополнение на {top_up_stars} ⭐️. Оплатите счёт в течение 20 минут.",
                prices=prices,
                provider_token="",   # Stars → пусто
                payload=payload,
                currency="XTR",
                reply_markup=ikb.pay_stars(top_up_stars)
            )

            # трекаем сообщение инвойса и запускаем таймер «протухания»
            INVOICE_MSG[iid] = (user_id, sent.message_id)
            task = asyncio.create_task(_expire_invoice_message(bot, user_id, sent.message_id, exp_ts, iid))
            INVOICE_TASKS[iid] = task

    except Exception as e:
        print(e)
        await callback.message.answer("❌ Произошла ошибка, попробуйте в другой раз", reply_markup=await ikb.back())

@top_up_router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    try:
        data = json.loads(pre_checkout_query.invoice_payload)
        exp_ts = int(data.get("exp", 0) or 0)
        if int(time.time()) > exp_ts:
            await pre_checkout_query.answer(ok=False, error_message="⏰ Счёт истёк.")
            return

        # базовая валидация
        _ = data["u"]; _ = data["plan_id"]; int(data["stars"])
        await pre_checkout_query.answer(ok=True)
    except Exception:
        await pre_checkout_query.answer(ok=False, error_message="Неверные данные платежа")

@top_up_router.message(F.successful_payment)
async def success_payment_handler(message: Message):
    # парсим payload
    try:
        data = json.loads(message.successful_payment.invoice_payload)
    except Exception:
        await message.answer("⚠️ Платёж получен, но не удалось распознать данные. Свяжитесь с поддержкой.")
        return

    exp_ts = int(data.get("exp", 0) or 0)
    iid = data.get("iid")  # наш уникальный id инвойса

    # помечаем как оплаченный (чтобы таймер, если проснётся, ничего не шёлкал)
    if iid:
        PAID_INVOICES.add(iid)
        # пробуем отменить таймер
        t = INVOICE_TASKS.pop(iid, None)
        if t:
            t.cancel()
        # удалим исходный инвойс, если известен
        chat_msg = INVOICE_MSG.pop(iid, None)
        if chat_msg:
            c, mid = chat_msg
            try:
                await message.bot.delete_message(chat_id=c, message_id=mid)
            except Exception:
                pass

    user_id = str(data.get("u"))
    plan_id = data.get("plan_id")
    amount_stars = int(data.get("stars", 0) or 0)

    # продлеваем подписку
    plan_data = await rq.get_plan(plan_id)
    for plan in plan_data:
        days = int(plan.days)
    datetime_now = datetime.now(ZoneInfo("Europe/Moscow"))
    sub_date = datetime_now + timedelta(days=days)
    s = sub_date.replace(second=0, microsecond=0).strftime("%d.%m.%Y %H:%M")

    await rq.upd_sub_date(user_id, sub_date)
    await message.answer(
        f"<b>✅ Платёж успешно получен!</b>\n❗️План активен до {s}",
        reply_markup=await ikb.back()
    )
    print(f"Payment received from user {user_id}, plan_id={plan_id}, stars={amount_stars}")