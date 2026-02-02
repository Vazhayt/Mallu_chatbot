import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = "8232245490:AAGi2uNqFzV-izEm04T7RESpjgPQic8T1lM"

logging.basicConfig(level=logging.INFO)

# ===== DATA STORAGE =====
waiting_pool = []  
active_chats = {}  
user_profiles = {}  


# ===== KEYBOARD =====
menu = ReplyKeyboardMarkup(
    [["Find Chat", "Next", "Stop"]],
    resize_keyboard=True
)


# ===== START =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Anonymous Match Bot\n\n"
        "Send profile like this:\n"
        "Age Gender Interest\n\n"
        "Example:\n"
        "19 Male Gaming",
        reply_markup=menu
    )


# ===== PROFILE SET =====
async def set_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text in ["Find Chat", "Next", "Stop"]:
        return

    try:
        age, gender, interest = text.split(" ", 2)

        user_profiles[user_id] = {
            "age": int(age),
            "gender": gender.lower(),
            "interest": interest.lower()
        }

        await update.message.reply_text(
            "✅ Profile Saved!\nPress Find Chat"
        )

    except:
        await update.message.reply_text(
            "❌ Wrong format.\nExample:\n19 Male Gaming"
        )


# ===== MATCH FUNCTION =====
def is_match(user1, user2):
    # Age difference max 5 years
    if abs(user1["age"] - user2["age"]) > 5:
        return False

    # Same interest
    if user1["interest"] != user2["interest"]:
        return False

    return True


# ===== FIND CHAT =====
async def find_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in user_profiles:
        await update.message.reply_text("❗ Set profile first")
        return

    if user_id in active_chats:
        await update.message.reply_text("⚠️ Already in chat")
        return

    my_profile = user_profiles[user_id]

    for waiting_user in waiting_pool:
        if waiting_user == user_id:
            continue

        partner_profile = user_profiles.get(waiting_user)

        if partner_profile and is_match(my_profile, partner_profile):

            active_chats[user_id] = waiting_user
            active_chats[waiting_user] = user_id

            waiting_pool.remove(waiting_user)

            await context.bot.send_message(user_id, "✅ Connected!")
            await context.bot.send_message(waiting_user, "✅ Connected!")

            return

    waiting_pool.append(user_id)
    await update.message.reply_text("⏳ Waiting for match...")


# ===== STOP CHAT =====
async def stop_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id in active_chats:
        partner = active_chats[user_id]

        del active_chats[user_id]
        if partner in active_chats:
            del active_chats[partner]

        await context.bot.send_message(partner, "❌ Partner left")
        await update.message.reply_text("🛑 Chat ended")
    else:
        await update.message.reply_text("⚠️ Not in chat")


# ===== NEXT CHAT =====
async def next_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await stop_chat(update, context)
    await find_chat(update, context)


# ===== MESSAGE RELAY =====
async def relay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id in active_chats:
        partner = active_chats[user_id]

        try:
            await update.message.copy(partner)
        except:
            pass
    else:
        await set_profile(update, context)


# ===== MAIN =====
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex("^Find Chat$"), find_chat))
    app.add_handler(MessageHandler(filters.Regex("^Stop$"), stop_chat))
    app.add_handler(MessageHandler(filters.Regex("^Next$"), next_chat))
    app.add_handler(MessageHandler(filters.ALL, relay))

    print("Bot Running...")
    app.run_polling()


if __name__ == "__main__":
    main()