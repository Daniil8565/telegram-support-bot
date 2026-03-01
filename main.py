import asyncio
import logging
import os
import re
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import TokenBasedRequestHandler, setup_application
from aiohttp import web

# === ENVIRONMENT VARIABLES (задаёшь в настройках Render/Railway) ===
TOKEN = os.getenv("TOKEN")
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID"))
BOT_USERNAME = os.getenv("BOT_USERNAME", "elliottwaveclub_support_bot")  # username бота БЕЗ @

bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def start_handler(message: types.Message):
    await message.reply("Привет, это поддержка Elliott Wave Club. Напиши свой вопрос и мы ответим на него с 9:00 до 18:00 по Мск.")

@dp.message()
async def message_handler(message: types.Message):
    if message.chat.id == OWNER_CHAT_ID:
        # Ответ от тебя (reply)
        if message.reply_to_message:
            original_text = message.reply_to_message.text
            match = re.search(r'\(ID: (\d+)\)', original_text)
            if match:
                user_id = int(match.group(1))
                try:
                    await bot.send_message(user_id, message.text)
                    await message.reply("✅ Ответ отправлен пользователю.")
                except Exception as e:
                    await message.reply(f"❌ Ошибка отправки: {str(e)}")
            else:
                await message.reply("Не удалось найти ID пользователя.")
        else:
            await message.reply("Чтобы ответить, reply на сообщение с вопросом.")
    else:
        # Новый вопрос от пользователя
        await bot.send_message(
            OWNER_CHAT_ID,
            f"Новый вопрос от @{message.from_user.username or 'без_ника'} (ID: {message.from_user.id}):\n\n{message.text}"
        )

async def on_startup(dispatcher: Dispatcher):
    # Webhook URL после деплоя (Render автоматически подставит)
    webhook_path = f"/webhook/{TOKEN}"
    webhook_url = f"https://{os.getenv('RENDER_EXTERNAL_HOSTNAME', 'your-deploy-url.com')}{webhook_path}"
    await bot.set_webhook(webhook_url)
    logging.info(f"✅ Webhook установлен: {webhook_url}")

async def main():
    logging.basicConfig(level=logging.INFO)
    app = web.Application()

    # Защищённый handler (токен в пути)
    webhook_handler = TokenBasedRequestHandler(dispatcher=dp)
    webhook_handler.register(app, path=f"/webhook/{TOKEN}")

    setup_application(app, dp, bot=bot)
    app.on_startup.append(on_startup)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", 8080)))
    await site.start()

    logging.info("🚀 Сервер запущен, бот готов к работе 24/7")
    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        await bot.delete_webhook()

if __name__ == "__main__":
    asyncio.run(main())