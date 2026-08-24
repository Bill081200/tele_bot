# 🤖 Telegram Expense Tracker Bot

Bot Telegram cerdas untuk mencatat pengeluaran harian secara otomatis cukup dengan mengetik pesan singkat seperti `kopi 25k`, `makan siang 35.000`, `bensin 50rb`, dll.

## ✨ Fitur Utama
- ⚡ **Pencatatan Cepat & Alami**: Mendukung format `kopi 25k`, `25k kopi`, `makan 35.000`, `bensin 50rb`, `kos 1.5jt`.
- 🏷️ **Kategorisasi Otomatis**: Makanan & Minuman, Transportasi, Belanja, Tagihan & Utilitas, Hiburan, Kesehatan, dll.
- 📅 **Laporan Hari Ini**: Rekap transaksi dan total harian.
- 📊 **Laporan Mingguan**: Ringkasan 7 hari terakhir beserta persentase dan progress bar visual.
- 📈 **Laporan Bulanan**: Rekapitulasi bulan berjalan per kategori.
- 🕒 **Riwayat & Undo**: Lihat 10 transaksi terakhir dan batalkan transaksi yang salah input hanya dengan 1 klik.
- 📁 **Export CSV/Excel**: Unduh seluruh riwayat pengeluaran dalam format CSV yang kompatibel dengan Microsoft Excel / Google Sheets.

---

## 🚀 Cara Menjalankan Bot

### 1. Dapatkan Bot Token dari Telegram
1. Buka Telegram dan cari akun **`@BotFather`**.
2. Kirim perintah `/newbot`.
3. Masukkan nama bot (contoh: *Catatan Keuangan Rusdi*).
4. Masukkan username bot berakhiran `bot` (contoh: *rusdi_expense_bot*).
5. Salin token API yang diberikan.

### 2. Persiapan Environment
1. Pastikan Python 3.10+ sudah terinstal di komputer Anda.
2. Buka terminal/PowerShell di folder proyek ini:
   ```bash
   cd C:\Users\rusdi\.gemini\antigravity\scratch\telegram-expense-bot
   ```
3. Pasang dependensi yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```

### 3. Konfigurasi Token
1. Salin file `.env.example` menjadi `.env`:
   ```bash
   copy .env.example .env
   ```
2. Buka file `.env` lalu masukkan bot token Anda:
   ```env
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
   ```

### 4. Jalankan Bot
Jalankan perintah berikut:
```bash
python main.py
```
Buka bot Anda di Telegram dan ketik `/start`! 🎉

---

## 🧪 Menjalankan Unit Test
Untuk memastikan parser dan database berjalan dengan sempurna:
```bash
python test_bot.py
```
