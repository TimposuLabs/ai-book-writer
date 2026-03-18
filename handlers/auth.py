"""
handlers/auth.py — Whitelist user ID
"""
from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from config.settings import TELEGRAM_ALLOWED_USER_IDS


def authorized_only(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if TELEGRAM_ALLOWED_USER_IDS and update.effective_user.id not in TELEGRAM_ALLOWED_USER_IDS:
            await update.message.reply_text("⛔ Kamu tidak memiliki akses ke bot ini.")
            return
        return await func(update, context)
    return wrapper