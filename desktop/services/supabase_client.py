import os

from dotenv import load_dotenv

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
MOCK_MODE = not SUPABASE_URL or not SUPABASE_ANON_KEY or "SEU_PROJETO" in SUPABASE_URL or "sua_anon_key" in SUPABASE_ANON_KEY
supabase = None
if not MOCK_MODE:
    from supabase import create_client

    supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
