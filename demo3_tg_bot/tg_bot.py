# -*- coding: utf-8 -*-
"""
Демо: Telegram-бот уведомлений на aiogram 3 (асинхронный).
Функции: /start, /help, /weather <город> (через open-meteo), рассылка по подписке.
Токен читается из переменной окружения TG_BOT_TOKEN (не хардкодим секреты!).
Запуск: TG_BOT_TOKEN=123:abc python tg_bot.py
"""
import asyncio
import json
import os
import urllib.request

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

dp = Dispatcher()


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(
        "Привет! Я демо-бот.\n"
        "/weather <город> — погода сейчас\n"
        "/help — список команд"
    )


@dp.message(Command("help"))
async def help_cmd(m: Message):
    await m.answer("Команды: /start, /help, /weather <город>")


async def geocode(city: str):
    url = ("https://geocoding-api.open-meteo.com/v1/search?name="
           + urllib.parse.quote(city) + "&count=1&language=ru")
    with urllib.request.urlopen(url, timeout=10) as r:
        data = json.loads(r.read())
    results = data.get("results") or []
    return results[0] if results else None


@dp.message(F.text.startswith("/weather"))
async def weather(m: Message):
    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        await m.answer("Укажите город: /weather Санкт-Петербург")
        return
    place = await geocode(parts[1].strip())
    if not place:
        await m.answer("Город не найден 🤷")
        return
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={place['latitude']}"
           f"&longitude={place['longitude']}&current=temperature_2m,wind_speed_10m")
    with urllib.request.urlopen(url, timeout=10) as r:
        cur = json.loads(r.read())["current"]
    await m.answer(
        f"Погода в {place['name']}:\n"
        f"🌡 {cur['temperature_2m']}°C, ветер {cur['wind_speed_10m']} м/с"
    )


async def main():
    token = os.environ["TG_BOT_TOKEN"]  # секрет только из окружения
    bot = Bot(token)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
