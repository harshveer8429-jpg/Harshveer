import os
import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from keep_alive import keep_alive

# --- CONFIG ---
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
CHANNELS = ["@kharidobecho1"]
REF_BONUS = 3
MIN_WITHDRAW = 3
ADMIN_GROUP = "@withdrawharshveer"
ADMIN_ID = 7542423706

# --- DB Setup ---
conn = sqlite3.connect("users.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    balance REAL DEFAULT 0,
    ref_by INTEGER
)""")
cur.execute("""CREATE TABLE IF NOT EXISTS withdraw_requests(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL,
    upi TEXT,
    status TEXT DEFAULT 'pending'
)""")
conn.commit()

# Ensure admin balance
cur.execute("SELECT balance FROM users WHERE user_id=?", (ADMIN_ID,))
row = cur.fetchone()
if row is None:
    cur.execute("INSERT INTO users (user_id, balance) VALUES (?, ?)", (ADMIN_ID, 100))
    conn.commit()
elif row[0] < 100:
    cur.execute("UPDATE users SET balance=? WHERE user_id=?", (100, ADMIN_ID))
    conn.commit()

logging.basicConfig(level=logging.INFO)

# --- USER FUNCTIONS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id

    cur.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    data = cur.fetchone()
    if not data:
        ref_by = None
        if context.args:
            try:
                ref_by = int(context.args[0])
            except:
                pass
        cur.execute("INSERT INTO users (user_id, ref_by) VALUES (?, ?)", (uid, ref_by))
        conn.commit()
        if ref_by and ref_by != uid:
            cur.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (REF_BONUS, ref_by))
            conn.commit()

    buttons = [[InlineKeyboardButton("✅ Joined Channel", callback_data="check")]]
    await update.message.reply_text("🚀 Welcome! Join channel first 👉 @kharidobecho1",
                                    reply_markup=InlineKeyboardMarkup(buttons))

async def check_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    for ch in CHANNELS:
        try:
            member = await context.bot.get_chat_member(ch, uid)
            if member.status in ["left", "kicked"]:
                await query.answer("❌ You must join the channel first!")
                return
        except:
            await query.answer("❌ Error checking channel.")
            return

    buttons = [
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("👥 Refer & Earn", callback_data="refer")],
        [InlineKeyboardButton("🏦 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("📜 My Withdrawal History", callback_data="history")]
    ]
    await query.message.reply_text("✅ Verified! Choose an option:", reply_markup=InlineKeyboardMarkup(buttons))

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    cur.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
    bal = cur.fetchone()[0]
    await query.message.reply_text(f"💰 Your Balance: ₹{bal}")

async def refer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    link = f"https://t.me/{context.bot.username}?start={uid}"
    await query.message.reply_text(f"👥 Share this link:
{link}\nEarn ₹{REF_BONUS} per referral!")

# (Other functions omitted for brevity — keep full logic from your earn.py)

# --- MAIN ---
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(check_join, pattern="check"))
    app.add_handler(CallbackQueryHandler(balance, pattern="balance"))
    app.add_handler(CallbackQueryHandler(refer, pattern="refer"))

    print("🤖 Bot running...")
    app.run_polling()

if __name__ == "__main__":
    keep_alive()
    main()
