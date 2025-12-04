import logging
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# --- 1. O'zgartirish kerak bo'lgan joylar ---
BOT_TOKEN = "8238933921:AAEBQQ8LY2MbgUgi7o_JOCvpRp4UqdIrD8Q"  # <--- BotFather'dan olingan token
ADMIN_ID = 5256241453  # <--- Sizning shaxsiy Telegram ID raqamingiz

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Foydalanuvchi holatini saqlash uchun lug'at (sodda usul)
# Katta loyihalarda bu o'rniga baza ishlatiladi (SQLite/PostgreSQL)
USER_STATE = {} # {chat_id: True/False} True = Kontakt yuborilgan

# --- 2. Handler funksiyalari ---

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Bot ishga tushirilganda (/start) ishlaydi va kontakt so'raydi."""
    chat_id = update.effective_chat.id

    if USER_STATE.get(chat_id):
        # Agar kontakt oldin yuborilgan bo'lsa
        await update.message.reply_text("Siz kontakt ma'lumotlaringizni allaqachon yuborgansiz. Endi menga xabar yuborishingiz mumkin.")
        return

    # Maxsus klaviatura tugmasi (Kontakt yuborish)
    keyboard = [[
        KeyboardButton("📞 Kontaktni yuborish", request_contact=True)
    ]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

    await update.message.reply_text(
        "Assalomu alaykum! Menga xabar yuborishdan oldin, iltimos, pastdagi tugma orqali telefon raqamingizni tasdiqlang.",
        reply_markup=reply_markup
    )

async def contact_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Foydalanuvchi telefon raqamini yuborganda ishlaydi."""
    chat_id = update.effective_chat.id
    contact = update.message.contact
    
    # Raqamni tekshirish
    if contact and contact.user_id == chat_id:
        phone_number = contact.phone_number
        
        # Holatni yangilash
        USER_STATE[chat_id] = True
        
        # Adminni xabardor qilish
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"Yangi foydalanuvchi ro'yxatdan o'tdi:\n"
                 f"ID: `{chat_id}`\n"
                 f"Telefon raqam: `{phone_number}`\n"
                 f"Username: @{update.effective_user.username or 'yo\'q'}",
            parse_mode='Markdown'
        )

        # Foydalanuvchiga tasdiq xabarini yuborish
        await update.message.reply_text(
            f"Rahmat, kontakt ma'lumotingiz ({phone_number}) qabul qilindi.\nEndi menga bemalol xabar yuborishingiz mumkin. Xabaringiz administratorga yetkaziladi.",
            reply_markup=ReplyKeyboardMarkup([['Xabar yozishni boshlash']], resize_keyboard=True) # Klaviatura o'rniga standart klaviaturaga qaytish uchun
        )
    else:
        # Xavfsizlik uchun, agar foydalanuvchi o'z raqamini emas, boshqa kontaktni yuborsa
        await update.message.reply_text("Iltimos, faqat pastdagi tugma orqali o'zingizning kontaktingizni yuboring.")

async def forward_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kontakt tasdiqlangan bo'lsa, barcha xabarlarni admanga yo'naltiradi."""
    chat_id = update.effective_chat.id
    
    # 1. Kontakt yuborilganligini tekshirish
    if not USER_STATE.get(chat_id):
        # Kontakt yuborilmagan bo'lsa, eslatma berish
        await update.message.reply_text("Iltimos, avval /start buyrug'i orqali telefon raqamingizni tasdiqlang.")
        return

    # 2. Xabarni admanga yo'naltirish
    
    # Agar telefon raqamini qidirish kerak bo'lsa, lug'atni qanday tuzgan bo'lsangiz shunday topasiz.
    # Lekin eng muhimi Telegram ID va username orqali kimligini bilishdir.
    
    sender_info = (f"👤 Yuboruvchi: @{update.effective_user.username or 'username yo\'q'}\n"
                   f"🆔 Chat ID: `{chat_id}`\n"
                   f"------------------------------------")
                   
    # Xabarni admanga yuborish
    try:
        # Admanga xabar va uning manbasini yuboramiz
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"✉️ **Yangi Xabar**\n{sender_info}\n\n{update.message.text}",
            parse_mode='Markdown'
        )
        # Foydalanuvchiga tasdiq berish
        await update.message.reply_text("Xabaringiz administratorga muvaffaqiyatli yetkazildi.")
        
    except Exception as e:
        logging.error(f"Xabarni admanga yuborishda xato: {e}")
        await update.message.reply_text("Xabar yuborishda texnik xato yuz berdi. Iltimos, keyinroq urinib ko'ring.")


# --- 3. Main funksiyasi ---

def main() -> None:
    """Botni ishga tushiruvchi asosiy funksiya."""
    # Application yaratish
    application = Application.builder().token(BOT_TOKEN).build()

    # Handler'larni qo'shish
    application.add_handler(CommandHandler("start", start_command))
    
    # Kontakt yuborilganini ushlab olish uchun handler
    application.add_handler(MessageHandler(filters.CONTACT, contact_received))
    
    # Barcha matnli xabarlarni yo'naltirish uchun handler (Kontakt tekshirilgandan keyin)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, forward_message))

    # Botni doimiy ravishda ishlatish (polling)
    print("Bot ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()