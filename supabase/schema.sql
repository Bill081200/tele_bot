-- Tabel Pengeluaran (Expenses)
CREATE TABLE IF NOT EXISTS public.expenses (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    amount BIGINT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index untuk mempercepat query per user dan waktu
CREATE INDEX IF NOT EXISTS idx_expenses_user ON public.expenses(user_id, created_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE public.expenses ENABLE ROW LEVEL SECURITY;

-- Kebijakan akses service_role & authenticated/anon
CREATE POLICY "Allow all operations for service role" 
ON public.expenses 
FOR ALL 
TO service_role 
USING (true) 
WITH CHECK (true);
