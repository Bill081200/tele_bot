import os
import sys
import io
import csv
import logging
from datetime import datetime
from dotenv import load_dotenv

# Fix Windows console UTF-8 encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

from parser import parse_expense_text, format_rupiah
from database import (
    init_db,
    add_expense,
    delete_last_expense,
    delete_expense_by_id,
    get_expenses_today,
    get_summary_period,
    get_summary_month,
    get_recent_expenses,
    get_all_expenses_for_export
)
from keyboards import (
    get_main_menu_keyboard,
    get_undo_inline_keyboard,
    get_report_navigation_keyboard
)

# Load environment variables
load_dotenv()
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def make_progress_bar(pct: float, length: int = 10) -> str:
    filled = int(round(length * pct / 100.0))
    filled = max(0, min(length, filled))
    return "=" * filled + "-" * (length - filled)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_name = update.effective_user.first_name or "Teman"
    welcome_text = (
        f"Halo, <b>{user_name}</b>! Selamat datang di <b>Expense Tracker Bot</b>.\n\n"
        "<b>Cara Mencatat Pengeluaran:</b>\n"
        "Cukup ketik pengeluaranmu seperti biasa, contoh:\n"
        "• <code>kopi 25k</code>\n"
        "• <code>makan siang 35.000</code>\n"
        "• <code>bensin 50rb</code>\n"
        "• <code>sewa kos 1.5jt</code>\n"
        "• <code>25k nasi padang</code>\n\n"
        "<b>Fitur & Laporan:</b>\n"
        "Gunakan tombol menu di bawah atau perintah:\n"
        "• /hariini - Pengeluaran hari ini\n"
        "• /mingguan - Rekap 7 hari terakhir\n"
        "• /bulanan - Rekap bulan berjalan\n"
        "• /riwayat - 10 transaksi terakhir\n"
        "• /batal - Batalkan transaksi terakhir\n"
        "• /export - Unduh riwayat (CSV/Excel)\n\n"
        "<i>Coba sekarang: ketik misalnya <code>kopi 25k</code>!</i>"
    )
    await update.message.reply_html(
        welcome_text,
        reply_markup=get_main_menu_keyboard()
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "<b>Panduan Penggunaan Expense Tracker Bot</b>\n\n"
        "<b>1. Format Pencatatan:</b>\n"
        "• <code>[nama item] [nominal]</code> -> contoh: <code>bakso 20k</code>\n"
        "• <code>[nominal] [nama item]</code> -> contoh: <code>20rb bakso</code>\n\n"
        "<b>2. Satuan yang Didukung:</b>\n"
        "• <code>k</code> / <code>rb</code> / <code>ribu</code> -> Ribuan (25k = 25.000)\n"
        "• <code>jt</code> / <code>juta</code> -> Jutaan (1.5jt = 1.500.000)\n"
        "• Angka biasa: <code>25000</code>, <code>25.000</code>, <code>Rp 25.000</code>\n\n"
        "<b>3. Kategori Otomatis:</b>\n"
        "Bot otomatis mendeteksi kategori seperti Makanan, Transportasi, Belanja, Tagihan, Hiburan, dan Kesehatan.\n\n"
        "<b>4. Perintah Cepat:</b>\n"
        "/hariini - Rekap pengeluaran hari ini\n"
        "/mingguan - Rekap mingguan (7 hari)\n"
        "/bulanan - Rekap bulanan\n"
        "/riwayat - 10 transaksi terakhir\n"
        "/batal - Membatalkan transaksi terakhir\n"
        "/export - Download CSV data pengeluaran"
    )
    await update.message.reply_html(help_text, reply_markup=get_main_menu_keyboard())

async def handle_expense_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Handle reply keyboard button triggers
    if text == 'Hari Ini' or text == '📅 Hari Ini':
        await today_command(update, context)
        return
    elif text == 'Mingguan' or text == '📊 Mingguan':
        await weekly_command(update, context)
        return
    elif text == 'Bulanan' or text == '📈 Bulanan':
        await monthly_command(update, context)
        return
    elif text == 'Riwayat' or text == '🕒 Riwayat':
        await history_command(update, context)
        return
    elif text == 'Batal Terakhir' or text == '↩️ Batal Terakhir':
        await undo_command(update, context)
        return
    elif text == 'Bantuan' or text == 'ℹ️ Bantuan':
        await help_command(update, context)
        return
        
    parsed = parse_expense_text(text)
    if not parsed:
        reply_msg = (
            "Format belum dikenali.\n\n"
            "Coba ketik seperti ini:\n"
            "• <code>kopi 25k</code>\n"
            "• <code>makan siang 35.000</code>\n"
            "• <code>bensin 50rb</code>\n"
            "• <code>sewa kos 1.5jt</code>"
        )
        await update.message.reply_html(reply_msg)
        return

    # Simpan ke Database
    expense = add_expense(
        user_id=user_id,
        amount=parsed['amount'],
        description=parsed['description'],
        category=parsed['category']
    )
    
    # Ambil total hari ini untuk update running total
    _, today_total = get_expenses_today(user_id)
    
    response = (
        f"<b>Tercatat!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"Item: <b>{expense['description']}</b>\n"
        f"Nominal: <b>{format_rupiah(expense['amount'])}</b>\n"
        f"Kategori: <b>{expense['category']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"Total hari ini: <b>{format_rupiah(today_total)}</b>"
    )
    
    await update.message.reply_html(
        response,
        reply_markup=get_undo_inline_keyboard(expense['id'])
    )

async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    items, total = get_expenses_today(user_id)
    
    today_str = datetime.now().strftime('%d %B %Y')
    
    if not items:
        msg = f"<b>Laporan Hari Ini ({today_str})</b>\n\nBelum ada pengeluaran yang dicatat hari ini."
        if update.callback_query:
            await update.callback_query.edit_message_text(msg, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
        else:
            await update.message.reply_html(msg, reply_markup=get_main_menu_keyboard())
        return

    lines = [f"<b>Laporan Pengeluaran Hari Ini</b>", f"<i>{today_str}</i>", "━━━━━━━━━━━━━━━━━━━"]
    for idx, it in enumerate(items, 1):
        lines.append(f"{idx}. {it['description']} — <b>{format_rupiah(it['amount'])}</b>")
    lines.append("━━━━━━━━━━━━━━━━━━━")
    lines.append(f"Total Hari Ini: <b>{format_rupiah(total)}</b> ({len(items)} transaksi)")
    
    msg_text = "\n".join(lines)
    if update.callback_query:
        await update.callback_query.edit_message_text(msg_text, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
    else:
        await update.message.reply_html(msg_text, reply_markup=get_report_navigation_keyboard())

async def weekly_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    summary = get_summary_period(user_id, days=7)
    
    if summary['grand_total'] == 0:
        msg = "<b>Laporan Mingguan (7 Hari Terakhir)</b>\n\nBelum ada transaksi pengeluaran dalam 7 hari terakhir."
        if update.callback_query:
            await update.callback_query.edit_message_text(msg, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
        else:
            await update.message.reply_html(msg, reply_markup=get_main_menu_keyboard())
        return

    lines = [
        "<b>Laporan Mingguan (7 Hari Terakhir)</b>",
        f"Total Transaksi: <b>{summary['total_tx']}</b>",
        f"Grand Total: <b>{format_rupiah(summary['grand_total'])}</b>",
        "━━━━━━━━━━━━━━━━━━━",
        "<b>Rincian Kategori:</b>"
    ]
    
    for cat in summary['categories']:
        bar = make_progress_bar(cat['percentage'])
        lines.append(
            f"\n• <b>{cat['category']}</b>\n"
            f"  └ {format_rupiah(cat['total_amount'])} ({cat['percentage']:.1f}%)\n"
            f"  └ [{bar}]"
        )
    
    lines.append("\n━━━━━━━━━━━━━━━━━━━")
    msg_text = "\n".join(lines)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg_text, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
    else:
        await update.message.reply_html(msg_text, reply_markup=get_report_navigation_keyboard())

async def monthly_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    summary = get_summary_month(user_id)
    
    if summary['grand_total'] == 0:
        msg = f"<b>Laporan Bulanan ({summary['month_name']} {summary['year']})</b>\n\nBelum ada transaksi pengeluaran bulan ini."
        if update.callback_query:
            await update.callback_query.edit_message_text(msg, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
        else:
            await update.message.reply_html(msg, reply_markup=get_main_menu_keyboard())
        return

    lines = [
        f"<b>Laporan Bulanan: {summary['month_name']} {summary['year']}</b>",
        f"Total Transaksi: <b>{summary['total_tx']}</b>",
        f"Grand Total: <b>{format_rupiah(summary['grand_total'])}</b>",
        "━━━━━━━━━━━━━━━━━━━",
        "<b>Rincian Kategori:</b>"
    ]
    
    for cat in summary['categories']:
        bar = make_progress_bar(cat['percentage'])
        lines.append(
            f"\n• <b>{cat['category']}</b>\n"
            f"  └ {format_rupiah(cat['total_amount'])} ({cat['percentage']:.1f}%)\n"
            f"  └ [{bar}]"
        )
        
    lines.append("\n━━━━━━━━━━━━━━━━━━━")
    msg_text = "\n".join(lines)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg_text, parse_mode="HTML", reply_markup=get_report_navigation_keyboard())
    else:
        await update.message.reply_html(msg_text, reply_markup=get_report_navigation_keyboard())

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    items = get_recent_expenses(user_id, limit=10)
    
    if not items:
        await update.message.reply_html("<b>Riwayat Transaksi</b>\n\nBelum ada riwayat pengeluaran yang tercatat.")
        return

    lines = ["<b>10 Pengeluaran Terakhir</b>", "━━━━━━━━━━━━━━━━━━━"]
    for it in items:
        dt_obj = datetime.strptime(it['created_at'], '%Y-%m-%d %H:%M:%S')
        dt_str = dt_obj.strftime('%d/%m %H:%M')
        lines.append(f"• [{dt_str}] <b>{it['description']}</b>: {format_rupiah(it['amount'])}")
    lines.append("━━━━━━━━━━━━━━━━━━━")
    lines.append("<i>Ketik /batal untuk membatalkan pengeluaran terakhir.</i>")
    
    await update.message.reply_html("\n".join(lines), reply_markup=get_main_menu_keyboard())

async def undo_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    deleted = delete_last_expense(user_id)
    
    if not deleted:
        await update.message.reply_html("Tidak ada transaksi terakhir yang bisa dibatalkan.")
        return
        
    _, today_total = get_expenses_today(user_id)
    await update.message.reply_html(
        f"<b>Transaksi Dibatalkan:</b>\n"
        f"• {deleted['description']} ({format_rupiah(deleted['amount'])})\n\n"
        f"Total pengeluaran hari ini sekarang: <b>{format_rupiah(today_total)}</b>",
        reply_markup=get_main_menu_keyboard()
    )

async def export_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    records = get_all_expenses_for_export(user_id)
    
    if not records:
        await update.message.reply_html("Belum ada data pengeluaran untuk diekspor.")
        return

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Tanggal & Waktu', 'Kategori', 'Deskripsi', 'Nominal (Rp)'])
    for r in records:
        writer.writerow([r['id'], r['created_at'], r['category'], r['description'], r['amount']])
        
    csv_bytes = output.getvalue().encode('utf-8-sig') # with BOM for Excel compatibility
    doc = io.BytesIO(csv_bytes)
    doc.name = f"pengeluaran_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    await update.message.reply_document(
        document=doc,
        caption=f"Berikut file ekspor <b>{len(records)} data pengeluaran</b> Anda.",
        parse_mode="HTML"
    )

async def callback_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = update.effective_user.id

    if data.startswith("undo_"):
        expense_id = int(data.split("_")[1])
        success = delete_expense_by_id(expense_id, user_id)
        if success:
            _, today_total = get_expenses_today(user_id)
            await query.edit_message_text(
                f"<b>Transaksi berhasil dibatalkan.</b>\n\n"
                f"Total pengeluaran hari ini: <b>{format_rupiah(today_total)}</b>",
                parse_mode="HTML"
            )
        else:
            await query.edit_message_text("Transaksi ini sudah dibatalkan atau tidak ditemukan.")
            
    elif data == "report_today":
        await today_command(update, context)
    elif data == "report_weekly":
        await weekly_command(update, context)
    elif data == "report_monthly":
        await monthly_command(update, context)

def main():
    if not TOKEN or TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("="*60)
        print("PERINGATAN: TELEGRAM_BOT_TOKEN belum diatur di file .env!")
        print("Silakan isi file .env dengan token dari @BotFather.")
        print("="*60)
        
    init_db()
    app = ApplicationBuilder().token(TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("menu", start_command))
    app.add_handler(CommandHandler("hariini", today_command))
    app.add_handler(CommandHandler("mingguan", weekly_command))
    app.add_handler(CommandHandler("bulanan", monthly_command))
    app.add_handler(CommandHandler("riwayat", history_command))
    app.add_handler(CommandHandler("batal", undo_command))
    app.add_handler(CommandHandler("undo", undo_command))
    app.add_handler(CommandHandler("export", export_command))

    app.add_handler(CallbackQueryHandler(callback_query_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_expense_text))

    print("Bot Telegram Expense Tracker sedang berjalan...")
    app.run_polling()

if __name__ == '__main__':
    main()
