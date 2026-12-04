import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Бот работает.")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    
    # Render автоматически назначит PORT
    port = int(os.environ.get("PORT", 8080))
    
    # Ключевой момент: используем webhook, а не polling
    webhook_url = os.environ.get("RENDER_EXTERNAL_URL")  # Render автоматически предоставляет этот адрес
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        webhook_url=f"{webhook_url}/{TOKEN}",
        url_path=TOKEN
    )
