import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from leads_bot.bot import build_router
from leads_bot.config import load_config
from leads_bot.storage import make_storage


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    cfg = load_config()
    storage = make_storage(cfg)
    bot = Bot(cfg.bot_token, default=DefaultBotProperties(parse_mode=None))
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(build_router(cfg, storage))
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
