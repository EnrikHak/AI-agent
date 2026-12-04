import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from ainative_openai import OpenAI
import aiohttp

bot_token = os.environ.get("BOT_TOKEN")
deepseek_key = os.environ.get("DEEPSEEK_API_KEY")

if not bot_token:
    raise SystemExit("ОШИБКА: переменная BOT_TOKEN не задана на Render!")
if not deepseek_key:
    raise SystemExit("ОШИБКА: переменная DEEPSEEK_API_KEY не задана на Render!")

print(f"BOT_TOKEN найден, длина: {len(bot_token)}")
print(f"DEEPSEEK_API_KEY найден, длина: {len(deepseek_key)}")

TOKEN = bot_token
client = OpenAI()
response = client.chat.completions.create(
    model="meta-llama/Llama-3.3-70B-Instruct",  # начните с этой модели для проверки
    messages=[{"role": "user", "content": "Привет"}]
)
print(response.choices[0].message.content)

# ... дальше функции start, chat, image ...

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Чё как?! Я бот с DeepSeek. Напиши что-нибудь.")

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    await update.message.reply_text("Думаю...")
    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": user_text}]
        )
        await update.message.reply_text(resp.choices[0].message.content)
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")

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

if __name__ == "__main__":
    app = ApplicationBuilder().token(os.environ.get("BOT_TOKEN")).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.add_handler(CommandHandler("image", image))
    
    port = int(os.environ.get("PORT", 8080))
    webhook_url = os.environ.get("RENDER_EXTERNAL_URL")
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=os.environ.get("BOT_TOKEN"),  # путь может быть токеном или другим значением
        webhook_url=f"{webhook_url}/{os.environ.get('BOT_TOKEN')}"
    )
