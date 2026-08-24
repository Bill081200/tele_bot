import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const BOT_TOKEN = Deno.env.get("TELEGRAM_BOT_TOKEN") || "8879729158:AAGF0nrFqmTKcxYY-nEHFGq-31r5Nr3KUoQ";
const SUPABASE_URL = Deno.env.get("SUPABASE_URL") || "";
const SUPABASE_SERVICE_ROLE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";

const supabase = createClient(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY);

const CATEGORY_KEYWORDS: Record<string, string[]> = {
  "Makanan & Minuman": [
    "kopi", "coffee", "makan", "minum", "lunch", "dinner", "sarapan", "nasi", "ayam", "mie",
    "bakso", "sate", "snack", "jajan", "boba", "tea", "teh", "roti", "cafe", "kafe",
    "gofood", "grabfood", "shopeefood", "es ", "jus", "martabak", "gorengan", "soto", "pecel"
  ],
  "Transportasi": [
    "bensin", "pertalite", "pertamax", "solar", "parkir", "tol", "gojek", "grab", "maxim",
    "ojol", "goride", "gocar", "taksi", "kereta", "krl", "mrt", "lrt", "bus", "angkot",
    "servis", "service", "tambal", "cuci motor", "cuci mobil", "oli", "helm"
  ],
  "Belanja & Kebutuhan": [
    "belanja", "supermarket", "indomaret", "alfamart", "pasar", "shopee", "tokopedia",
    "tiktok shop", "lazada", "baju", "celana", "sepatu", "sabun", "shampo", "odol",
    "skincare", "deterjen", "tisu", "minyak goreng", "beras", "galon", "gas lpg"
  ],
  "Tagihan & Utilitas": [
    "listrik", "pln", "token", "air", "pdam", "wifi", "indihome", "biznet", "firstmedia",
    "pulsa", "kuota", "paket data", "bpjs", "asuransi", "sewa", "kos", "kost", "kontrakan",
    "iuran", "cicilan", "kartu kredit", "pajak"
  ],
  "Hiburan & Langganan": [
    "netflix", "spotify", "youtube", "disney", "game", "steam", "playstation", "topup",
    "diamond", "bioskop", "cinema", "nonton", "karaoke", "buku", "novel", "liburan",
    "hotel", "tiket pesawat"
  ],
  "Kesehatan & Perawatan": [
    "obat", "dokter", "apotek", "vitamin", "rs", "rumah sakit", "klinik", "terapi",
    "medis", "masker", "panadol", "paracetamol", "bodrex", "salon", "barbershop", "pangkas"
  ]
};

function detectCategory(desc: string): string {
  const lower = desc.toLowerCase();
  for (const [cat, kws] of Object.entries(CATEGORY_KEYWORDS)) {
    for (const kw of kws) {
      if (lower.includes(kw)) return cat;
    }
  }
  return "Lain-lain";
}

function parseAmount(amountStr: string): number | null {
  const raw = amountStr.toLowerCase().trim().replace(/rp\.?/g, "").trim();
  const multMatch = raw.match(/^([0-9]+(?:[.,][0-9]+)?)\s*(k|rb|ribu|jt|juta|m|mio)$/);
  if (multMatch) {
    const numPart = multMatch[1].replace(",", ".");
    const unit = multMatch[2];
    const val = parseFloat(numPart);
    if (isNaN(val)) return null;
    if (["k", "rb", "ribu"].includes(unit)) return Math.round(val * 1000);
    if (["jt", "juta", "m", "mio"].includes(unit)) return Math.round(val * 1000000);
  }

  const cleanNum = raw.replace(/[.,]/g, "").trim();
  if (/^\d+$/.test(cleanNum)) {
    return parseInt(cleanNum, 10);
  }
  return null;
}

function parseExpenseText(text: string): { description: string; amount: number; category: string } | null {
  const trimmed = text.trim();
  if (!trimmed || trimmed.startsWith("/")) return null;

  const amtPattern = /(?:rp\.?\s*)?([0-9]+(?:[.,][0-9]+)?\s*(?:k|rb|ribu|jt|juta|m|mio)?|[0-9]{1,3}(?:\.[0-9]{3})+(?:[.,][0-9]+)?|[0-9]+)/i;

  // Pattern 1: desc amount
  const endMatch = trimmed.match(new RegExp(`^(.*?)\\s+${amtPattern.source}$`, "i"));
  if (endMatch) {
    const desc = endMatch[1].trim();
    const amt = parseAmount(endMatch[2]);
    if (amt && amt > 0 && desc) {
      const capDesc = desc.charAt(0).toUpperCase() + desc.slice(1);
      return { description: capDesc, amount: amt, category: detectCategory(desc) };
    }
  }

  // Pattern 2: amount desc
  const startMatch = trimmed.match(new RegExp(`^${amtPattern.source}\\s+(.*?)$`, "i"));
  if (startMatch) {
    const amt = parseAmount(startMatch[1]);
    const desc = startMatch[2].trim();
    if (amt && amt > 0 && desc) {
      const capDesc = desc.charAt(0).toUpperCase() + desc.slice(1);
      return { description: capDesc, amount: amt, category: detectCategory(desc) };
    }
  }

  return null;
}

function formatRupiah(amount: number): string {
  return "Rp " + amount.toLocaleString("id-ID");
}

function makeProgressBar(pct: number, length = 10): string {
  const filled = Math.max(0, Math.min(length, Math.round((length * pct) / 100)));
  return "=".repeat(filled) + "-".repeat(length - filled);
}

const MAIN_KEYBOARD = {
  keyboard: [
    [{ text: "Hari Ini" }, { text: "Mingguan" }],
    [{ text: "Bulanan" }, { text: "Riwayat" }],
    [{ text: "Batal Terakhir" }, { text: "Bantuan" }]
  ],
  resize_keyboard: true
};

async function sendTelegramMessage(chatId: number, text: string, extra: Record<string, unknown> = {}) {
  const url = `https://api.telegram.org/bot${BOT_TOKEN}/sendMessage`;
  await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      text: text,
      parse_mode: "HTML",
      ...extra
    })
  });
}

Deno.serve(async (req) => {
  if (req.method !== "POST") {
    return new Response("OK", { status: 200 });
  }

  try {
    const update = await req.json();
    const message = update.message;
    const callbackQuery = update.callback_query;

    if (callbackQuery) {
      const userId = callbackQuery.from.id;
      const chatId = callbackQuery.message.chat.id;
      const data = callbackQuery.data;

      if (data.startsWith("undo_")) {
        const expId = parseInt(data.split("_")[1], 10);
        await supabase.from("expenses").delete().match({ id: expId, user_id: userId });
        await sendTelegramMessage(chatId, "<b>Transaksi berhasil dibatalkan.</b>");
      }
      return new Response("OK", { status: 200 });
    }

    if (!message || !message.text) {
      return new Response("OK", { status: 200 });
    }

    const chatId = message.chat.id;
    const userId = message.from.id;
    const userName = message.from.first_name || "Teman";
    const text = message.text.trim();

    // 1. /start & /menu
    if (text === "/start" || text === "/menu") {
      const welcome = `Halo, <b>${userName}</b>! Selamat datang di <b>Expense Tracker Bot</b>.\n\n` +
        "<b>Cara Mencatat Pengeluaran:</b>\n" +
        "Cukup ketik pengeluaranmu seperti biasa, contoh:\n" +
        "• <code>kopi 25k</code>\n" +
        "• <code>makan siang 35.000</code>\n" +
        "• <code>bensin 50rb</code>\n" +
        "• <code>sewa kos 1.5jt</code>\n\n" +
        "<b>Fitur & Laporan:</b>\n" +
        "Gunakan tombol menu di bawah atau perintah:\n" +
        "• /hariini - Pengeluaran hari ini\n" +
        "• /mingguan - Rekap 7 hari terakhir\n" +
        "• /bulanan - Rekap bulan berjalan\n" +
        "• /riwayat - 10 transaksi terakhir\n" +
        "• /batal - Batalkan transaksi terakhir\n\n" +
        "<i>Coba sekarang: ketik misalnya <code>kopi 25k</code>!</i>";
      await sendTelegramMessage(chatId, welcome, { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 2. /help & Bantuan
    if (text === "/help" || text === "Bantuan") {
      const help = "<b>Panduan Penggunaan Expense Tracker Bot</b>\n\n" +
        "<b>1. Format Pencatatan:</b>\n" +
        "• <code>[nama item] [nominal]</code> -> contoh: <code>bakso 20k</code>\n" +
        "• <code>[nominal] [nama item]</code> -> contoh: <code>20rb bakso</code>\n\n" +
        "<b>2. Satuan yang Didukung:</b>\n" +
        "• <code>k</code> / <code>rb</code> / <code>ribu</code> -> Ribuan (25k = 25.000)\n" +
        "• <code>jt</code> / <code>juta</code> -> Jutaan (1.5jt = 1.500.000)\n\n" +
        "<b>3. Kategori Otomatis:</b>\n" +
        "Makanan & Minuman, Transportasi, Belanja, Tagihan, Hiburan, Kesehatan, dll.";
      await sendTelegramMessage(chatId, help, { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 3. /hariini & Hari Ini
    if (text === "/hariini" || text === "Hari Ini") {
      const todayStart = new Date();
      todayStart.setHours(0, 0, 0, 0);

      const { data: expenses } = await supabase
        .from("expenses")
        .select("*")
        .eq("user_id", userId)
        .gte("created_at", todayStart.toISOString())
        .order("id", { ascending: false });

      if (!expenses || expenses.length === 0) {
        await sendTelegramMessage(chatId, "<b>Laporan Hari Ini</b>\n\nBelum ada pengeluaran yang dicatat hari ini.", { reply_markup: MAIN_KEYBOARD });
        return new Response("OK", { status: 200 });
      }

      const total = expenses.reduce((acc, cur) => acc + Number(cur.amount), 0);
      const lines = ["<b>Laporan Pengeluaran Hari Ini</b>", "━━━━━━━━━━━━━━━━━━━"];
      expenses.forEach((item, idx) => {
        lines.push(`${idx + 1}. ${item.description} — <b>${formatRupiah(item.amount)}</b>`);
      });
      lines.push("━━━━━━━━━━━━━━━━━━━");
      lines.push(`Total Hari Ini: <b>${formatRupiah(total)}</b> (${expenses.length} transaksi)`);

      await sendTelegramMessage(chatId, lines.join("\n"), { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 4. /mingguan & Mingguan
    if (text === "/mingguan" || text === "Mingguan") {
      const weekStart = new Date();
      weekStart.setDate(weekStart.getDate() - 7);
      weekStart.setHours(0, 0, 0, 0);

      const { data: expenses } = await supabase
        .from("expenses")
        .select("*")
        .eq("user_id", userId)
        .gte("created_at", weekStart.toISOString());

      if (!expenses || expenses.length === 0) {
        await sendTelegramMessage(chatId, "<b>Laporan Mingguan (7 Hari Terakhir)</b>\n\nBelum ada transaksi pengeluaran dalam 7 hari terakhir.", { reply_markup: MAIN_KEYBOARD });
        return new Response("OK", { status: 200 });
      }

      const grandTotal = expenses.reduce((acc, cur) => acc + Number(cur.amount), 0);
      const catMap: Record<string, number> = {};
      for (const e of expenses) {
        catMap[e.category] = (catMap[e.category] || 0) + Number(e.amount);
      }

      const lines = [
        "<b>Laporan Mingguan (7 Hari Terakhir)</b>",
        `Total Transaksi: <b>${expenses.length}</b>`,
        `Grand Total: <b>${formatRupiah(grandTotal)}</b>`,
        "━━━━━━━━━━━━━━━━━━━",
        "<b>Rincian Kategori:</b>"
      ];

      for (const [cat, amt] of Object.entries(catMap).sort((a, b) => b[1] - a[1])) {
        const pct = grandTotal > 0 ? (amt / grandTotal) * 100 : 0;
        const bar = makeProgressBar(pct);
        lines.push(`\n• <b>${cat}</b>\n  └ ${formatRupiah(amt)} (${pct.toFixed(1)}%)\n  └ [${bar}]`);
      }

      await sendTelegramMessage(chatId, lines.join("\n"), { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 5. /bulanan & Bulanan
    if (text === "/bulanan" || text === "Bulanan") {
      const now = new Date();
      const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);

      const { data: expenses } = await supabase
        .from("expenses")
        .select("*")
        .eq("user_id", userId)
        .gte("created_at", monthStart.toISOString());

      if (!expenses || expenses.length === 0) {
        await sendTelegramMessage(chatId, "<b>Laporan Bulanan</b>\n\nBelum ada transaksi pengeluaran bulan ini.", { reply_markup: MAIN_KEYBOARD });
        return new Response("OK", { status: 200 });
      }

      const grandTotal = expenses.reduce((acc, cur) => acc + Number(cur.amount), 0);
      const catMap: Record<string, number> = {};
      for (const e of expenses) {
        catMap[e.category] = (catMap[e.category] || 0) + Number(e.amount);
      }

      const monthNames = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"];
      const lines = [
        `<b>Laporan Bulanan: ${monthNames[now.getMonth()]} ${now.getFullYear()}</b>`,
        `Total Transaksi: <b>${expenses.length}</b>`,
        `Grand Total: <b>${formatRupiah(grandTotal)}</b>`,
        "━━━━━━━━━━━━━━━━━━━",
        "<b>Rincian Kategori:</b>"
      ];

      for (const [cat, amt] of Object.entries(catMap).sort((a, b) => b[1] - a[1])) {
        const pct = grandTotal > 0 ? (amt / grandTotal) * 100 : 0;
        const bar = makeProgressBar(pct);
        lines.push(`\n• <b>${cat}</b>\n  └ ${formatRupiah(amt)} (${pct.toFixed(1)}%)\n  └ [${bar}]`);
      }

      await sendTelegramMessage(chatId, lines.join("\n"), { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 6. /riwayat & Riwayat
    if (text === "/riwayat" || text === "Riwayat") {
      const { data: expenses } = await supabase
        .from("expenses")
        .select("*")
        .eq("user_id", userId)
        .order("id", { ascending: false })
        .limit(10);

      if (!expenses || expenses.length === 0) {
        await sendTelegramMessage(chatId, "<b>Riwayat Transaksi</b>\n\nBelum ada riwayat pengeluaran yang tercatat.", { reply_markup: MAIN_KEYBOARD });
        return new Response("OK", { status: 200 });
      }

      const lines = ["<b>10 Pengeluaran Terakhir</b>", "━━━━━━━━━━━━━━━━━━━"];
      expenses.forEach((item) => {
        const dt = new Date(item.created_at);
        const timeStr = `${dt.getDate()}/${dt.getMonth() + 1} ${dt.getHours().toString().padStart(2, '0')}:${dt.getMinutes().toString().padStart(2, '0')}`;
        lines.push(`• [${timeStr}] <b>${item.description}</b>: ${formatRupiah(item.amount)}`);
      });
      lines.push("━━━━━━━━━━━━━━━━━━━");
      lines.push("<i>Ketik /batal untuk membatalkan pengeluaran terakhir.</i>");

      await sendTelegramMessage(chatId, lines.join("\n"), { reply_markup: MAIN_KEYBOARD });
      return new Response("OK", { status: 200 });
    }

    // 7. /batal & Batal Terakhir
    if (text === "/batal" || text === "Batal Terakhir") {
      const { data: latest } = await supabase
        .from("expenses")
        .select("*")
        .eq("user_id", userId)
        .order("id", { ascending: false })
        .limit(1)
        .maybeSingle();

      if (!latest) {
        await sendTelegramMessage(chatId, "Tidak ada transaksi terakhir yang bisa dibatalkan.", { reply_markup: MAIN_KEYBOARD });
        return new Response("OK", { status: 200 });
      }

      await supabase.from("expenses").delete().eq("id", latest.id);
      await sendTelegramMessage(
        chatId,
        `<b>Transaksi Dibatalkan:</b>\n• ${latest.description} (${formatRupiah(latest.amount)})`,
        { reply_markup: MAIN_KEYBOARD }
      );
      return new Response("OK", { status: 200 });
    }

    // 8. Natural Expense Text Parsing
    const parsed = parseExpenseText(text);
    if (!parsed) {
      const reply = "Format belum dikenali.\n\n" +
        "Coba ketik seperti ini:\n" +
        "• <code>kopi 25k</code>\n" +
        "• <code>makan siang 35.000</code>\n" +
        "• <code>bensin 50rb</code>\n" +
        "• <code>sewa kos 1.5jt</code>";
      await sendTelegramMessage(chatId, reply);
      return new Response("OK", { status: 200 });
    }

    // Insert to Supabase DB
    const { data: inserted, error } = await supabase
      .from("expenses")
      .insert({
        user_id: userId,
        amount: parsed.amount,
        description: parsed.description,
        category: parsed.category
      })
      .select()
      .single();

    if (error) {
      await sendTelegramMessage(chatId, "Terjadi kesalahan saat menyimpan data.");
      return new Response("OK", { status: 200 });
    }

    // Get today total
    const todayStart = new Date();
    todayStart.setHours(0, 0, 0, 0);
    const { data: todayItems } = await supabase
      .from("expenses")
      .select("amount")
      .eq("user_id", userId)
      .gte("created_at", todayStart.toISOString());

    const todayTotal = todayItems ? todayItems.reduce((acc, cur) => acc + Number(cur.amount), 0) : parsed.amount;

    const responseMsg = "<b>Tercatat!</b>\n" +
      "━━━━━━━━━━━━━━━━━━━\n" +
      `Item: <b>${inserted.description}</b>\n` +
      `Nominal: <b>${formatRupiah(inserted.amount)}</b>\n` +
      `Kategori: <b>${inserted.category}</b>\n` +
      "━━━━━━━━━━━━━━━━━━━\n" +
      `Total hari ini: <b>${formatRupiah(todayTotal)}</b>`;

    const undoKeyboard = {
      inline_keyboard: [
        [{ text: "Batalkan (Undo)", callback_data: `undo_${inserted.id}` }]
      ]
    };

    await sendTelegramMessage(chatId, responseMsg, { reply_markup: undoKeyboard });
    return new Response("OK", { status: 200 });
  } catch (err) {
    console.error("Error processing update:", err);
    return new Response("Error", { status: 500 });
  }
});
