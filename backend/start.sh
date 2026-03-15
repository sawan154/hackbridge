#!/bin/bash
echo "🌉 HackBridge Backend v2.0"
echo "══════════════════════════"
cd "$(dirname "$0")"

# Check if anon key is still placeholder
if grep -q "PASTE_YOUR_SUPABASE_ANON_KEY_HERE" main.py; then
  echo ""
  echo "⚠️  ACTION REQUIRED — Supabase key not set!"
  echo ""
  echo "   1. Go to: https://supabase.com → your project → Settings → API"
  echo "   2. Copy the 'anon public' key (starts with eyJ...)"
  echo "   3. Open backend/main.py and replace:"
  echo "      PASTE_YOUR_SUPABASE_ANON_KEY_HERE"
  echo "      with your actual key"
  echo ""
  echo "   Also run supabase_schema.sql in your Supabase SQL Editor first!"
  echo ""
  read -p "Press Enter to start anyway (Supabase features won't work)..."
fi

echo ""
echo "📦 Installing dependencies..."
pip install -r requirements.txt -q
echo "✅ Ready — http://localhost:8000"
echo "   Press Ctrl+C to stop"
echo ""
uvicorn main:app --reload --host 0.0.0.0 --port 8000
