import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), 'expense_bot.db')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_created ON expenses(user_id, created_at)")
    conn.commit()
    conn.close()

def add_expense(user_id: int, amount: int, description: str, category: str) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute("""
        INSERT INTO expenses (user_id, amount, description, category, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, amount, description, category, now_str))
    expense_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {
        'id': expense_id,
        'user_id': user_id,
        'amount': amount,
        'description': description,
        'category': category,
        'created_at': now_str
    }

def delete_last_expense(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, amount, description, category, created_at 
        FROM expenses 
        WHERE user_id = ? 
        ORDER BY id DESC 
        LIMIT 1
    """, (user_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    last_item = dict(row)
    cursor.execute("DELETE FROM expenses WHERE id = ?", (last_item['id'],))
    conn.commit()
    conn.close()
    return last_item

def delete_expense_by_id(expense_id: int, user_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", (expense_id, user_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def get_expenses_today(user_id: int) -> Tuple[List[Dict[str, Any]], int]:
    conn = get_connection()
    cursor = conn.cursor()
    today_prefix = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("""
        SELECT id, amount, description, category, created_at
        FROM expenses
        WHERE user_id = ? AND created_at >= ?
        ORDER BY id DESC
    """, (user_id, f"{today_prefix} 00:00:00"))
    rows = cursor.fetchall()
    conn.close()
    
    items = [dict(r) for r in rows]
    total = sum(item['amount'] for item in items)
    return items, total

def get_summary_period(user_id: int, days: int = 7) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d 00:00:00')
    
    cursor.execute("""
        SELECT category, SUM(amount) as total_amount, COUNT(*) as count
        FROM expenses
        WHERE user_id = ? AND created_at >= ?
        GROUP BY category
        ORDER BY total_amount DESC
    """, (user_id, start_date))
    cat_rows = cursor.fetchall()
    
    cursor.execute("""
        SELECT COUNT(*) as total_tx, COALESCE(SUM(amount), 0) as grand_total
        FROM expenses
        WHERE user_id = ? AND created_at >= ?
    """, (user_id, start_date))
    overall = cursor.fetchone()
    conn.close()
    
    grand_total = overall['grand_total'] if overall else 0
    total_tx = overall['total_tx'] if overall else 0
    
    categories = []
    for r in cat_rows:
        pct = (r['total_amount'] / grand_total * 100) if grand_total > 0 else 0
        categories.append({
            'category': r['category'],
            'total_amount': r['total_amount'],
            'count': r['count'],
            'percentage': pct
        })
        
    return {
        'grand_total': grand_total,
        'total_tx': total_tx,
        'categories': categories,
        'days': days
    }

def get_summary_month(user_id: int, year: Optional[int] = None, month: Optional[int] = None) -> Dict[str, Any]:
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    
    start_date = f"{year:04d}-{month:02d}-01 00:00:00"
    if month == 12:
        end_date = f"{year+1:04d}-01-01 00:00:00"
    else:
        end_date = f"{year:04d}-{month+1:02d}-01 00:00:00"
        
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT category, SUM(amount) as total_amount, COUNT(*) as count
        FROM expenses
        WHERE user_id = ? AND created_at >= ? AND created_at < ?
        GROUP BY category
        ORDER BY total_amount DESC
    """, (user_id, start_date, end_date))
    cat_rows = cursor.fetchall()
    
    cursor.execute("""
        SELECT COUNT(*) as total_tx, COALESCE(SUM(amount), 0) as grand_total
        FROM expenses
        WHERE user_id = ? AND created_at >= ? AND created_at < ?
    """, (user_id, start_date, end_date))
    overall = cursor.fetchone()
    conn.close()
    
    grand_total = overall['grand_total'] if overall else 0
    total_tx = overall['total_tx'] if overall else 0
    
    categories = []
    for r in cat_rows:
        pct = (r['total_amount'] / grand_total * 100) if grand_total > 0 else 0
        categories.append({
            'category': r['category'],
            'total_amount': r['total_amount'],
            'count': r['count'],
            'percentage': pct
        })
        
    month_names = ['', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 
                   'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
    
    return {
        'month_name': month_names[month],
        'year': year,
        'grand_total': grand_total,
        'total_tx': total_tx,
        'categories': categories
    }

def get_recent_expenses(user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, amount, description, category, created_at
        FROM expenses
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_expenses_for_export(user_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, created_at, category, description, amount
        FROM expenses
        WHERE user_id = ?
        ORDER BY created_at ASC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
