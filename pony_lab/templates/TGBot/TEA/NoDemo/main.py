import asyncio
import logging

from os import getenv
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup


BUTTONS = {
    "tea": {
        "text": "Где Чай?",
        "answer": "Чай уже в пути ☕"
    },
    "price": {
        "text": "Сколько стоит Чай?",
        "answer": "С вас 150грн"
    }
}

def initialize_bot() -> tuple[str, Dispatcher]:
    load_dotenv()
    token = getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("Please set BOT_TOKEN environment variable")

    return token, Dispatcher()

def build_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=button["text"],
                    callback_data=key
                )
                for key, button in BUTTONS.items()
            ]
        ]
    )


TOKEN, dp = initialize_bot()
keyboard = build_keyboard()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer("Where my tea Lebovski?", reply_markup=keyboard)


@dp.callback_query(F.data.in_(BUTTONS.keys()))
async def handle_button(callback: CallbackQuery):
    await callback.answer(BUTTONS[callback.data]["answer"])


async def main():
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Бот остановлен")