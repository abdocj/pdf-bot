import hashlib
import io
import os

from PIL import Image, ImageOps
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

TOKEN = os.environ["9143937251:AAHUqDpf40fkdEbtRzOjHT2fKWMm1WpQ-Ag"]  # from @BotFather
MAX_PHOTOS = 30


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Send me your photos, then send /pdf.\nSend /clear to start again."
    )


async def add_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    photos = context.user_data.setdefault("photos", {})
    if len(photos) >= MAX_PHOTOS:
        await message.reply_text("That is the limit. Send /pdf or /clear.")
        return
    source = message.photo[-1] if message.photo else message.document
    file = await source.get_file()
    photos[message.message_id] = bytes(await file.download_as_bytearray())
    await message.reply_text("Added. Send more, or /pdf.")


async def make_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photos = context.user_data.get("photos")
    if not photos:
        await update.message.reply_text("Send a photo first.")
        return
    pages = []
    for key in sorted(photos):  # keep the order they were sent in
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(photos[key])))
        pages.append(image.convert("RGB"))
    pdf = io.BytesIO()
    pages[0].save(pdf, "PDF", save_all=True, append_images=pages[1:])
    pdf.seek(0)
    await update.message.reply_document(pdf, filename="photos.pdf")
    photos.clear()


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Cleared.")


app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("pdf", make_pdf))
app.add_handler(CommandHandler("clear", clear))
app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, add_photo))
url = os.environ.get("RENDER_EXTERNAL_URL")  # set by Render
if url:
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path="telegram",
        webhook_url=f"{url}/telegram",
        secret_token=hashlib.sha256(TOKEN.encode()).hexdigest(),
    )
else:
    app.run_polling()
