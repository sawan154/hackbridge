@echo off
echo 🌉 HackBridge Backend v2.0
echo ══════════════════════════

findstr /C:"PASTE_YOUR_SUPABASE_ANON_KEY_HERE" main.py >nul
if %errorlevel%==0 (
  echo.
  echo ⚠️  ACTION REQUIRED - Supabase key not set!
  echo.
  echo    1. Go to: https://supabase.com - your project - Settings - API
  echo    2. Copy the 'anon public' key ^(starts with eyJ...^)
  echo    3. Open backend/main.py and replace:
  echo       PASTE_YOUR_SUPABASE_ANON_KEY_HERE
  echo       with your actual key
  echo.
  echo    Also run supabase_schema.sql in Supabase SQL Editor first!
  echo.
  pause
)

echo.
echo Installing dependencies...
pip install -r requirements.txt -q
echo Ready at http://localhost:8000
echo Press Ctrl+C to stop
echo.
uvicorn main:app --reload --host 0.0.0.0 --port 8000
pause
