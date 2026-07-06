from flask import Flask, request
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

import sqlite3
import asyncio
import threading

# ==========================================
# CHANGE THIS
# ==========================================
BOT_TOKEN = "8881660013:AAEp4d_oG2-DRVNonEZURibCjmov7Rp1_LM"

# ==========================================
# DATABASE
# ==========================================
conn = sqlite3.connect("subscribers.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS subscribers(
    chat_id INTEGER PRIMARY KEY
)
""")

conn.commit()

# ==========================================
# FLASK
# ==========================================
app = Flask(__name__)

# ==========================================
# TELEGRAM
# ==========================================
application = Application.builder().token(BOT_TOKEN).build()

# ==========================================
# /start
# ==========================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    cursor.execute(
        "INSERT OR IGNORE INTO subscribers(chat_id) VALUES(?)",
        (chat_id,)
    )
    conn.commit()

    await update.message.reply_text(
        "✅ You are subscribed.\n\nYou will now receive all TradingView alerts."
    )

# ==========================================
# /unsubscribe
# ==========================================
async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    cursor.execute(
        "DELETE FROM subscribers WHERE chat_id=?",
        (chat_id,)
    )
    conn.commit()

    await update.message.reply_text(
        "❌ You have been unsubscribed."
    )

# ==========================================
# REGISTER COMMANDS
# ==========================================
application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("unsubscribe", unsubscribe))

# ==========================================
# WEBHOOK FROM TRADINGVIEW
# ==========================================
@app.route("/webhook", methods=["POST"])
def webhook():

    data = request.get_json(silent=True)

    if data and "message" in data:
        message = data["message"]
    else:
        message = request.data.decode("utf-8")

    cursor.execute("SELECT chat_id FROM subscribers")
    users = cursor.fetchall()

    async def send_all():
        for user in users:
            try:
                await application.bot.send_message(
                    chat_id=user[0],
                    text=message
                )
            except Exception as e:
                print(f"Failed {user[0]} : {e}")

    asyncio.run(send_all())

    return "OK", 200


# ==========================================
# RUN APP
# ==========================================
# ==========================================
# RUN TELEGRAM BOT
# ==========================================
def run_bot():
    application.run_polling(drop_pending_updates=True)

# ==========================================
# MAIN
# ==========================================
if __name__ == "__main__":

    bot_thread = threading.Thread(target=run_bot)
    bot_thread.daemon = True
    bot_thread.start()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )