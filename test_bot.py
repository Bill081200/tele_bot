import unittest
from parser import parse_expense_text, parse_amount, format_rupiah
from database import init_db, add_expense, delete_last_expense, get_expenses_today, get_summary_period, get_summary_month, get_all_expenses_for_export

class TestExpenseParser(unittest.TestCase):
    def test_amount_parsing(self):
        self.assertEqual(parse_amount('25k'), 25000)
        self.assertEqual(parse_amount('25.000'), 25000)
        self.assertEqual(parse_amount('25000'), 25000)
        self.assertEqual(parse_amount('50rb'), 50000)
        self.assertEqual(parse_amount('50ribu'), 50000)
        self.assertEqual(parse_amount('1.5jt'), 1500000)
        self.assertEqual(parse_amount('2juta'), 2000000)
        self.assertEqual(parse_amount('12,5k'), 12500)

    def test_expense_text_parsing(self):
        # Format: Item Amount
        res1 = parse_expense_text('kopi 25k')
        self.assertIsNotNone(res1)
        self.assertEqual(res1['description'], 'Kopi')
        self.assertEqual(res1['amount'], 25000)
        self.assertEqual(res1['category'], 'Makanan & Minuman')

        # Format: Item with spaces and dotted amount
        res2 = parse_expense_text('makan siang 35.000')
        self.assertIsNotNone(res2)
        self.assertEqual(res2['description'], 'Makan siang')
        self.assertEqual(res2['amount'], 35000)
        self.assertEqual(res2['category'], 'Makanan & Minuman')

        # Format: Amount Item
        res3 = parse_expense_text('50rb bensin pertalite')
        self.assertIsNotNone(res3)
        self.assertEqual(res3['description'], 'Bensin pertalite')
        self.assertEqual(res3['amount'], 50000)
        self.assertEqual(res3['category'], 'Transportasi')

        # Format: Large amount
        res4 = parse_expense_text('sewa kos 1.5jt')
        self.assertIsNotNone(res4)
        self.assertEqual(res4['description'], 'Sewa kos')
        self.assertEqual(res4['amount'], 1500000)
        self.assertEqual(res4['category'], 'Tagihan & Utilitas')

        # Format: Entertainment & Subs
        res5 = parse_expense_text('netflix 186k')
        self.assertIsNotNone(res5)
        self.assertEqual(res5['description'], 'Netflix')
        self.assertEqual(res5['amount'], 186000)
        self.assertEqual(res5['category'], 'Hiburan & Langganan')

        # Format: Shopping
        res6 = parse_expense_text('beli baju shopee 120k')
        self.assertIsNotNone(res6)
        self.assertEqual(res6['description'], 'Beli baju shopee')
        self.assertEqual(res6['amount'], 120000)
        self.assertEqual(res6['category'], 'Belanja & Kebutuhan')

    def test_format_rupiah(self):
        self.assertEqual(format_rupiah(25000), 'Rp 25.000')
        self.assertEqual(format_rupiah(1500000), 'Rp 1.500.000')

class TestDatabaseOperations(unittest.TestCase):
    def setUp(self):
        init_db()
        self.test_user = 999999

    def test_crud_expense(self):
        exp = add_expense(self.test_user, 25000, "Kopi Test", "Makanan & Minuman")
        self.assertIsNotNone(exp['id'])
        
        items, total = get_expenses_today(self.test_user)
        self.assertGreaterEqual(len(items), 1)
        self.assertGreaterEqual(total, 25000)
        
        summary_w = get_summary_period(self.test_user, days=7)
        self.assertGreaterEqual(summary_w['grand_total'], 25000)
        
        summary_m = get_summary_month(self.test_user)
        self.assertGreaterEqual(summary_m['grand_total'], 25000)

        export_data = get_all_expenses_for_export(self.test_user)
        self.assertGreaterEqual(len(export_data), 1)
        
        deleted = delete_last_expense(self.test_user)
        self.assertIsNotNone(deleted)
        self.assertEqual(deleted['description'], "Kopi Test")

if __name__ == '__main__':
    unittest.main()
