import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

# ===================== SOZLAMALAR =====================
BOT_TOKEN = "8779357401:AAHGbU2lKhkNang3_1wS-nNQ7IjibA0CEVg"
ADMIN_USERNAME = "@saydiraxmonov"

# ===================== MAHSULOTLAR =====================
PRODUCTS = {
    "1": {"name": "👕 Futbolka", "price": 100000, "desc": "Sifatli futbolkalar", "emoji": "👕"},
    "2": {"name": "🧢 Papoq", "price": 10000, "desc": "Zamonaviy papoqlar", "emoji": "🧢"},
}

# Conversation states
GET_NAME, GET_PHONE, GET_ADDRESS = range(3)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== YORDAMCHI FUNKSIYALAR ====================

def get_cart(context):
    if "cart" not in context.user_data:
        context.user_data["cart"] = {}
    return context.user_data["cart"]

def cart_total(cart):
    total = 0
    for pid, qty in cart.items():
        total += PRODUCTS[pid]["price"] * qty
    return total

def format_price(price):
    return f"{price:,} so'm".replace(",", " ")

# ==================== ASOSIY MENYULAR ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = [
        [InlineKeyboardButton("🛍️ Mahsulotlar", callback_data="catalog")],
        [InlineKeyboardButton("🛒 Savat", callback_data="cart"),
         InlineKeyboardButton("📦 Buyurtma", callback_data="my_orders")],
        [InlineKeyboardButton("📞 Aloqa", callback_data="contact")],
    ]
    text = (
        "👗 *Kiym Savdo Botga Xush Kelibsiz!*\n\n"
        "Bizda eng sifatli kiyimlar mavjud.\n"
        "Quyidagi bo'limlardan birini tanlang:"
    )
    if update.message:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def show_catalog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    for pid, p in PRODUCTS.items():
        keyboard.append([InlineKeyboardButton(
            f"{p['emoji']} {p['name']} — {format_price(p['price'])}",
            callback_data=f"product_{pid}"
        )])
    keyboard.append([InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")])
    await query.edit_message_text(
        "🛍️ *Mahsulotlar katalogi*\nMahsulotni bosing:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def show_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pid = query.data.split("_")[1]
    p = PRODUCTS[pid]
    cart = get_cart(context)
    in_cart = cart.get(pid, 0)

    text = (
        f"{p['emoji']} *{p['name']}*\n\n"
        f"💰 Narx: *{format_price(p['price'])}*\n"
        f"📝 {p['desc']}\n"
    )
    if in_cart:
        text += f"\n🛒 Savatda: *{in_cart} ta*"

    keyboard = [
        [InlineKeyboardButton("➕ Savatga qo'shish", callback_data=f"add_{pid}")],
        [InlineKeyboardButton("🛒 Savatni ko'rish", callback_data="cart")],
        [InlineKeyboardButton("◀️ Katalogga qaytish", callback_data="catalog")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def add_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("✅ Savatga qo'shildi!")
    pid = query.data.split("_")[1]
    cart = get_cart(context)
    cart[pid] = cart.get(pid, 0) + 1
    await show_product(update, context)

async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cart = get_cart(context)

    if not cart:
        keyboard = [[InlineKeyboardButton("🛍️ Xarid qilish", callback_data="catalog")],
                    [InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")]]
        await query.edit_message_text(
            "🛒 *Savat bo'sh*\n\nMahsulot qo'shish uchun katalogga o'ting.",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
        )
        return

    text = "🛒 *Sizning savatingiz:*\n\n"
    keyboard = []
    for pid, qty in cart.items():
        p = PRODUCTS[pid]
        subtotal = p["price"] * qty
        text += f"{p['emoji']} {p['name']}\n   {qty} x {format_price(p['price'])} = *{format_price(subtotal)}*\n\n"
        keyboard.append([
            InlineKeyboardButton("➖", callback_data=f"minus_{pid}"),
            InlineKeyboardButton(f"{qty} ta", callback_data="noop"),
            InlineKeyboardButton("➕", callback_data=f"add_{pid}"),
        ])

    text += f"💳 *Jami: {format_price(cart_total(cart))}*"
    keyboard.append([InlineKeyboardButton("✅ Buyurtma berish", callback_data="order")])
    keyboard.append([InlineKeyboardButton("🗑️ Savatni tozalash", callback_data="clear_cart")])
    keyboard.append([InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")])

    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def minus_from_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pid = query.data.split("_")[1]
    cart = get_cart(context)
    if pid in cart:
        cart[pid] -= 1
        if cart[pid] <= 0:
            del cart[pid]
    await show_cart(update, context)

async def clear_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("🗑️ Savat tozalandi")
    context.user_data["cart"] = {}
    await show_cart(update, context)

# ==================== BUYURTMA JARAYONI ====================

async def start_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cart = get_cart(context)
    if not cart:
        await query.answer("❌ Savat bo'sh!", show_alert=True)
        return ConversationHandler.END

    await query.edit_message_text(
        "📦 *Buyurtma rasmiylashtirish*\n\n"
        "1️⃣ Ismingizni kiriting:\n"
        "_(Masalan: Alisher Karimov)_",
        parse_mode="Markdown"
    )
    return GET_NAME

async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["order_name"] = update.message.text
    await update.message.reply_text(
        "2️⃣ *Telefon raqamingizni kiriting:*\n"
        "_(Masalan: +998901234567)_",
        parse_mode="Markdown"
    )
    return GET_PHONE

async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["order_phone"] = update.message.text
    await update.message.reply_text(
        "3️⃣ *Yetkazib berish manzilini kiriting:*\n"
        "_(Masalan: Samarqand, ko'cha, uy raqami)_",
        parse_mode="Markdown"
    )
    return GET_ADDRESS

async def get_address(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["order_address"] = update.message.text
    cart = get_cart(context)

    order_text = (
        f"✅ *Buyurtmangiz qabul qilindi!*\n\n"
        f"👤 Ism: {context.user_data['order_name']}\n"
        f"📞 Telefon: {context.user_data['order_phone']}\n"
        f"📍 Manzil: {context.user_data['order_address']}\n\n"
        f"🛍️ *Buyurtma tarkibi:*\n"
    )
    for pid, qty in cart.items():
        p = PRODUCTS[pid]
        order_text += f"  • {p['name']} x{qty} = {format_price(p['price']*qty)}\n"
    order_text += f"\n💳 *Jami: {format_price(cart_total(cart))}*\n\n"
    order_text += f"📲 Tez orada operator siz bilan bog'lanadi!\n"
    order_text += f"📞 Aloqa: +998930006322"

    await update.message.reply_text(order_text, parse_mode="Markdown")

    # Adminga xabar yuborish
    admin_text = (
        f"🔔 *YANGI BUYURTMA!*\n\n"
        f"👤 {context.user_data['order_name']}\n"
        f"📞 {context.user_data['order_phone']}\n"
        f"📍 {context.user_data['order_address']}\n"
        f"🆔 User ID: {update.effective_user.id}\n"
        f"👤 Username: @{update.effective_user.username or 'yoq'}\n\n"
    )
    for pid, qty in cart.items():
        p = PRODUCTS[pid]
        admin_text += f"  • {p['name']} x{qty} = {format_price(p['price']*qty)}\n"
    admin_text += f"\n💳 *Jami: {format_price(cart_total(cart))}*"

    try:
        await context.bot.send_message(
            chat_id=ADMIN_USERNAME,
            text=admin_text,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Admin xabari yuborilmadi: {e}")

    context.user_data["cart"] = {}

    keyboard = [[InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")]]
    await update.message.reply_text("Bosh sahifaga qaytish:", reply_markup=InlineKeyboardMarkup(keyboard))
    return ConversationHandler.END

async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Buyurtma bekor qilindi.")
    return ConversationHandler.END

# ==================== ALOQA ====================

async def contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")]]
    await query.edit_message_text(
        "📞 *Aloqa*\n\n"
        "🏪 Do'kon: Kiym Savdo Bot\n"
        "📱 Telefon: +998930006322\n"
        "💬 Telegram: @saydiraxmonov\n"
        "📍 Manzil: Samarqand\n"
        "🕐 Ish vaqti: 9:00 - 21:00",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def noop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()

# ==================== MAIN ====================

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    order_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_order, pattern="^order$")],
        states={
            GET_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            GET_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            GET_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)],
        },
        fallbacks=[CommandHandler("cancel", cancel_order)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(order_conv)
    app.add_handler(CallbackQueryHandler(show_catalog, pattern="^catalog$"))
    app.add_handler(CallbackQueryHandler(show_product, pattern="^product_"))
    app.add_handler(CallbackQueryHandler(add_to_cart, pattern="^add_"))
    app.add_handler(CallbackQueryHandler(minus_from_cart, pattern="^minus_"))
    app.add_handler(CallbackQueryHandler(show_cart, pattern="^cart$"))
    app.add_handler(CallbackQueryHandler(clear_cart, pattern="^clear_cart$"))
    app.add_handler(CallbackQueryHandler(contact, pattern="^contact$"))
    app.add_handler(CallbackQueryHandler(noop, pattern="^noop$"))
    app.add_handler(CallbackQueryHandler(start, pattern="^home$"))

    print("✅ Kiym Savdo Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
