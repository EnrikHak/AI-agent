import os
import aiohttp
import urllib.parse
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

# Измените в функции image

async def image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args)
    if not prompt:
        await update.message.reply_text("Использование: /image кот в космосе")
        return
    await update.message.reply_text("Генерирую изображение...")
    
    # Новый адрес + URL-кодирование
    encoded_prompt = urllib.parse.quote(prompt)
    url = f"https://gen.pollinations.ai/image/{encoded_prompt}?model=flux"
    
    api_key = os.environ.get("POLLINATIONS_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=60) as resp:
                if resp.status == 200:
                    img_data = await resp.read()
                    await update.message.reply_photo(photo=img_data)
                else:
                    error_text = await resp.text()
                    await update.message.reply_text(f"Ошибка генерации: {resp.status}")
                    print(f"Pollinations error: {error_text[:300]}")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")

from telegram import Update
from telegram.ext import MessageHandler, filters, ContextTypes
import tempfile
import os
from stt_ru import Transcriber

# Инициализируем распознаватель (модель скачается при первом вызове)
# Рекомендуется инициализировать один раз при запуске
transcriber = Transcriber()

async def voice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    voice = update.message.voice
    if not voice:
        return
    
    await update.message.reply_text("Слушаю голосовое сообщение...")
    
    # 1. Скачиваем голосовой файл из Telegram
    file = await context.bot.get_file(voice.file_id)
    # Скачиваем во временный файл (Telegram голосовые сообщения обычно в формате .ogg)
    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
        tmp_path = tmp.name
    await file.download_to_drive(tmp_path)
    
    try:
        # 2. Распознаём речь в текст
        # stt-ru может работать с .ogg напрямую (если установлен ffmpeg)
        # Если ffmpeg не установлен, может потребоваться конвертация, но обычно stt-ru справляется
        result = transcriber.transcribe(tmp_path)
        recognized_text = result.text  # Получаем распознанный текст
        
        if not recognized_text.strip():
            await update.message.reply_text("Не удалось распознать речь, попробуйте ещё раз.")
            return
        
        await update.message.reply_text(f"Вы сказали: {recognized_text}\n\nДумаю...")
        
        # 3. Передаём распознанный текст в вашу существующую модель ИИ
        import asyncio
        loop = asyncio.get_event_loop()
        resp = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model="auto",
                messages=[{"role": "user", "content": recognized_text}],
            )
        )
        answer = resp.choices[0].message.content
        await update.message.reply_text(answer)
        
    except Exception as e:
        await update.message.reply_text(f"Ошибка обработки голоса: {e}")
    finally:
        # Удаляем временный файл
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
            
# ========== 4. Запуск приложения (Webhook для Render) ==========
if __name__ == "__main__":
    app = ApplicationBuilder().token(bot_token).build()

    # Регистрация обработчиков
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("image", image))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.add_handler(MessageHandler(filters.VOICE, voice_handler))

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
