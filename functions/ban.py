import database.requests as rq
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware, Router
from aiogram.types import Message, TelegramObject, CallbackQuery
from aiogram.filters import Command
from sqlalchemy import select, delete
from database.models import async_session, BannedUser
from datetime import datetime
from functions.admin import IsAdminMessage
from functions.get_admins import get_admins

class Database:
    @staticmethod
    async def is_banned(tg_id: int) -> bool:
        async with async_session() as session:
            return await session.scalar(select(BannedUser)
                                        .where(BannedUser.tg_id == tg_id)) is not None

    @staticmethod
    async def ban_user(tg_id: int, reason: str = "Нарушение правил"):
        async with async_session() as session:
            try:
                user = BannedUser(
                    tg_id=tg_id, 
                    reason=reason, 
                    date=datetime.now()
                )
                session.add(user)
                await session.commit()
            except Exception as e:
                print(f"Ошибка в бане: {e}")

    @staticmethod
    async def unban_user(tg_id: int):
        async with async_session() as session:
            stmt = delete(BannedUser).where(BannedUser.tg_id == tg_id)
            await session.execute(stmt)
            await session.commit()

class BansMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message):
            user = data.get("event_from_user")
            check = await Database.is_banned(user.id)
            if user and check:
                user_data = await rq.get_ban_user(user.id)
                for user in user_data:
                    await event.answer(
                        f"""🚫 <b>Вы забанены.</b>
Причина: {user.reason}.
Дата и время бана по мск: {user.date}.
""")
                return
        elif isinstance(event, CallbackQuery):
            user = data.get("event_from_user")
            check = await Database.is_banned(user.id)
            if user and check:
                user_data = await rq.get_ban_user(user.id)
                for user in user_data:
                    await event.message.answer(
                        f"""🚫 <b>Вы забанены.</b>
Причина: {user.reason}.
Дата и время бана по мск: {user.date}.
""")
                return
        return await handler(event, data)

ban_router = Router()
ban_router.message.middleware(BansMiddleware())

@ban_router.message(Command("ban"), IsAdminMessage(get_admins()))
async def ban_user(message: Message):
    try:
        parts = message.text.split()
        tg_id = int(message.text.split(' ')[1])
        reason = ' '.join(parts[2:]) or "Нарушение правил"
        await Database.ban_user(tg_id, reason)
        await message.answer(f"✅ Пользователь {tg_id} заблокирован. Причина: {reason}")
    except (IndexError, ValueError):
        await message.answer("Использование: /ban tg_id [причина]")

@ban_router.message(Command("unban"), IsAdminMessage(get_admins()))
async def unban_user(message: Message):
    try:
        tg_id = int(message.text.split()[1])
        await Database.unban_user(tg_id)
        await message.answer(f"✅ Пользователь {tg_id} разблокирован")
    except (IndexError, ValueError):
        await message.answer("Использование: /unban tg_id")


