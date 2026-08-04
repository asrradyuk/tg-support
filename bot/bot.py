import asyncio
import logging
import os

import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

API_URL = os.environ.get("API_URL", "http://localhost:8000")
INTERNAL_TOKEN = os.environ.get("INTERNAL_TOKEN", "dev-internal")
BOT_TOKEN = os.environ["BOT_TOKEN"]

GREETING = "Здравствуйте! Напишите ваш вопрос — оператор поддержки ответит вам прямо здесь."

dp = Dispatcher()
http = httpx.AsyncClient(base_url=API_URL, timeout=10)


@dp.message(CommandStart())
async def on_start(m: Message):
    await m.answer(GREETING)


@dp.message(F.text)
async def on_text(m: Message):
    await http.post(
        "/internal/incoming",
        headers={"X-Internal-Token": INTERNAL_TOKEN},
        json={
            "user_id": m.from_user.id,
            "username": m.from_user.username,
            "first_name": m.from_user.first_name,
            "text": m.text,
        },
    )


@dp.message()
async def on_other(m: Message):
    await m.answer("Пока я умею работать только с текстом — опишите вопрос словами.")


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(BOT_TOKEN)
    try:
        await dp.start_polling(bot)
    finally:
        await http.aclose()


if __name__ == "__main__":
    asyncio.run(main())
