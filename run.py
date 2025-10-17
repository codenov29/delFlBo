import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from database.models import async_main
from handlers.start import start_router
from handlers.top_up import top_up_router
from handlers.business import business_router
from handlers.apanel.admin import admin_router
from handlers.apanel.broadcast import broadcast_router
from functions.ban import ban_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    await async_main()
    async with Bot(token=os.getenv('TOKEN'),
                   default=DefaultBotProperties(parse_mode=ParseMode.HTML)) as bot:

        dp = Dispatcher(storage=MemoryStorage())
        dp.include_routers(
            start_router, top_up_router, admin_router, 
            broadcast_router, ban_router, business_router
        )

        # updates = set(dp.resolve_used_update_types())
        # updates.update({
        #     "business_connection",
        #     "business_message",
        #     "edited_business_message",
        #     "deleted_business_messages",
        # })

        logging.info('Бот запущен')
        await dp.start_polling(bot) #, allowed_updates=list(updates)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info('Бот остановлен')
    except Exception as e:
        logging.critical(f'Критическая ошибка: {str(e)}', exc_info=True)