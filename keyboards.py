from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton

def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    keyboard = [
        ['Hari Ini', 'Mingguan'],
        ['Bulanan', 'Riwayat'],
        ['Batal Terakhir', 'Bantuan']
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_undo_inline_keyboard(expense_id: int) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Batalkan (Undo)", callback_data=f"undo_{expense_id}"),
            InlineKeyboardButton("Cek Hari Ini", callback_data="report_today")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_report_navigation_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Hari Ini", callback_data="report_today"),
            InlineKeyboardButton("7 Hari", callback_data="report_weekly"),
            InlineKeyboardButton("Bulan Ini", callback_data="report_monthly")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)
