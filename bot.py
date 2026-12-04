import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

TOKEN = os.environ.get("BOT_TOKEN")
client = OpenAI(
    api_key=os.environ.get("sk-6f573797058b44c6b94815939ed29404"),
    base_url="https://api.deepseek.com"
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я бот с DeepSeek. Напиши что-нибудь.")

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

if __name__ == "__main__":
    app = ApplicationBuilder().token(os.environ.get("BOT_TOKEN")).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    
    port = int(os.environ.get("PORT", 8080))
    webhook_url = os.environ.get("RENDER_EXTERNAL_URL")
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=os.environ.get("BOT_TOKEN"),  # путь может быть токеном или другим значением
        webhook_url=f"{webhook_url}/{os.environ.get('BOT_TOKEN')}"
    )
