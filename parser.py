import re
from typing import Optional, Dict, Any

CATEGORY_KEYWORDS = {
    'Makanan & Minuman': [
        'kopi', 'coffee', 'makan', 'minum', 'lunch', 'dinner', 'sarapan', 'nasi', 'ayam', 'mie', 
        'bakso', 'sate', 'snack', 'jajan', 'boba', 'tea', 'teh', 'roti', 'cafe', 'kafe', 
        'gofood', 'grabfood', 'shopeefood', 'es ', 'jus', 'martabak', 'gorengan', 'soto', 'pecel'
    ],
    'Transportasi': [
        'bensin', 'pertalite', 'pertamax', 'solar', 'parkir', 'tol', 'gojek', 'grab', 'maxim', 
        'ojol', 'goride', 'gocar', 'taksi', 'kereta', 'krl', 'mrt', 'lrt', 'bus', 'angkot', 
        'servis', 'service', 'tambal', 'cuci motor', 'cuci mobil', 'oli', 'helm'
    ],
    'Belanja & Kebutuhan': [
        'belanja', 'supermarket', 'indomaret', 'alfamart', 'pasar', 'shopee', 'tokopedia', 
        'tiktok shop', 'lazada', 'baju', 'celana', 'sepatu', 'sabun', 'shampo', 'odol', 
        'skincare', 'deterjen', 'tisu', 'minyak goreng', 'beras', 'galon', 'gas lpg'
    ],
    'Tagihan & Utilitas': [
        'listrik', 'pln', 'token', 'air', 'pdam', 'wifi', 'indihome', 'biznet', 'firstmedia', 
        'pulsa', 'kuota', 'paket data', 'bpjs', 'asuransi', 'sewa', 'kos', 'kost', 'kontrakan', 
        'iuran', 'cicilan', 'kartu kredit', 'pajak'
    ],
    'Hiburan & Langganan': [
        'netflix', 'spotify', 'youtube', 'disney', 'game', 'steam', 'playstation', 'topup', 
        'diamond', 'bioskop', 'cinema', 'nonton', 'karaoke', 'buku', 'novel', 'liburan', 
        'hotel', 'tiket pesawat'
    ],
    'Kesehatan & Perawatan': [
        'obat', 'dokter', 'apotek', 'vitamin', 'rs', 'rumah sakit', 'klinik', 'terapi', 
        'medis', 'masker', 'panadol', 'paracetamol', 'bodrex', 'salon', 'barbershop', 'pangkas'
    ]
}

def detect_category(description: str) -> str:
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', desc_lower) or kw in desc_lower:
                return category
    return 'Lain-lain'

def parse_amount(amount_str: str) -> Optional[int]:
    raw = amount_str.lower().strip().replace('rp', '').replace('rp.', '').strip()
    
    # Check multiplier: k, rb, ribu, jt, juta, m, mio
    multiplier_match = re.match(r'^([0-9]+(?:[.,][0-9]+)?)\s*(k|rb|ribu|jt|juta|m|mio)$', raw)
    if multiplier_match:
        num_part = multiplier_match.group(1).replace(',', '.')
        unit = multiplier_match.group(2)
        try:
            val = float(num_part)
            if unit in ['k', 'rb', 'ribu']:
                return int(val * 1000)
            elif unit in ['jt', 'juta', 'm', 'mio']:
                return int(val * 1000000)
        except ValueError:
            return None

    # Standard clean number like 25.000 or 25000
    clean_num = raw.replace('.', '').replace(',', '').strip()
    if clean_num.isdigit():
        return int(clean_num)
        
    return None

def parse_expense_text(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    if not text or text.startswith('/'):
        return None

    # Amount pattern matching: 25k, 50rb, 1.5jt, 25.000, 25000, Rp25.000, etc.
    amount_pattern = r'(?:rp\.?\s*)?([0-9]+(?:[.,][0-9]+)?\s*(?:k|rb|ribu|jt|juta|m|mio)?|[0-9]{1,3}(?:\.[0-9]{3})+(?:[.,][0-9]+)?|[0-9]+)'

    # Pattern 1: Amount at end (e.g. "kopi 25k", "makan siang 35.000")
    match_end = re.search(r'^(.*?)\s+' + amount_pattern + r'$', text, re.IGNORECASE)
    if match_end:
        desc = match_end.group(1).strip()
        amt_str = match_end.group(2).strip()
        amt = parse_amount(amt_str)
        if amt and amt > 0 and desc:
            return {
                'description': desc.capitalize(),
                'amount': amt,
                'category': detect_category(desc)
            }

    # Pattern 2: Amount at start (e.g. "25k kopi susu", "50.000 bensin")
    match_start = re.search(r'^' + amount_pattern + r'\s+(.*?)$', text, re.IGNORECASE)
    if match_start:
        amt_str = match_start.group(1).strip()
        desc = match_start.group(2).strip()
        amt = parse_amount(amt_str)
        if amt and amt > 0 and desc:
            return {
                'description': desc.capitalize(),
                'amount': amt,
                'category': detect_category(desc)
            }

    return None

def format_rupiah(amount: int) -> str:
    formatted = f"{amount:,}".replace(',', '.')
    return f"Rp {formatted}"
