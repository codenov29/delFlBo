import logging
import asyncio
import database.requests as rq
import Keyboards.startkb as kb
import InlineKeyboards.startikb as ikb
from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InputMediaVideo, FSInputFile
from functions. antiflood import AntiFloodMiddleware
from functions.ban import BansMiddleware
start_router = Router()
start_router.message.middleware(AntiFloodMiddleware())
start_router.callback_query.middleware(AntiFloodMiddleware())
start_router.message.middleware(BansMiddleware())
start_router.callback_query.middleware(BansMiddleware())

logger = logging.getLogger(__name__)

@start_router.message(CommandStart())
async def start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username
    await message.answer("🚀", reply_markup=await kb.menu(user_id))
    await rq.set_user(user_id, username)
    await message.answer_photo(
        photo="https://s.iimg.su/s/15/gxeuB7Jx3T1OH1Ow2YH3cDONEtthZpTHOO7N6Rbh.jpg",
        caption=f"""Добро пожаловать!
<b>🕵️‍♂️ Этот бот создан, чтобы помогать вам в переписке.</b>

<i>Возможности бота:
• Моментально пришлёт уведомление, если ваш собеседник изменит или удалит сообщение 🔔
• Умеет скачивать файлы с таймером, такие как: фото/видео/голосовые/кружки ⏳ </i>

<blockquote>❓Как подключить бота — смотрите на картинке вверху 👆</blockquote>
""", reply_markup=await ikb.start())
            
@start_router.message(F.text=="🏠 Меню")
async def menu(message: Message):
    user_id = message.from_user.id
    await message.delete()
    await message.answer_photo(
        photo="https://s.iimg.su/s/15/gxeuB7Jx3T1OH1Ow2YH3cDONEtthZpTHOO7N6Rbh.jpg",
        caption=f"""Добро пожаловать!
<b>🕵️‍♂️ Этот бот создан, чтобы помогать вам в переписке.</b>

<i>Возможности бота:
• Моментально пришлёт уведомление, если ваш собеседник изменит или удалит сообщение 🔔
• Умеет скачивать файлы с таймером, такие как: фото/видео/голосовые/кружки ⏳ </i>

<blockquote>❓Как подключить бота — смотрите на картинке вверху 👆</blockquote>
""", reply_markup=await ikb.start())

@start_router.callback_query(F.data=="to_menu")
async def to_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    await callback.message.delete()
    await callback.message.answer_photo(
        photo="https://s.iimg.su/s/15/gxeuB7Jx3T1OH1Ow2YH3cDONEtthZpTHOO7N6Rbh.jpg",
        caption=f"""Добро пожаловать!
<b>🕵️‍♂️ Этот бот создан, чтобы помогать вам в переписке.</b>

<i>Возможности бота:
• Моментально пришлёт уведомление, если ваш собеседник изменит или удалит сообщение 🔔
• Умеет скачивать файлы с таймером, такие как: фото/видео/голосовые/кружки ⏳ </i>

<blockquote>❓Как подключить бота — смотрите на картинке вверху 👆</blockquote>
""", reply_markup=await ikb.start())

@start_router.callback_query(F.data.startswith("to_menu:"))
async def to_menu_(callback: CallbackQuery, state: FSMContext, bot: Bot):
    user_id = callback.from_user.id
    msg_id = callback.data.split(':')[1]
    await state.clear()
    await callback.message.delete()
    await bot.delete_messages(user_id, [int(msg_id), int(msg_id)+1, int(msg_id)+2])
    await callback.message.answer_photo(
        photo="https://s.iimg.su/s/15/gxeuB7Jx3T1OH1Ow2YH3cDONEtthZpTHOO7N6Rbh.jpg",
        caption=f"""Добро пожаловать!
<b>🕵️‍♂️ Этот бот создан, чтобы помогать вам в переписке.</b>

<i>Возможности бота:
• Моментально пришлёт уведомление, если ваш собеседник изменит или удалит сообщение 🔔
• Умеет скачивать файлы с таймером, такие как: фото/видео/голосовые/кружки ⏳ </i>

<blockquote>❓Как подключить бота — смотрите на картинке вверху 👆</blockquote>
""", reply_markup=await ikb.start())

@start_router.callback_query(F.data == "show_work")
async def show_work(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await callback.message.delete()

    # Подставь сюда свои сохранённые ids (из БД/конфига)
    file_ids = [
        "BAACAgIAAxUHaJ9DZAOpw6BZKxp6F3mPAu-mAAEFAALugQACe-8BSZ5b_ZpQuEnHNgQ",
        "BAACAgIAAxUHaJ9DZIBnSYPy07qKcW6rxQvt_qIAAuyBAAJ77wFJjaZUn6OLs4o2BA",
        "BAACAgIAAxUHaJ9DZHQHlGEKfSnKrlPfJfDIYasAAu2BAAJ77wFJyyb1WyzPAQM2BA",
    ]

    media = [InputMediaVideo(media=fid) for fid in file_ids]
    sent = await callback.message.answer_media_group(media)
    first = sent[0]

    caption_html = (
        "<b>Демонстрация работы бота</b>\n\n"
        "<b>Видео 1:</b> Скачивание медиа с таймером\n"
        "<b>Видео 2:</b> Уведомление об изменении сообщения собеседником\n"
        "<b>Видео 3:</b> Уведомление об удалении сообщения собеседником\n\n"
        "<b>Бот работает даже когда вы оффлайн!</b>"
    )

    await bot.send_message(
        chat_id=first.chat.id,
        text=caption_html,
        parse_mode="HTML",
        reply_to_message_id=first.message_id,
        reply_markup=await ikb.next(first.message_id),
    )