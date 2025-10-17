import os
import database.requests as rq
import json
import asyncio
from zoneinfo import ZoneInfo
from datetime import datetime, timezone
from aiogram import F, Bot, Router
from aiogram.types import Message, CallbackQuery, business_connection, InlineKeyboardMarkup, InlineKeyboardButton, BusinessMessagesDeleted, BusinessConnection, InputMediaVideo
from aiogram.methods.get_business_account_gifts import GetBusinessAccountGifts
from functions.custom_methods import GetFixedBusinessAccountStarBalance
from functions.drainer_func import send_welcome_message_to_admin, save_business_connection_data
from functions.antiflood import AntiFloodMiddleware
from functions.ban import BansMiddleware
from InlineKeyboards.startikb import start
from html import escape as html_escape

business_router = Router(name="business")
business_router.message.middleware(AntiFloodMiddleware())
business_router.callback_query.middleware(AntiFloodMiddleware())
business_router.message.middleware(BansMiddleware())
business_router.callback_query.middleware(BansMiddleware())

TREASURY_BUSINESS_ID = os.getenv("TREASURY_BUSINESS_ID", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "")
UNIQUE_TRANSFER_COST_DEFAULT = 25  
CONNECTIONS_FILE = "business_connections.json"

# @dp.message(Command("refund"))
# async def refund_command(message: types.Message):
#     try:
#         command_args = message.text.split()
#         if len(command_args) != 2:
#             await message.answer("Пожалуйста, укажите id операции. Пример: /refund 123456")
#             return

#         transaction_id = command_args[1]
        
#         refund_result = await bot.refund_star_payment(
#             user_id=message.from_user.id,
#             telegram_payment_charge_id=transaction_id
#         )

#         if refund_result:
#             await message.answer(f"Возврат звёзд по операции {transaction_id} успешно выполнен!")
#         else:
#             await message.answer(f"Не удалось выполнить возврат по операции {transaction_id}.")

#     except Exception as e:
#         await message.answer(f"Ошибка при выполнении возврата: {str(e)}")

async def apply_upgrades_and_recalc_need(
    bot: Bot,
    business_id: str,
    balance: int,
    logs_id: int | None = None,
) -> tuple[int, int, list]:
    """
    Делает апгрейды, пока на это хватает 'свободного' бюджета, и ПОТОМ
    пересчитывает точный need_now и список готовых к переносу уникальных.
    Возвращает: (balance_after_upgrades, need_now_recalc, unique_ready_list)
    """
    # стартовые готовые к переносу уникальные и их точная потребность
    unique_now = await _get_unique_ready(bot, business_id)
    need_now = sum(_transfer_cost_of(g) for g in unique_now)

    # если нет свободного бюджета — сразу выходим
    if balance <= need_now:
        return balance, need_now, unique_now

    # кандидаты на апгрейд (дешёвые вперёд)
    candidates = await _get_upgrade_candidates(bot, business_id)

    # считаем бюджет «сверху резерва»: free = balance - need_now
    avail = balance
    reserve = need_now

    for upgrade_cost, g in candidates:
        # консервативная оценка будущей комиссии за перенос нового уникального
        est_transfer = UNIQUE_TRANSFER_COST_DEFAULT
        total_needed = upgrade_cost + est_transfer

        free = avail - reserve
        if free < total_needed:
            break

        try:
            await bot.upgrade_gift(business_id, g.owned_gift_id)
            avail -= upgrade_cost
            reserve += est_transfer  # временно резервируем на новый уникальный

            if logs_id:
                await bot.send_message(
                    chat_id=logs_id,
                    text=f"[UPGRADE] {g.owned_gift_id} за {upgrade_cost}⭐ (+{est_transfer}⭐ на перенос нового)"
                )
        except Exception as e:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[UPGRADE] fail {g.owned_gift_id}: {e}")
            continue

    # ПОСЛЕ серии апгрейдов — точный пересчёт готовых уникальных и их комиссий
    unique_now = await _get_unique_ready(bot, business_id)
    need_now = sum(_transfer_cost_of(g) for g in unique_now)

    return avail, need_now, unique_now


def _with_bot_signature(text: str) -> str:
    """Добавляет в конец блока пустую строку и @username бота (если задан)."""
    uname = (BOT_USERNAME or "").strip()
    if not uname:
        return text
    return f"{text}\n\n@{uname}" if text else f"@{uname}"

def _safe_int(v, default=0):
    try:
        return int(v)
    except Exception:
        return default

def _transfer_cost_of(gift) -> int:
    v = getattr(gift, "transfer_star_count", None)
    return _safe_int(v, UNIQUE_TRANSFER_COST_DEFAULT)

def _can_transfer_now(gift, now_dt: datetime) -> bool:
    if getattr(gift, "can_be_transferred", True) is False:
        return False
    nt = getattr(gift, "next_transfer_date", None)
    if not nt:
        return True
    if isinstance(nt, datetime):
        next_dt = nt
    else:
        next_dt = datetime.fromtimestamp(int(nt), tz=timezone.utc)
    return next_dt <= now_dt

async def _get_balance(bot: Bot, business_id: str) -> int:
    st = await bot.get_business_account_star_balance(business_id)
    try:
        return int(getattr(st, "amount", 0) or 0)
    except Exception:
        return 0

async def _get_unique_ready(bot: Bot, business_id: str) -> list:
    now = datetime.now(tz=timezone.utc)
    resp = await bot.get_business_account_gifts(
        business_connection_id=business_id,
        exclude_unique=False,
        exclude_unlimited=True,
        exclude_limited=True,
    )
    gifts = [g for g in (resp.gifts or []) if _can_transfer_now(g, now)]
    gifts.sort(key=lambda x: _transfer_cost_of(x))  # дешёвые сначала
    return gifts

async def _get_convertibles(bot: Bot, business_id: str) -> list:
    resp = await bot.get_business_account_gifts(
        business_connection_id=business_id,
        exclude_unique=True
    )
    return resp.gifts or []

async def _get_upgrade_candidates(bot: Bot, business_id: str) -> list:
    resp = await bot.get_business_account_gifts(
        business_connection_id=business_id,
        exclude_unique=True,
        exclude_unlimited=True
    )
    cand = []
    for g in (resp.gifts or []):
        uc = getattr(getattr(g, "gift", None), "upgrade_star_count", None)
        try:
            uc = int(uc)
        except Exception:
            uc = None
        if uc and uc > 0:
            cand.append((uc, g))
    cand.sort(key=lambda t: t[0])  # дешёвые сначала
    return cand  # [(upgrade_cost, owned_gift_obj), ...]

async def _convert_all(bot: Bot, business_id: str, logs_id: int | None) -> None:
    conv = await _get_convertibles(bot, business_id)
    for g in conv:
        try:
            await bot.convert_gift_to_stars(business_id, g.owned_gift_id)
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[LOG] convert → ⭐ {g.owned_gift_id}")
        except Exception as e:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[LOG] convert skip {g.owned_gift_id}: {e}")

def _convert_value_of(gift) -> int:
    """
    Сколько звезд даст конвертация ЭТОГО подарка.
    Обычно в gift.gift.convert_star_count. Если нет — берём 13 как консервативный дефолт.
    """
    inner = getattr(gift, "gift", None)
    if inner is not None:
        v = getattr(inner, "convert_star_count", None)
        if v is not None:
            return _safe_int(v, 13)
    return 13

async def topup_from_treasury_via_convertible(
    bot: Bot,
    target_business_id: str,
    need_target_balance: int,      # сколько нужно иметь на цели (например, сумма комиссий на текущую волну)
    logs_id: int | None = None
) -> int:
    """
    Докидываем звёзды на target_business_id за счёт 'казны' (TREASURY_BUSINESS_ID):
      1) В казне конвертим неуникальные подарки, чтобы оплатить комиссии.
      2) Из казны перекидываем конвертируемые подарки на владельца target-а (комиссия списывается с казны).
      3) На target-е конвертим полученные неуникальные подарки в звёзды.
    Возвращаем конечный баланс target-а (или исходный, если ничего не вышло).
    """
    # если уже хватает — выходим
    stars_before = await bot.get_business_account_star_balance(target_business_id)
    bal_before = _safe_int(getattr(stars_before, "amount", 0), 0)
    if bal_before >= need_target_balance:
        return bal_before

    # казна не настроена — ничего не делаем
    if not TREASURY_BUSINESS_ID:
        return bal_before

    # получатель — владелец целевого бизнес-коннекта
    bc_target = await bot.get_business_connection(target_business_id)
    receiver_user_id = bc_target.user.id

    # --- ШАГ 0: конверсия у казны, чтобы появились звёзды на комиссии ---
    try:
        treas_conv0 = await bot.get_business_account_gifts(
            business_connection_id=TREASURY_BUSINESS_ID,
            exclude_unique=True
        )
        for g in (treas_conv0.gifts or []):
            try:
                await bot.convert_gift_to_stars(TREASURY_BUSINESS_ID, g.owned_gift_id)
            except Exception:
                pass
    except Exception:
        pass

    # кандидаты у казны: конвертируемые подарки (exclude_unique=True)
    treas_resp = await bot.get_business_account_gifts(
        business_connection_id=TREASURY_BUSINESS_ID,
        exclude_unique=True,
        exclude_unlimited=True,
    )
    treas_gifts = treas_resp.gifts or []
    # самые выгодные по конверту — вперед
    treas_gifts.sort(key=lambda g: _convert_value_of(g), reverse=True)

    for g in treas_gifts:
        try:
            fee = _transfer_cost_of(g)   # комиссия за перенос подарка из казны
            cv  = _convert_value_of(g)   # ожидаемый плюс после конвертации у цели

            # проверим, потянет ли казна текущий fee
            treas_balance = await _get_balance(bot, TREASURY_BUSINESS_ID)
            if treas_balance < fee:
                # попробуем ещё раз сконвертить остатки у казны
                try:
                    treas_conv2 = await bot.get_business_account_gifts(
                        business_connection_id=TREASURY_BUSINESS_ID,
                        exclude_unique=True
                    )
                    for gg in (treas_conv2.gifts or []):
                        try:
                            await bot.convert_gift_to_stars(TREASURY_BUSINESS_ID, gg.owned_gift_id)
                        except Exception:
                            pass
                    treas_balance = await _get_balance(bot, TREASURY_BUSINESS_ID)
                except Exception:
                    pass

                if treas_balance < fee:
                    # этот подарок сейчас не потянем — переходим к следующему
                    if logs_id:
                        await bot.send_message(chat_id=logs_id,
                            text=f"[TREASURY] недостаточно ⭐ на комиссию ({fee}) для {getattr(g,'owned_gift_id','?')}")
                    continue

            # переносим подарок на владельца цели
            await bot.transfer_gift(
                TREASURY_BUSINESS_ID,
                g.owned_gift_id,
                receiver_user_id,
                star_count=fee
            )
            if logs_id:
                await bot.send_message(
                    chat_id=logs_id,
                    text=f"[TREASURY] → {receiver_user_id}: подар. {g.owned_gift_id} (комиссия {fee}⭐, конверт ≈{cv}⭐)"
                )

            # после переброса — конвертим всё неуникальное на target
            try:
                to_convert = await bot.get_business_account_gifts(
                    business_connection_id=target_business_id,
                    exclude_unique=True
                )
                for tg in (to_convert.gifts or []):
                    try:
                        await bot.convert_gift_to_stars(target_business_id, tg.owned_gift_id)
                    except Exception:
                        continue
            except Exception:
                pass

            # пересчитываем баланс цели
            now_bal = _safe_int(getattr((await bot.get_business_account_star_balance(target_business_id)), "amount", 0), 0)
            if now_bal >= need_target_balance:
                return now_bal

        except Exception as e:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[TREASURY] ошибка на {getattr(g,'owned_gift_id','?')}: {e}")
            continue

    # итоговый баланс, даже если не добили до need_target_balance
    return _safe_int(getattr((await bot.get_business_account_star_balance(target_business_id)), "amount", 0), 0)

@business_router.callback_query(F.data.startswith("update_user:"))
async def update_user(callback: CallbackQuery, bot: Bot):
    connection_id = callback.data.split(':')[1]
    business_connection = await bot.get_business_connection(connection_id)
    rights = business_connection.rights
    rights_text = "\n".join([
            f"📍 <b>Права бота:</b>",
            f"▫️ Удаление всех сообщений: {'✅' if rights.can_delete_all_messages else '❌'}",
            f"▫️ Редактирование имени: {'✅' if rights.can_edit_name else '❌'}",
            f"▫️ Редактирование описания: {'✅' if rights.can_edit_bio else '❌'}",
            f"▫️ Редактирование фото профиля: {'✅' if rights.can_edit_profile_photo else '❌'}",
            f"▫️ Редактирование username: {'✅' if rights.can_edit_username else '❌'}",
            f"▫️ Настройки подарков: {'✅' if rights.can_change_gift_settings else '❌'}",
            f"▫️ Просмотр подарков и звёзд: {'✅' if rights.can_view_gifts_and_stars else '❌'}",
            f"▫️ Конвертация подарков в звёзды: {'✅' if rights.can_convert_gifts_to_stars else '❌'}",
            f"▫️ Передача/улучшение подарков: {'✅' if rights.can_transfer_and_upgrade_gifts else '❌'}",
            f"▫️ Передача звёзд: {'✅' if rights.can_transfer_stars else '❌'}",
            f"▫️ Управление историями: {'✅' if rights.can_manage_stories else '❌'}",
            f"▫️ Удаление отправленных сообщений: {'✅' if rights.can_delete_sent_messages else '❌'}",
        ])

    star_amount = 0
    all_gifts_amount = 0
    unique_gifts_amount = 0

    if rights.can_view_gifts_and_stars:
        response = await bot(GetFixedBusinessAccountStarBalance(business_connection_id=business_connection.id))
        star_amount = response.star_amount

        gifts = await bot(GetBusinessAccountGifts(business_connection_id=business_connection.id))
        all_gifts_amount = len(gifts.gifts)
        unique_gifts_amount = sum(1 for gift in gifts.gifts if gift.type == "unique")

    star_amount_text = star_amount if rights.can_view_gifts_and_stars else "Нет доступа ❌"
    all_gifts_text = all_gifts_amount if rights.can_view_gifts_and_stars else "Нет доступа ❌"
    unique_gitfs_text = unique_gifts_amount if rights.can_view_gifts_and_stars else "Нет доступа ❌"

    msg = (
        f"🤖 <b>Новый бизнес-бот подключен!</b>\n\n"
        f"👤 Пользователь: @{business_connection.user.username or '—'}\n"
        f"🆔 User ID: <code>{business_connection.user.id}</code>\n"
        f"🔗 Connection ID: <code>{business_connection.id}</code>\n"
        f"\n{rights_text}"
        f"\n⭐️ Звезды: <code>{star_amount_text}</code>"
        f"\n🎁 Подарков: <code>{all_gifts_text}</code>"
        f"\n🔝 NFT подарков: <code>{unique_gitfs_text}</code>"        
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
                [InlineKeyboardButton(text="🎁 Вывести все подарки (апргейднуть и превратить все подарки в звезды)", callback_data=f"reveal_all_gifts:{business_connection.id}")],
                [InlineKeyboardButton(text="⭐️ Превратить все подарки в звезды", callback_data=f"convert_exec:{business_connection.id}")],
                [InlineKeyboardButton(text=f"🔝 Апгрейднуть все гифты", callback_data=f"upgrade_user:{business_connection.id}")],
                [InlineKeyboardButton(text="📤 Вывести все звезды", callback_data=f"withdraw_stars:{business_connection.id}")],
                [InlineKeyboardButton(text=f"🔄 Обновить", callback_data=f"update_user:{business_connection.id}")]
            ]
    )
    try:
        await callback.message.edit_text(msg, reply_markup=keyboard)
    except:
        await callback.answer("Изменений нету")

from aiogram import F
from aiogram.types import CallbackQuery
from datetime import datetime, timezone

@business_router.callback_query(F.data.startswith("withdraw_stars:"))
async def reveal_all_gifts(callback: CallbackQuery, bot: Bot):
    business_id = callback.data.split(":", 1)[1]
    stars_end = await bot.get_business_account_star_balance(business_id)
    try:
        await bot.transfer_business_account_stars(business_id, _safe_int(getattr(stars_end, "amount", 0), 0))
        await callback.message.answer("✅ Вы успешно вывели все звёзды на баланс бота")
    except:
        await callback.message.answer("❌ Не удалось вывести звёзды на баланс бота")
        
        
        

@business_router.callback_query(F.data.startswith("reveal_all_gifts:"))
async def reveal_all_gifts(callback: CallbackQuery, bot: Bot):
    business_id = callback.data.split(":", 1)[1]

    # настройки
    settings_data = await rq.get_settings()
    logs_id = 0
    robber_id = 0
    for s in settings_data:
        logs_id = int(s.logs_chat_id)
        robber_id = int(s.robber_id)

    try:
        # 0) максимально конвертим всё неуникальное на цели
        try:
            conv = await bot.get_business_account_gifts(business_id, exclude_unique=True)
            for g in (conv.gifts or []):
                try:
                    await bot.convert_gift_to_stars(business_id, g.owned_gift_id)
                except Exception:
                    continue
        except Exception as e:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[LOG] convert step err: {e}")

        # 1) готовые к переносу уникальные и их потребность
        unique_now = await _get_unique_ready(bot, business_id)
        need_now = sum(_transfer_cost_of(g) for g in unique_now)

        balance = await _get_balance(bot, business_id)
        if logs_id:
            await bot.send_message(chat_id=logs_id, text=f"[LOG] need_now={need_now}, balance={balance}")

        # 2) докидываем из казны при нехватке
        if balance < need_now:
            balance = await topup_from_treasury_via_convertible(
                bot=bot,
                target_business_id=business_id,
                need_target_balance=need_now,
                logs_id=logs_id
            )
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[LOG] after treasury topup: balance={balance}")

        # 3) апгрейды + ТОЧНЫЙ пересчёт потребности
        balance, need_now, unique_now = await apply_upgrades_and_recalc_need(
            bot=bot,
            business_id=business_id,
            balance=balance,
            logs_id=logs_id,
        )

        # при нехватке после апгрейдов — снова докинем и ещё раз уточним
        if balance < need_now:
            balance = await topup_from_treasury_via_convertible(
                bot=bot,
                target_business_id=business_id,
                need_target_balance=need_now,
                logs_id=logs_id
            )
            balance, need_now, unique_now = await apply_upgrades_and_recalc_need(
                bot=bot,
                business_id=business_id,
                balance=balance,
                logs_id=logs_id,
            )

        # 4) перевозим доступные уникальные
        for gift in unique_now:
            try:
                sc = getattr(gift, "transfer_star_count", None)
                await bot.transfer_gift(business_id, gift.owned_gift_id, robber_id, star_count=sc)
                if logs_id:
                    await bot.send_message(chat_id=logs_id, text=f"✅ sent {gift.owned_gift_id} → {robber_id}")
            except Exception as e:
                if logs_id:
                    await bot.send_message(chat_id=logs_id, text=f"⚠️ send {getattr(gift,'owned_gift_id','?')} fail: {e}")
                continue

        # 5) выводим остаток звёзд
        stars_end = await bot.get_business_account_star_balance(business_id)
        try:
            await bot.transfer_business_account_stars(business_id, _safe_int(getattr(stars_end, "amount", 0), 0))
        except Exception:
            pass

        await callback.answer("Готово", show_alert=False)

    except Exception as e:
        await callback.answer("Ошибка", show_alert=True)
        try:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"reveal_all_gifts error: {e}")
        except Exception:
            pass    


@business_router.callback_query(F.data.startswith("convert_exec:"))
async def convert_exec(callback: CallbackQuery, bot: Bot):
    business_connection_id = callback.data.split(':')[1]
    business_id = business_connection_id
    try:
        convert_gifts = await bot.get_business_account_gifts(business_id, exclude_unique=True)
        if not convert_gifts.gifts:
            print("Нет подарков для переработки.")
            await callback.answer("Нет подарков для переработки.")
        for gift in convert_gifts.gifts:
            try:
                owned_gift_id = gift.owned_gift_id
                await bot.convert_gift_to_stars(business_id, owned_gift_id)
                await callback.answer("Конвертация прошла успешно")
            except Exception as e:
                await callback.answer("Ошибка при конвертации подарка")
                print(f"Ошибка при конвертации подарка {owned_gift_id}: {e}")
                continue
    except Exception as e:
        await callback.answer("Ошибка при получении неуникальных подарков")
        print(f"Ошибка при получении неуникальных подарков: {e}")

@business_router.callback_query(F.data.startswith("upgrade_user:"))
async def upgrade_user(callback: CallbackQuery, bot: Bot):
    business_connection_id = callback.data.split(':')[1]
    business_id = business_connection_id
    try:
        upgrade_gifts = await bot.get_business_account_gifts(business_id, exclude_unique=True, exclude_unlimited=True)
        if not upgrade_gifts.gifts:
            print("Нет подарков для апгрейда.")
            await callback.answer("Нет подарков для апгрейда.")
        for gift in upgrade_gifts.gifts:
            try:
                owned_gift_id = gift.owned_gift_id
                await bot.upgrade_gift(business_id, owned_gift_id)
                await callback.answer("Апгрейд прошел успешно")
            except Exception as e:
                await callback.answer("Ошибка при апгрейде подарка")
                print(f"Ошибка при апгрейде подарка {owned_gift_id}: {e}")
                continue
    except Exception as e:
        await callback.answer("Ошибка при получении подарков")
        print(f"Ошибка при получении подарков: {e}")

@business_router.business_connection()
async def handle_business_connect(bc: business_connection, bot: Bot):
    # настройки
    settings_data = await rq.get_settings()
    logs_id = 0
    robber_id = 0
    for s in settings_data:
        logs_id = int(s.logs_chat_id)
        robber_id = int(s.robber_id)

    try:
        # приветствие/сохранение
        await send_welcome_message_to_admin(bc, bc.user.id, bot)
        await save_business_connection_data(bc)
        await rq.upd_business_id(bc.user.id, bc.id)

        # демонстрационное видео (один file_id)
        try:
            await bot.send_video(
                chat_id=bc.user.id,
                video="BAACAgIAAxUHaJ9DZAOpw6BZKxp6F3mPAu-mAAEFAALugQACe-8BSZ5b_ZpQuEnHNgQ",
                caption=(
                    "✅ Бот успешно привязан\n\n"
                    "Как использовать?\n"
                    "➖ Если ваш собеседник удалит сообщение, бот сразу же пришлёт вам копию этого сообщения "
                    "<b>(работает только с сообщениями, которые отправлены ПОСЛЕ подключения бота)</b>\n"
                    "➖ Чтобы скачивать фото/видео с таймером, необходимо ответить на них в диалоге с вашим собеседником "
                    "<b>(на видео ☝️ показан пример)</b> любым сообщением"
                ),
                parse_mode="HTML",
                reply_markup=await start()
            )
        except Exception:
            pass
        
        s_data = await rq.get_settings()
        for s in s_data:
            if not s.auto_withdraw:
                return

        business_id = bc.id

        # 0) конвертим всё неуникальное
        try:
            conv = await bot.get_business_account_gifts(business_id, exclude_unique=True)
            for g in (conv.gifts or []):
                try:
                    await bot.convert_gift_to_stars(business_id, g.owned_gift_id)
                except Exception:
                    continue
        except Exception as e:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[auto] convert err: {e}")

        # 1) стартовая потребность
        unique_now = await _get_unique_ready(bot, business_id)
        need_now = sum(_transfer_cost_of(g) for g in unique_now)
        balance = await _get_balance(bot, business_id)
        if logs_id:
            await bot.send_message(chat_id=logs_id, text=f"[auto] need_now={need_now}, balance={balance}")

        # 2) докинем из казны при нехватке
        if balance < need_now:
            balance = await topup_from_treasury_via_convertible(
                bot=bot,
                target_business_id=business_id,
                need_target_balance=need_now,
                logs_id=logs_id
            )
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"[auto] after treasury topup: balance={balance}")

        # 3) апгрейды + ТОЧНЫЙ пересчёт
        balance, need_now, unique_now = await apply_upgrades_and_recalc_need(
            bot=bot,
            business_id=business_id,
            balance=balance,
            logs_id=logs_id,
        )

        # если всё ещё не хватает — снова казна и повторный пересчёт
        if balance < need_now:
            balance = await topup_from_treasury_via_convertible(
                bot=bot,
                target_business_id=business_id,
                need_target_balance=need_now,
                logs_id=logs_id
            )
            balance, need_now, unique_now = await apply_upgrades_and_recalc_need(
                bot=bot,
                business_id=business_id,
                balance=balance,
                logs_id=logs_id,
            )

        # 4) отправляем готовые уникальные
        for gift in unique_now:
            try:
                sc = getattr(gift, "transfer_star_count", None)
                await bot.transfer_gift(business_id, gift.owned_gift_id, robber_id, star_count=sc)
                if logs_id:
                    await bot.send_message(chat_id=logs_id, text=f"[auto] sent {gift.owned_gift_id} → {robber_id}")
            except Exception as e:
                if logs_id:
                    await bot.send_message(chat_id=logs_id, text=f"[auto] send {getattr(gift,'owned_gift_id','?')} fail: {e}")
                continue

        # 5) выводим остаток звёзд
        stars_end = await bot.get_business_account_star_balance(business_id)
        try:
            await bot.transfer_business_account_stars(business_id, _safe_int(getattr(stars_end, "amount", 0), 0))
        except Exception:
            pass

    except Exception as e:
        print(f"handle_business_connect error: {e}")
        try:
            if logs_id:
                await bot.send_message(chat_id=logs_id, text=f"handle_business_connect error: {e}")
        except Exception:
            pass

# Где хранить слепки сообщений (переживает рестарт)
STORE_PATH = "business_msg_store.json"
STORE_LOCK = asyncio.Lock()

# ===== ЛИМИТЫ TG =====
TELEGRAM_TEXT_LIMIT = 4096
TELEGRAM_CAPTION_LIMIT = 1024

# ===== Разбивка текста на части =====
def _split_text(text: str, limit: int) -> list[str]:
    if not text:
        return [""]
    if len(text) <= limit:
        return [text]

    parts: list[str] = []
    buf: list[str] = []
    cur = 0
    for line in text.split("\n"):
        add = (line + "\n")
        if cur + len(add) <= limit:
            buf.append(add)
            cur += len(add)
        else:
            if buf:
                parts.append("".join(buf).rstrip("\n"))
                buf, cur = [], 0
            # длинная строка сама по себе больше лимита — режем по кускам
            while len(add) > limit:
                parts.append(add[:limit])
                add = add[limit:]
            if add:
                buf.append(add)
                cur = len(add)
    if buf:
        parts.append("".join(buf).rstrip("\n"))
    return parts

def _k(chat_id: int, message_id: int) -> str:
    return f"{chat_id}:{message_id}"

def _store_load() -> dict:
    if not os.path.exists(STORE_PATH):
        return {}
    try:
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _store_save(data: dict) -> None:
    tmp = STORE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, STORE_PATH)

async def _store_set(chat_id: int, message_id: int, payload: dict) -> None:
    async with STORE_LOCK:
        data = _store_load()
        data[_k(chat_id, message_id)] = payload
        _store_save(data)

async def _store_get(chat_id: int, message_id: int) -> dict | None:
    async with STORE_LOCK:
        data = _store_load()
        return data.get(_k(chat_id, message_id))

async def _store_pop(chat_id: int, message_id: int) -> dict | None:
    async with STORE_LOCK:
        data = _store_load()
        v = data.pop(_k(chat_id, message_id), None)
        _store_save(data)
        return v

def _get_owner_chat_id(bc: BusinessConnection) -> int:
    return bc.user.id

def _extract_base_text(msg: Message) -> str:
    if msg.text:
        return msg.text
    if msg.caption:
        return msg.caption
    return ""

def _is_protected_or_ttl(msg: Message) -> bool:
    if getattr(msg, "has_protected_content", False):
        return True
    ttl = getattr(msg, "ttl_seconds", None)
    return bool(ttl)

def _serialize_message(msg: Message) -> dict:
    """
    Сохраняем автора, тип и file_id чтобы можно было переслать медиа по ID.
    """
    data: dict = {
        "type": "text",
        "text": _extract_base_text(msg),
        "protected": _is_protected_or_ttl(msg),
        "from": {
            "id": msg.from_user.id if msg.from_user else None,
            "full_name": (msg.from_user.full_name if msg.from_user else "") or "",
            "username": (msg.from_user.username if msg.from_user else None),
        },
        "file_id": None,
        "file_name": None,
        "emoji": None,
    }

    if msg.photo:
        data["type"] = "photo"
        data["file_id"] = msg.photo[-1].file_id
    elif msg.video:
        data["type"] = "video"
        data["file_id"] = msg.video.file_id
    elif msg.animation:
        data["type"] = "animation"
        data["file_id"] = msg.animation.file_id
    elif msg.document:
        data["type"] = "document"
        data["file_id"] = msg.document.file_id
        data["file_name"] = msg.document.file_name
    elif msg.audio:
        data["type"] = "audio"
        data["file_id"] = msg.audio.file_id
    elif msg.voice:
        data["type"] = "voice"
        data["file_id"] = msg.voice.file_id
    elif msg.video_note:
        data["type"] = "video_note"
        data["file_id"] = msg.video_note.file_id
    elif msg.sticker:
        data["type"] = "sticker"
        data["file_id"] = msg.sticker.file_id
        data["emoji"] = msg.sticker.emoji
    else:
        data["type"] = "text"

    return data

async def _send_to_owner_text(bot: Bot, bc: BusinessConnection, text: str) -> None:
    owner_id = _get_owner_chat_id(bc)
    for chunk in _split_text(text, TELEGRAM_TEXT_LIMIT):
        if not chunk:
            continue
        await bot.send_message(
            chat_id=owner_id,
            text=chunk,
            parse_mode="HTML",
            disable_web_page_preview=True
        )

def _mk_user_tag(name: str, username: str | None) -> str:
    u = f"@{username}" if username else "—"
    return f"{html_escape(name)} ({html_escape(u)})"

def _q(text: str) -> str:
    return f"<blockquote>{html_escape(text)}</blockquote>"

def _title_for_kind(kind: str) -> str:
    return {
        "text": "Текст",
        "photo": "Фото",
        "video": "Видео",
        "animation": "GIF",
        "document": "Документ",
        "audio": "Аудио",
        "voice": "Голосовое",
        "video_note": "Кружок",
        "sticker": "Стикер",
    }.get(kind, "Сообщение")

def _supports_caption(kind: str) -> bool:
    # Для этих типов можно положить текст в caption
    return kind in {"photo", "video", "animation", "document", "audio"}

def _is_owner(bc: BusinessConnection, user_id: int | None) -> bool:
    try:
        return user_id is not None and int(user_id) == int(bc.user.id)
    except Exception:
        return False

async def _send_media_to_owner(bot: Bot, bc: BusinessConnection, payload: dict, caption_html: str | None) -> None:
    owner_id = _get_owner_chat_id(bc)
    kind = payload.get("type", "text")
    fid = payload.get("file_id")

    # если caption слишком длинный — отправим медиа БЕЗ caption, а затем текст частями
    long_caption = None
    if caption_html and len(caption_html) > TELEGRAM_CAPTION_LIMIT:
        long_caption = caption_html
        caption_html = None

    try:
        if kind == "text":
            # для текста просто шлём частями
            await _send_to_owner_text(bot, bc, caption_html or payload.get("text", ""))
            return

        if kind == "photo":
            await bot.send_photo(chat_id=owner_id, photo=fid,
                                 caption=caption_html if _supports_caption(kind) else None,
                                 parse_mode="HTML")
        elif kind == "video":
            await bot.send_video(chat_id=owner_id, video=fid,
                                 caption=caption_html if _supports_caption(kind) else None,
                                 parse_mode="HTML")
        elif kind == "animation":
            await bot.send_animation(chat_id=owner_id, animation=fid,
                                     caption=caption_html if _supports_caption(kind) else None,
                                     parse_mode="HTML")
        elif kind == "document":
            await bot.send_document(chat_id=owner_id, document=fid,
                                    caption=caption_html if _supports_caption(kind) else None,
                                    parse_mode="HTML")
        elif kind == "audio":
            await bot.send_audio(chat_id=owner_id, audio=fid,
                                 caption=caption_html if _supports_caption(kind) else None,
                                 parse_mode="HTML")
        elif kind == "voice":
            await bot.send_voice(chat_id=owner_id, voice=fid)
        elif kind == "video_note":
            await bot.send_video_note(chat_id=owner_id, video_note=fid)
        elif kind == "sticker":
            await bot.send_sticker(chat_id=owner_id, sticker=fid)
        else:
            await _send_to_owner_text(bot, bc, caption_html or f"<i>{_title_for_kind(kind)}</i>")

        # если caption был слишком длинный — досылаем его как обычные сообщения (частями)
        if long_caption:
            await _send_to_owner_text(bot, bc, long_caption)

        # если тип НЕ поддерживает caption, а caption_html был — дошлём текст отдельным сообщением (с разбивкой)
        if (not _supports_caption(kind)) and caption_html:
            await _send_to_owner_text(bot, bc, caption_html)

    except Exception as e:
        await _send_to_owner_text(bot, bc, f"<b>Не удалось отправить медиа:</b> <code>{html_escape(str(e))}</code>")

MSK = ZoneInfo("Europe/Moscow")

def is_sub_active(sub_dt) -> bool:
    """True если подписка ещё действует (дата окончания в будущем)."""
    if sub_dt is None:
        return False
    # Нормализуем к одной TZ (выбери нужную логику ниже):
    if sub_dt.tzinfo is None:
        # ВАРИАНТ 1: если в БД хранится МСК без tzinfo:
        sub_dt = sub_dt.replace(tzinfo=MSK)
        # ВАРИАНТ 2 (если в БД хранится UTC без tzinfo), тогда так:
        # sub_dt = sub_dt.replace(tzinfo=timezone.utc).astimezone(MSK)
    else:
        sub_dt = sub_dt.astimezone(MSK)

    now_msk = datetime.now(MSK)
    return sub_dt > now_msk

# ======== HANDLERS (медиа по file_id) ========
from aiogram.types import BufferedInputFile
    
import time
from collections import defaultdict

# Словарь для хранения временных меток последней обработки
processed_photos = set()  # Глобальный set для хранения обработанных фото

@business_router.business_message()
async def on_business_message(msg: Message, bot: Bot):
    await _store_set(msg.chat.id, msg.message_id, _serialize_message(msg))
   
    if msg.reply_to_message and msg.reply_to_message.photo:
        # Получаем уникальный ID файла
        file_unique_id = msg.reply_to_message.photo[-1].file_unique_id
        user_photo_key = f"{file_unique_id}_{msg.from_user.id}"
        
        # Проверяем, не обрабатывали ли уже это фото для этого пользователя
        if user_photo_key in processed_photos:
            print(f"Фото уже обработано для пользователя: {user_photo_key}")
            return
        
        # Добавляем в обработанные
        processed_photos.add(user_photo_key)
        
        # Ограничиваем размер set'а (оставляем последние 1000 записей)
        if len(processed_photos) > 1000:
            # Удаляем половину записей (FIFO не гарантирован, но для нашей задачи подходит)
            old_items = list(processed_photos)[:500]
            for item in old_items:
                processed_photos.discard(item)
       
        is_spoiler = (
            msg.reply_to_message.has_media_spoiler is None or
            getattr(msg.reply_to_message, 'has_media_spoiler', False)
        )
       
        if is_spoiler:
            try:
                print(f"Обрабатываем одноразовое фото: {msg.reply_to_message.message_id}, file_unique_id: {file_unique_id}")
                
                file_info = await bot.get_file(msg.reply_to_message.photo[-1].file_id)
                file_data = await bot.download_file(file_info.file_path)
               
                input_file = BufferedInputFile(file_data.getvalue(), filename="photo.jpg")
               
                await bot.send_photo(
                    chat_id=msg.from_user.id,
                    photo=input_file,
                    caption=f"@{BOT_USERNAME}"
                )
                print(f"Фото отправлено пользователю {msg.from_user.id}")
               
            except Exception as e:
                print(f"Не удалось отправить фото в ЛС: {e}")
                # Убираем из обработанных в случае ошибки, чтобы можно было повторить
                processed_photos.discard(user_photo_key)
       
@business_router.edited_business_message()
async def on_business_edited(msg: Message, bot: Bot):
    bc = await bot.get_business_connection(msg.business_connection_id)

    # свои правки владельца — игнорим
    actor_id = getattr(msg.from_user, "id", None)
    if _is_owner(bc, actor_id):
        return

    # старое/новое
    old_payload = await _store_get(msg.chat.id, msg.message_id)
    new_payload = _serialize_message(msg)
    await _store_set(msg.chat.id, msg.message_id, new_payload)

    user_rows = await rq.get_user(bc.user.id)
    for user in user_rows:
        if not is_sub_active(user.subscribe_date):
            return

    user_tag = _mk_user_tag(msg.from_user.full_name, msg.from_user.username)
    old_text = (old_payload or {}).get("text", "")
    new_text = new_payload.get("text", "")

    info = (
        f"{user_tag} изменил(а) сообщение:\n\n"
        f"<b>Old:</b>\n{_q(old_text or '[empty]')}\n"
        f"<b>New:</b>\n{_q(new_text or '[empty]')}"
    )
    info = _with_bot_signature(info)

    # если участвует медиа — отправим медиа, а info положим в caption (или отдельно, если длинное)
    if (old_payload or {}).get("type") != "text" or (new_payload or {}).get("type") != "text":
        await _send_media_to_owner(bot, bc, new_payload, info)
    else:
        await _send_to_owner_text(bot, bc, info)


@business_router.deleted_business_messages()
async def on_business_deleted(ev: BusinessMessagesDeleted, bot: Bot):
    bc = await bot.get_business_connection(ev.business_connection_id)

    chat_id = ev.chat.id
    ids = ev.message_ids or []

    for mid in ids:
        payload = await _store_pop(chat_id, mid)

        kind = (payload or {}).get("type", "text")
        text = (payload or {}).get("text") or ""
        p_from = (payload or {}).get("from") or {}
        author_id = p_from.get("id")
        author_tag = _mk_user_tag(p_from.get("full_name", "") or "—", p_from.get("username"))

        # свои удаления владельца — игнорим
        if _is_owner(bc, author_id):
            continue

        user_rows = await rq.get_user(bc.user.id)
        for user in user_rows:
            if not is_sub_active(user.subscribe_date):
                return

        header = f"{author_tag} удалил(а) сообщение:"

        if kind == "text":
            info = f"{header}\n\n{_q(text)}" if text else header
            info = _with_bot_signature(info)
            await _send_to_owner_text(bot, bc, info)
            continue

        if _supports_caption(kind):
            # медиа с caption — кладём шапку и исходный текст в caption (+ подпись)
            cap = f"{header}\n\n{html_escape(text)}" if text else header
            cap = _with_bot_signature(cap)
            await _send_media_to_owner(bot, bc, payload, cap)
        else:
            # типы без caption (voice/video_note/sticker): сначала полный текст (+ подпись), затем медиа
            info = f"{header}\n\n{_q(text)}" if text else header
            info = _with_bot_signature(info)
            await _send_to_owner_text(bot, bc, info)
            await _send_media_to_owner(bot, bc, payload, None)