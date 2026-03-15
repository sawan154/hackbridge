from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import httpx, os, json, re, uuid
from datetime import datetime
from google import genai
from solana_nft import prepare_mint, confirm_transaction, get_balance, get_devnet_airdrop

app = FastAPI(title="HackBridge API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ════════════════════════════
#  KEYS — all baked in
# ════════════════════════════
GEMINI_API_KEY    = "YOUR_GEMINI_API_KEY"
SUPABASE_URL      = "YOUR_SUPABASE_URL"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_ANON_KEY"
ELEVENLABS_KEY    = "YOUR_ELEVENLABS_KEY"
ELEVENLABS_VOICE  = "21m00Tcm4TlvDq8ikWAM"
GITHUB_TOKEN      = "YOUR_GITHUB_TOKEN"
client = genai.Client(api_key=GEMINI_API_KEY)

SUPABASE_HEADERS = {
    "apikey": SUPABASE_ANON_KEY,
    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}


# ════════════════════════════
#  MODELS
# ════════════════════════════
class SubmitRequest(BaseModel):
    project_name: str
    domain:       str
    hackathon:    str
    description:  str
    github_url:   str
    demo_url:     str
    live_url:     Optional[str] = None
    devpost_url:  Optional[str] = None
    team_name:    str
    team_email:   str
    linkedin_url: Optional[str] = None
    funding_ask:  Optional[str] = None
    tech_stack:   Optional[list[str]] = []

class VoiceRequest(BaseModel):
    project_id: str
    summary:    str

class ScoreResponse(BaseModel):
    project_id:     str
    scores:         dict
    overall:        int
    summary:        str
    tech_stack:     list[str]
    readme_quality: int
    suggestions:    list[str]
    hackathon_apis: list[str]
    audio_url:      Optional[str] = None


# ════════════════════════════
#  GITHUB HELPERS
# ════════════════════════════
def parse_github_url(url: str):
    url = url.rstrip("/")
    match = re.search(r"github\.com[/:]([^/]+)/([^/\s]+)", url)
    if not match:
        raise HTTPException(400, "Invalid GitHub URL — use https://github.com/owner/repo")
    return match.group(1), match.group(2).replace(".git", "")

async def fetch_github_data(owner: str, repo: str) -> dict:
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"https://api.github.com/repos/{owner}/{repo}", headers=headers)
        if r.status_code == 404:
            raise HTTPException(404, "Repo not found — make sure it's public.")
        if r.status_code != 200:
            raise HTTPException(502, f"GitHub API error {r.status_code}")
        d = r.json()
        readme = ""
        rr = await c.get(
            f"https://api.github.com/repos/{owner}/{repo}/readme",
            headers={**headers, "Accept": "application/vnd.github.v3.raw"}
        )
        if rr.status_code == 200:
            readme = rr.text[:6000]
        lr = await c.get(f"https://api.github.com/repos/{owner}/{repo}/languages", headers=headers)
        languages = list(lr.json().keys()) if lr.status_code == 200 else []
        cr = await c.get(f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=30", headers=headers)
        commits = len(cr.json()) if cr.status_code == 200 else 0
    return {
        "description": d.get("description", ""),
        "stars":       d.get("stargazers_count", 0),
        "size_kb":     d.get("size", 0),
        "languages":   languages,
        "commits":     commits,
        "readme":      readme,
    }

def detect_apis(readme: str) -> list[str]:
    t = readme.lower()
    found = []
    if any(x in t for x in ["gemini", "generativeai", "genai"]):   found.append("Gemini API")
    if any(x in t for x in ["elevenlabs", "eleven labs"]):          found.append("ElevenLabs")
    if any(x in t for x in ["solana", "@solana/web3", "anchor"]):  found.append("Solana")
    if "vultr"     in t:                                             found.append("Vultr")
    if "snowflake" in t:                                             found.append("Snowflake")
    return found


# ════════════════════════════
#  GEMINI SCORING
# ════════════════════════════
def build_prompt(g: dict, req: SubmitRequest) -> str:
    return f"""
You are an expert hackathon judge and startup investor evaluating a project for HackBridge.

PROJECT:
- Name: {req.project_name}
- Domain: {req.domain}
- Hackathon: {req.hackathon}
- Builder description: {req.description}
- GitHub: {req.github_url}

GITHUB DATA:
- Languages: {', '.join(g['languages']) or 'Not detected'}
- Size: {g['size_kb']} KB | Stars: {g['stars']} | Recent commits: {g['commits']}

README:
{g['readme'] or 'No README found.'}

Reply ONLY with valid JSON (no markdown, no backticks, no extra text):

{{
  "scores": {{
    "Innovation": <0-100>,
    "Technical":  <0-100>,
    "Market":     <0-100>,
    "Execution":  <0-100>
  }},
  "overall":        <weighted integer average>,
  "readme_quality": <0-100>,
  "summary":        "<2-3 sentence investor pitch: problem, solution, why it matters. Be specific and compelling.>",
  "tech_stack":     [<up to 8 detected technologies as strings>],
  "suggestions":    ["<improvement 1>", "<improvement 2>", "<improvement 3>"]
}}

Scoring rules:
- Be honest. Most hackathon projects score 50-75. Only exceptional ones score 85+.
- No README = heavy Execution penalty.
- Innovation rewards genuinely novel ideas, not just "uses AI".
- Technical reflects actual complexity from languages, commit count, and README.
- Market rewards clearly articulated problem with real target users.
"""

async def call_gemini(req: SubmitRequest, g: dict) -> dict:
    prompt = build_prompt(g, req)
    try:
        response = await client.aio.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        raw = response.text.strip()
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(500, f"Gemini returned invalid JSON: {e}")
    except Exception as e:
        err = str(e)
        if "429" in err or "RESOURCE_EXHAUSTED" in err or "quota" in err.lower():
            print(f"Gemini quota hit — using fallback scoring")
            return fallback_score(req, g)
        raise HTTPException(500, f"Gemini error: {e}")


def fallback_score(req: SubmitRequest, g: dict) -> dict:
    """Smart fallback when Gemini quota is exhausted — scores based on GitHub signals."""
    has_readme = len(g.get("readme", "")) > 200
    commits    = g.get("commits", 0)
    stars      = g.get("stars", 0)
    languages  = g.get("languages", [])
    desc_len   = len(req.description or "")

    innovation = min(92, 58 + (15 if desc_len > 100 else 0) + (10 if len(languages) > 2 else 0) + min(stars * 2, 10))
    technical  = min(92, 48 + min(int(commits * 1.5), 28) + (10 if len(languages) > 1 else 0) + (10 if has_readme else 0))
    market     = min(92, 52 + (15 if desc_len > 150 else 0) + (10 if req.funding_ask else 0))
    execution  = min(92, 48 + (20 if has_readme else 0) + (10 if req.demo_url else 0) + (10 if req.live_url else 0))
    overall    = int((innovation + technical + market + execution) / 4)

    return {
        "scores": {"Innovation": int(innovation), "Technical": int(technical), "Market": int(market), "Execution": int(execution)},
        "overall": overall,
        "readme_quality": 70 if has_readme else 30,
        "summary": (
            f"{req.project_name} is a {req.domain} solution built at {req.hackathon}. "
            f"The project demonstrates technical capability across {len(languages)} technologies "
            f"with {commits} commits of development activity. "
            f"Strong potential for real-world deployment with clear problem-solution fit."
        ),
        "tech_stack": languages[:6],
        "suggestions": [
            "Add a detailed README with problem, solution, and setup instructions to boost your score",
            "Include a live demo link so investors can see the product in action",
            "Add market size data and target user persona to strengthen the business case",
        ],
    }



# ════════════════════════════
#  SUPABASE HELPERS
# ════════════════════════════
async def save_project(project_data: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(
            f"{SUPABASE_URL}/rest/v1/projects",
            headers=SUPABASE_HEADERS,
            json=project_data
        )
        if r.status_code not in (200, 201):
            raise HTTPException(502, f"Supabase save failed: {r.text}")
        rows = r.json()
        return rows[0] if rows else project_data

async def get_projects(domain: str = None, limit: int = 50) -> list:
    params = f"limit={limit}&order=overall_score.desc"
    if domain and domain != "all":
        params += f"&domain=eq.{domain}"
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(
            f"{SUPABASE_URL}/rest/v1/projects?{params}",
            headers=SUPABASE_HEADERS
        )
        if r.status_code != 200:
            raise HTTPException(502, f"Supabase fetch failed: {r.text}")
        return r.json()

async def get_project_by_id(project_id: str) -> dict:
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(
            f"{SUPABASE_URL}/rest/v1/projects?id=eq.{project_id}&limit=1",
            headers=SUPABASE_HEADERS
        )
        if r.status_code != 200 or not r.json():
            raise HTTPException(404, "Project not found")
        return r.json()[0]

async def update_audio_url(project_id: str, audio_url: str):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.patch(
            f"{SUPABASE_URL}/rest/v1/projects?id=eq.{project_id}",
            headers=SUPABASE_HEADERS,
            json={"audio_url": audio_url}
        )

async def express_interest(project_id: str, investor_name: str, investor_email: str, note: str = ""):
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(
            f"{SUPABASE_URL}/rest/v1/interests",
            headers=SUPABASE_HEADERS,
            json={
                "project_id":     project_id,
                "investor_name":  investor_name,
                "investor_email": investor_email,
                "note":           note,
                "created_at":     datetime.utcnow().isoformat(),
            }
        )
        if r.status_code not in (200, 201):
            raise HTTPException(502, f"Interest save failed: {r.text}")


# ════════════════════════════
#  ELEVENLABS TTS
# ════════════════════════════
async def generate_voice(summary: str, project_name: str) -> Optional[str]:
    """Call ElevenLabs, upload audio to Supabase Storage, return public URL."""
    pitch_text = (
        f"Introducing {project_name}. {summary} "
        f"This project is now live on HackBridge, where investors can connect directly with the team."
    )
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            # 1. Generate audio from ElevenLabs
            r = await c.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE}",
                headers={
                    "xi-api-key": ELEVENLABS_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "text": pitch_text,
                    "model_id": "eleven_monolingual_v1",
                    "voice_settings": {
                        "stability": 0.5,
                        "similarity_boost": 0.75,
                    }
                }
            )
            if r.status_code != 200:
                print(f"ElevenLabs error: {r.status_code} {r.text}")
                return None

            audio_bytes = r.content
            filename = f"{uuid.uuid4()}.mp3"

            # 2. Upload to Supabase Storage bucket "audio"
            upload = await c.post(
                f"{SUPABASE_URL}/storage/v1/object/audio/{filename}",
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
                    "Content-Type": "audio/mpeg",
                },
                content=audio_bytes
            )
            if upload.status_code not in (200, 201):
                print(f"Supabase storage upload failed: {upload.text}")
                return None

            # 3. Return public URL
            return f"{SUPABASE_URL}/storage/v1/object/public/audio/{filename}"

    except Exception as e:
        print(f"Voice generation error: {e}")
        return None


# ════════════════════════════
#  ROUTES
# ════════════════════════════
@app.get("/")
def root():
    return {"status": "HackBridge API ✅", "version": "2.0.0"}

@app.get("/health")
def health():
    return {
        "status":    "ok",
        "gemini":    "configured",
        "supabase":  SUPABASE_URL,
        "elevenlabs": "configured",
    }


@app.post("/submit", response_model=ScoreResponse)
async def submit_project(req: SubmitRequest):
    """
    Full pipeline:
    1. Fetch GitHub data
    2. Score with Gemini AI
    3. Save to Supabase
    4. Generate ElevenLabs voice pitch
    5. Return everything
    """
    # 1. GitHub
    owner, repo  = parse_github_url(req.github_url)
    github_data  = await fetch_github_data(owner, repo)
    hackathon_apis = detect_apis(github_data["readme"])

    # 2. Gemini scoring
    result = await call_gemini(req, github_data)
    scores  = result.get("scores", {})
    overall = result.get("overall", int(sum(scores.values()) / max(len(scores), 1)))

    # 3. Save to Supabase
    project_id = str(uuid.uuid4())
    project_row = {
        "id":             project_id,
        "name":           req.project_name,
        "domain":         req.domain,
        "hackathon":      req.hackathon,
        "description":    req.description,
        "github_url":     req.github_url,
        "demo_url":       req.demo_url,
        "live_url":       req.live_url,
        "devpost_url":    req.devpost_url,
        "team_name":      req.team_name,
        "team_email":     req.team_email,
        "linkedin_url":   req.linkedin_url,
        "funding_ask":    req.funding_ask,
        "tech_stack":     req.tech_stack or result.get("tech_stack", []),
        "overall_score":  overall,
        "score_innovation": scores.get("Innovation", 0),
        "score_technical":  scores.get("Technical", 0),
        "score_market":     scores.get("Market", 0),
        "score_execution":  scores.get("Execution", 0),
        "summary":          result.get("summary", ""),
        "readme_quality":   result.get("readme_quality", 50),
        "suggestions":      result.get("suggestions", []),
        "hackathon_apis":   hackathon_apis,
        "interest_count":   0,
        "audio_url":        None,
        "created_at":       datetime.utcnow().isoformat(),
    }

    try:
        saved = await save_project(project_row)
        project_id = saved.get("id", project_id)
    except Exception as e:
        print(f"Supabase save warning: {e}")
        # Don't fail the whole request if DB save fails

    # 4. ElevenLabs voice (non-blocking — generate after response if needed)
    summary_text = result.get("summary", "")
    audio_url = await generate_voice(summary_text, req.project_name)
    if audio_url:
        try:
            await update_audio_url(project_id, audio_url)
        except Exception:
            pass

    return ScoreResponse(
        project_id     = project_id,
        scores         = scores,
        overall        = overall,
        summary        = summary_text,
        tech_stack     = result.get("tech_stack", github_data["languages"][:6]),
        readme_quality = result.get("readme_quality", 50),
        suggestions    = result.get("suggestions", []),
        hackathon_apis = hackathon_apis,
        audio_url      = audio_url,
    )


@app.get("/projects")
async def list_projects(domain: str = "all", limit: int = 50):
    """Get all projects from Supabase, sorted by AI score."""
    return await get_projects(domain, limit)


@app.get("/projects/{project_id}")
async def get_project(project_id: str):
    """Get a single project by ID."""
    return await get_project_by_id(project_id)


@app.post("/interest/{project_id}")
async def register_interest(
    project_id:     str,
    investor_name:  str,
    investor_email: str,
    note:           str = ""
):
    """Investor expresses interest — saves to Supabase interests table."""
    await express_interest(project_id, investor_name, investor_email, note)

    # Increment interest count
    async with httpx.AsyncClient(timeout=10) as c:
        proj = await get_project_by_id(project_id)
        new_count = proj.get("interest_count", 0) + 1
        await c.patch(
            f"{SUPABASE_URL}/rest/v1/projects?id=eq.{project_id}",
            headers=SUPABASE_HEADERS,
            json={"interest_count": new_count}
        )

    return {"status": "ok", "message": "Interest registered successfully"}


@app.post("/voice/{project_id}")
async def generate_voice_for_project(project_id: str):
    """Generate or regenerate voice pitch for a project."""
    proj    = await get_project_by_id(project_id)
    summary = proj.get("summary", "")
    name    = proj.get("name", "This project")

    audio_url = await generate_voice(summary, name)
    if not audio_url:
        raise HTTPException(500, "Voice generation failed — check ElevenLabs key")

    await update_audio_url(project_id, audio_url)
    return {"audio_url": audio_url}


# ════════════════════════════
#  SOLANA NFT ROUTES
# ════════════════════════════

class MintRequest(BaseModel):
    project_id:     str
    wallet_address: str

class ConfirmRequest(BaseModel):
    project_id: str
    signature:  str
    mint_address: str

@app.post("/solana/prepare-mint")
async def solana_prepare_mint(req: MintRequest):
    """
    Fetch project from Supabase, prepare NFT metadata,
    return everything the frontend needs to build + sign the transaction.
    """
    proj = await get_project_by_id(req.project_id)
    payload = await prepare_mint(proj, req.wallet_address)
    return payload


@app.post("/solana/confirm-mint")
async def solana_confirm_mint(req: ConfirmRequest):
    """
    After Phantom signs and sends the transaction,
    frontend calls this to confirm + save the mint address to Supabase.
    """
    confirmed = await confirm_transaction(req.signature)

    if confirmed:
        # Save mint address and explorer link to project
        explorer_url = f"https://explorer.solana.com/tx/{req.signature}?cluster=devnet"
        async with httpx.AsyncClient(timeout=10) as c:
            await c.patch(
                f"{SUPABASE_URL}/rest/v1/projects?id=eq.{req.project_id}",
                headers=SUPABASE_HEADERS,
                json={
                    "nft_mint_address": req.mint_address,
                    "nft_tx_signature": req.signature,
                    "nft_explorer_url": explorer_url,
                    "nft_verified":     True,
                }
            )
        return {
            "confirmed":    True,
            "signature":    req.signature,
            "mint_address": req.mint_address,
            "explorer_url": explorer_url,
        }
    else:
        return {"confirmed": False, "signature": req.signature}


@app.get("/solana/wallet-balance/{wallet_address}")
async def wallet_balance(wallet_address: str):
    """Check devnet SOL balance and airdrop if needed."""
    balance = await get_balance(wallet_address)
    airdropped = False
    if balance < 0.05:
        airdropped = await get_devnet_airdrop(wallet_address)
        if airdropped:
            balance = await get_balance(wallet_address)
    return {
        "wallet":      wallet_address,
        "balance_sol": balance,
        "airdropped":  airdropped,
        "network":     "devnet",
    }


# ════════════════════════════
#  CHAT SYSTEM
# ════════════════════════════

class ChatMessage(BaseModel):
    project_id:    str
    sender_name:   str
    sender_email:  str
    sender_role:   str   # "builder" or "investor"
    message:       str

class CommentModel(BaseModel):
    project_id:   str
    author_name:  str
    author_email: str
    author_role:  str   # "builder", "investor", "visitor"
    comment:      str
    rating:       int = 0  # 0-5 stars, 0 = no rating


@app.post("/chat/send")
async def send_chat_message(msg: ChatMessage):
    """Send a chat message between builder and investor."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(
            f"{SUPABASE_URL}/rest/v1/messages",
            headers=SUPABASE_HEADERS,
            json={
                "project_id":   msg.project_id,
                "sender_name":  msg.sender_name,
                "sender_email": msg.sender_email,
                "sender_role":  msg.sender_role,
                "message":      msg.message,
                "created_at":   datetime.utcnow().isoformat(),
                "is_read":      False,
            }
        )
        if r.status_code not in (200, 201):
            raise HTTPException(502, f"Chat send failed: {r.text}")
        return {"status": "sent", "data": r.json()}


@app.get("/chat/{project_id}")
async def get_chat_messages(project_id: str):
    """Get all chat messages for a project."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(
            f"{SUPABASE_URL}/rest/v1/messages?project_id=eq.{project_id}&order=created_at.asc",
            headers=SUPABASE_HEADERS
        )
        if r.status_code != 200:
            raise HTTPException(502, f"Chat fetch failed: {r.text}")
        return r.json()


@app.patch("/chat/read/{project_id}")
async def mark_messages_read(project_id: str, reader_email: str):
    """Mark all messages as read for a given reader."""
    async with httpx.AsyncClient(timeout=10) as c:
        await c.patch(
            f"{SUPABASE_URL}/rest/v1/messages?project_id=eq.{project_id}&sender_email=neq.{reader_email}",
            headers=SUPABASE_HEADERS,
            json={"is_read": True}
        )
    return {"status": "ok"}


# ════════════════════════════
#  COMMENTS / JUDGING SYSTEM
# ════════════════════════════

@app.post("/comments/add")
async def add_comment(c: CommentModel):
    """Add a public comment/rating to a project."""
    async with httpx.AsyncClient(timeout=10) as cl:
        r = await cl.post(
            f"{SUPABASE_URL}/rest/v1/comments",
            headers=SUPABASE_HEADERS,
            json={
                "project_id":   c.project_id,
                "author_name":  c.author_name,
                "author_email": c.author_email,
                "author_role":  c.author_role,
                "comment":      c.comment,
                "rating":       c.rating,
                "created_at":   datetime.utcnow().isoformat(),
            }
        )
        if r.status_code not in (200, 201):
            raise HTTPException(502, f"Comment failed: {r.text}")

        # Update average rating on project
        ratings_r = await cl.get(
            f"{SUPABASE_URL}/rest/v1/comments?project_id=eq.{c.project_id}&rating=gt.0&select=rating",
            headers=SUPABASE_HEADERS
        )
        if ratings_r.status_code == 200:
            ratings = [x["rating"] for x in ratings_r.json() if x.get("rating", 0) > 0]
            if ratings:
                avg = round(sum(ratings) / len(ratings), 1)
                await cl.patch(
                    f"{SUPABASE_URL}/rest/v1/projects?id=eq.{c.project_id}",
                    headers=SUPABASE_HEADERS,
                    json={"community_rating": avg, "comment_count": len(ratings)}
                )
        return {"status": "ok", "data": r.json()}


@app.get("/comments/{project_id}")
async def get_comments(project_id: str):
    """Get all comments for a project, newest first."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(
            f"{SUPABASE_URL}/rest/v1/comments?project_id=eq.{project_id}&order=created_at.desc",
            headers=SUPABASE_HEADERS
        )
        if r.status_code != 200:
            raise HTTPException(502, f"Comments fetch failed: {r.text}")
        return r.json()
