import os
import aiohttp
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ========== 1. Проверка переменных окружения ==========
bot_token = os.environ.get("BOT_TOKEN")
if not bot_token:
    raise SystemExit("ОШИБКА: переменная BOT_TOKEN не задана на Render!")

# freelm автоматически найдёт доступные бесплатные ключи из переменных окружения
# (например, GEMINI_API_KEY, GROQ_API_KEY и т.д.)
# Если ключей нет, он попробует анонимные бесплатные эндпоинты

# ========== 2. Инициализация LLM-клиента ==========
# Используем freelm.compat.OpenAI — это замена официального SDK OpenAI,
# которая автоматически маршрутизирует запросы через бесплатные провайдеры.
from freelm.compat import OpenAI

# Примечание: freelm.compat.OpenAI в настоящее время является синхронным.
# Для простоты в этом примере используется синхронный вызов, обёрнутый в поток.
import asyncio

client = OpenAI()

# ========== 3. Обработчики команд ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Чё как?! Я бот с бесплатной нейросетью.\n"
        "Напиши мне что-нибудь, или используй /image <запрос> для генерации картинки."
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    await update.message.reply_text("Думаю...")
    
    try:
        # freelm синхронный, поэтому запускаем в отдельном потоке,
        # чтобы не блокировать event loop Telegram-бота
        loop = asyncio.get_event_loop()
        resp = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model="auto",  # freelm автоматически выберет доступную бесплатную модель
                messages=[{"role": "user", "content": user_text}],
            )
        )
        answer = resp.choices[0].message.content
        await update.message.reply_text(answer)
    except Exception as e:
        await update.message.reply_text(f"Ошибка модели: {e}")

async def image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args)
    if not prompt:
        await update.message.reply_text("Использование: /image кот в космосе")
        return
    
    await update.message.reply_text("Генерирую изображение...")
    url = f"https://image.pollinations.ai/prompt/{prompt}"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=60) as resp:
                if resp.status == 200:
                    img_data = await resp.read()
                    await update.message.reply_photo(photo=img_data)
                else:
                    await update.message.reply_text("Генерация не удалась, попробуйте позже.")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")

# ========== 4. Запуск приложения (Webhook для Render) ==========
if __name__ == "__main__":
    app = ApplicationBuilder().token(bot_token).build()

    # Регистрация обработчиков
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("image", image))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    # Получаем порт и внешний URL, которые Render предоставляет автоматически
    port = int(os.environ.get("PORT", 8080))
    render_url = os.environ.get("RENDER_EXTERNAL_URL")

    if not render_url:
        raise SystemExit("ОШИБКА: переменная RENDER_EXTERNAL_URL не найдена. "
                         "Убедитесь, что сервис развёрнут на Render как Web Service.")

    # Запуск в режиме Webhook (обязательно для бесплатного тарифа Render)
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=bot_token,
        webhook_url=f"{render_url}/{bot_token}"
    )
