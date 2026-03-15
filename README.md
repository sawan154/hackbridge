# 🌉 HackBridge v3.0 — Full Stack

> Gemini AI scoring · ElevenLabs voice · Supabase database · Solana NFT proof

---

## ⚡ Quick Start

### Step 1 — Add your Supabase anon key (1 min)
1. [supabase.com](https://supabase.com) → your project → **Settings → API**
2. Copy the **`anon` `public`** key (starts with `eyJ...`)
3. Open `backend/main.py` line 23 — replace:
   ```
   PASTE_YOUR_SUPABASE_ANON_KEY_HERE
   ```
   with your actual key

### Step 2 — Run the database schema (1 min)
1. Supabase → **SQL Editor**
2. Paste entire `backend/supabase_schema.sql` → click **Run**

### Step 3 — Start the backend
**Mac/Linux:** `cd backend && bash start.sh`
**Windows:** double-click `backend/start.bat`

Wait for: `✅ Ready — http://localhost:8000`

### Step 4 — Open the frontend
Open `frontend/index.html` in Chrome (must be Chrome for Phantom)

### Step 5 — Connect Phantom wallet
Click **◎ Connect Wallet** in the nav → approve in Phantom
(Phantom auto-airdrops devnet SOL so no real money needed)

---

## 🎯 All 4 integrations

| Challenge | Feature | How to demo |
|-----------|---------|-------------|
| 🤖 **Gemini API** | AI scores GitHub repos, writes investor pitch | Submit any public GitHub repo |
| 🎤 **ElevenLabs** | Voice pitch on every project card | Click "Listen to AI Voice Pitch" in modal |
| 💾 **Supabase** | Real DB — submissions save, leaderboard is live | Submit → go to Explore, see your project |
| ⛓️ **Solana** | Mint project as NFT on devnet | Open project modal → "Mint as Solana NFT" |

---

## 📁 Structure

```
hackbridge/
├── backend/
│   ├── main.py                ← FastAPI: Gemini + ElevenLabs + Supabase + Solana routes
│   ├── solana_nft.py          ← Solana devnet helpers: airdrop, metadata, confirm TX
│   ├── supabase_schema.sql    ← Run ONCE in Supabase SQL Editor
│   ├── requirements.txt
│   ├── start.sh               ← Mac/Linux
│   └── start.bat              ← Windows
├── frontend/
│   └── index.html             ← Full site: wallet connect, mint UI, voice player, live leaderboard
└── README.md
```

---

## ⛓️ Solana demo flow (for judges)

1. Install Phantom from [phantom.app](https://phantom.app) (Chrome extension)
2. Open Phantom → switch to **Devnet** (Settings → Developer Settings → Change Network → Devnet)
3. Click **◎ Connect Wallet** in HackBridge nav
4. Submit a project → get AI scored
5. Open the project modal → click **⛓️ Mint as Solana NFT**
6. Backend auto-airdrops devnet SOL if needed
7. Phantom pops up → click **Approve**
8. Transaction confirms → **View on Solana Explorer** link appears
9. Project card now shows **⛓️ NFT** verified badge

---

## 🌐 Deploy on Vultr
```bash
sudo apt update && sudo apt install python3-pip -y
cd backend && pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```
Then change in `frontend/index.html`:
```js
const API_BASE = "http://YOUR_VULTR_IP:8000";
```

---

## 🔧 Troubleshooting

| Problem | Fix |
|---------|-----|
| `fetch failed` | Backend not running — `bash start.sh` |
| `Supabase 401` | Anon key missing in `main.py` line 23 |
| `Supabase 42501` | Run `supabase_schema.sql` in SQL Editor |
| Phantom not found | Install from phantom.app (Chrome only) |
| Mint fails | Make sure Phantom is on **Devnet** not Mainnet |
| Voice not playing | ElevenLabs quota hit — falls back to browser speech |


> Connects hackathon winners with investors — powered by Gemini AI, ElevenLabs voice, and Supabase.

---

## ⚡ Quick Start

### Step 1 — Get your Supabase anon key (1 minute)

1. Go to [supabase.com](https://supabase.com) → open your project
2. Click **Settings** (gear icon, bottom left) → **API**
3. Under **Project API Keys**, copy the **`anon` `public`** key (the long one starting with `eyJ...`)
4. Open `backend/main.py` and replace this line:
   ```python
   SUPABASE_ANON_KEY = "PASTE_YOUR_SUPABASE_ANON_KEY_HERE"
   ```
   with:
   ```python
   SUPABASE_ANON_KEY = "eyJ...your actual key..."
   ```

---

### Step 2 — Set up the database (1 minute)

1. In Supabase → click **SQL Editor** in the left sidebar
2. Paste the entire contents of `backend/supabase_schema.sql`
3. Click **Run** — you'll see "Success. No rows returned"

---

### Step 3 — Start the backend

**Mac / Linux:**
```bash
cd backend
bash start.sh
```

**Windows:**
```
cd backend
double-click start.bat
```

Wait for: `✅ Ready — http://localhost:8000`

---

### Step 4 — Open the frontend

Open `frontend/index.html` in your browser. Done!

---

## 🎯 What's integrated

| Feature | Technology | What it does |
|---------|-----------|--------------|
| 🤖 AI Scoring | Gemini 1.5 Flash | Reads GitHub repo, scores 4 dimensions, writes investor pitch |
| 🎤 Voice Pitch | ElevenLabs | Converts AI summary to natural voice audio |
| 💾 Database | Supabase Postgres | Saves all submissions, live leaderboard |
| 📦 File Storage | Supabase Storage | Stores ElevenLabs audio files |
| 🔒 Auth | Supabase ready | Login/Signup modal already wired |

---

## 📁 Structure

```
hackbridge/
├── backend/
│   ├── main.py                ← All keys baked in (add Supabase key here)
│   ├── supabase_schema.sql    ← Run ONCE in Supabase SQL Editor
│   ├── requirements.txt
│   ├── start.sh               ← Mac/Linux starter
│   └── start.bat              ← Windows starter
├── frontend/
│   └── index.html             ← Full website, just open in browser
└── README.md
```

---

## 🌐 Deploy to Vultr (wins the Vultr challenge!)

```bash
# On your Vultr Ubuntu server
sudo apt update && sudo apt install python3-pip -y
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Then in `frontend/index.html` change:
```js
const API_BASE = "http://YOUR_VULTR_SERVER_IP:8000";
```

---

## 🔧 Troubleshooting

| Problem | Fix |
|---------|-----|
| `fetch failed` or `CORS error` | Backend not running — do `bash start.sh` |
| `Supabase save failed 401` | Anon key not set in `main.py` — see Step 1 |
| `Supabase save failed 42501` | Schema not run — see Step 2 |
| `Repo not found` | GitHub repo must be **public** |
| Voice not playing | ElevenLabs quota exceeded — falls back to browser speech |
| `pip: command not found` | Use `pip3` instead of `pip` |


> Connects hackathon winners with investors — powered by Gemini AI, ElevenLabs voice, and Supabase.

---

## ⚡ Quick Start (2 steps)

### Step 1 — Run the Supabase schema ONCE

1. Go to https://supabase.com → open your project
2. Click **SQL Editor** in the left sidebar
3. Paste the entire contents of `backend/supabase_schema.sql`
4. Click **Run**

Done — your database and storage bucket are ready.

---

### Step 2 — Start the backend

**Mac / Linux:**
```bash
cd backend
bash start.sh
```

**Windows:**
```
cd backend
start.bat (double click)
```

Wait for: `✅ Ready — http://localhost:8000`

---

### Step 3 — Open the frontend

Open `frontend/index.html` in your browser. No server needed for frontend.

---

## 🎯 What's integrated

| Feature | Technology | What it does |
|---------|-----------|--------------|
| AI Scoring | Gemini 1.5 Flash | Reads GitHub repo → scores Innovation, Technical, Market, Execution |
| Voice Pitch | ElevenLabs | Generates a spoken investor pitch from the AI summary |
| Database | Supabase Postgres | Saves all submissions, loads live leaderboard |
| File Storage | Supabase Storage | Stores generated audio files |
| Auth | Supabase (ready) | Login/Signup already wired up |

---

## 📁 Structure

```
hackbridge/
├── backend/
│   ├── main.py                ← FastAPI: Gemini + ElevenLabs + Supabase
│   ├── supabase_schema.sql    ← Run this ONCE in Supabase SQL Editor
│   ├── requirements.txt
│   ├── start.sh               ← Mac/Linux
│   └── start.bat              ← Windows
├── frontend/
│   └── index.html             ← Full website, open in browser
└── README.md
```

---

## 🌐 Deploy to Vultr (wins Vultr challenge!)

```bash
# SSH into your Vultr Ubuntu server
sudo apt update && sudo apt install python3-pip -y
cd backend && pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Then in `frontend/index.html` change line:
```js
const API_BASE = "http://YOUR_VULTR_IP:8000";
```

---

## 🔧 Troubleshooting

| Problem | Fix |
|---------|-----|
| `CORS error` or `fetch failed` | Backend not running — do `bash start.sh` |
| `Supabase save failed` | Run `supabase_schema.sql` in SQL Editor first |
| `Repo not found` | GitHub repo must be **public** |
| Voice not playing | ElevenLabs key has no credits — uses browser TTS as fallback |
| Backend crashes on start | Run `pip install -r requirements.txt` manually |
