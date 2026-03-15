"""
solana_nft.py — Mint a hackathon project as NFT on Solana devnet
Uses Metaplex Token Metadata standard (the same standard OpenSea/Magic Eden use)
"""

import httpx
import json
import base64
from typing import Optional

# ── Solana devnet RPC
SOLANA_RPC = "https://api.devnet.solana.com"

# ── Metaplex Token Metadata program ID
TOKEN_METADATA_PROGRAM = "metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s"
TOKEN_PROGRAM           = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
ASSOCIATED_TOKEN_PROGRAM = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJe1bJ"
SYSTEM_PROGRAM          = "11111111111111111111111111111111"
SYSVAR_RENT             = "SysvarRent111111111111111111111111111111111"


async def get_devnet_airdrop(public_key: str) -> bool:
    """Airdrop 1 SOL to wallet on devnet for gas fees."""
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(SOLANA_RPC, json={
            "jsonrpc": "2.0", "id": 1,
            "method": "requestAirdrop",
            "params": [public_key, 1_000_000_000]  # 1 SOL in lamports
        })
        return r.status_code == 200 and "result" in r.json()


async def get_balance(public_key: str) -> float:
    """Get SOL balance in devnet."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(SOLANA_RPC, json={
            "jsonrpc": "2.0", "id": 1,
            "method": "getBalance",
            "params": [public_key]
        })
        if r.status_code == 200:
            lamports = r.json().get("result", {}).get("value", 0)
            return lamports / 1_000_000_000
    return 0.0


async def get_latest_blockhash() -> Optional[str]:
    """Fetch latest blockhash from devnet."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(SOLANA_RPC, json={
            "jsonrpc": "2.0", "id": 1,
            "method": "getLatestBlockhash",
            "params": [{"commitment": "finalized"}]
        })
        if r.status_code == 200:
            return r.json()["result"]["value"]["blockhash"]
    return None


async def confirm_transaction(signature: str, max_retries: int = 20) -> bool:
    """Poll until transaction is confirmed."""
    import asyncio
    for _ in range(max_retries):
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(SOLANA_RPC, json={
                "jsonrpc": "2.0", "id": 1,
                "method": "getSignatureStatuses",
                "params": [[signature], {"searchTransactionHistory": True}]
            })
            if r.status_code == 200:
                result = r.json().get("result", {}).get("value", [None])
                status = result[0] if result else None
                if status and status.get("confirmationStatus") in ("confirmed", "finalized"):
                    return True
        await asyncio.sleep(2)
    return False


def build_nft_metadata(project: dict) -> dict:
    """Build Metaplex-compatible NFT metadata JSON."""
    domain_emoji = {
        "ai": "🤖", "defi": "💰", "health": "🏥",
        "infra": "⚡", "social": "🌐", "edu": "📚"
    }
    emoji = domain_emoji.get(project.get("domain", ""), "💡")

    return {
        "name": f"HackBridge: {project['name']}",
        "symbol": "HKBR",
        "description": (
            f"{project.get('summary', project.get('description', ''))} "
            f"Built at {project.get('hackathon', 'a hackathon')} by {project.get('team_name', 'Unknown Team')}. "
            f"Verified and scored by HackBridge AI."
        ),
        "image": f"https://hackbridge.io/nft-cover/{project.get('domain','ai')}.png",
        "external_url": project.get("github_url", "https://hackbridge.io"),
        "attributes": [
            {"trait_type": "Domain",        "value": project.get("domain", "").upper()},
            {"trait_type": "Hackathon",     "value": project.get("hackathon", "")},
            {"trait_type": "Team",          "value": project.get("team_name", "")},
            {"trait_type": "AI Score",      "value": str(project.get("overall_score", 0))},
            {"trait_type": "Innovation",    "value": str(project.get("score_innovation", 0))},
            {"trait_type": "Technical",     "value": str(project.get("score_technical", 0))},
            {"trait_type": "Market",        "value": str(project.get("score_market", 0))},
            {"trait_type": "Execution",     "value": str(project.get("score_execution", 0))},
            {"trait_type": "Verified",      "value": "HackBridge"},
            {"trait_type": "Network",       "value": "Solana Devnet"},
        ],
        "properties": {
            "category": "image",
            "creators": [{"address": project.get("wallet_address", ""), "share": 100}],
            "files": [{"uri": f"https://hackbridge.io/nft/{project.get('id','')}", "type": "text/html"}]
        }
    }


async def upload_metadata_to_ipfs(metadata: dict) -> Optional[str]:
    """
    Upload NFT metadata JSON to nft.storage (free IPFS pinning).
    Falls back to a data URI if upload fails.
    """
    NFT_STORAGE_KEY = ""  # optional — data URI fallback works fine for demo

    if NFT_STORAGE_KEY:
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.post(
                    "https://api.nft.storage/upload",
                    headers={
                        "Authorization": f"Bearer {NFT_STORAGE_KEY}",
                        "Content-Type": "application/json"
                    },
                    content=json.dumps(metadata).encode()
                )
                if r.status_code == 200:
                    cid = r.json()["value"]["cid"]
                    return f"https://ipfs.io/ipfs/{cid}"
        except Exception:
            pass

    # Fallback — encode metadata as base64 data URI (works for devnet demo)
    encoded = base64.b64encode(json.dumps(metadata).encode()).decode()
    return f"data:application/json;base64,{encoded}"


# ── The transaction is built and signed CLIENT-SIDE (in the browser via Phantom)
# ── The backend only prepares the metadata and provides the mint instruction data
# ── Actual signing happens in frontend/index.html via @solana/web3.js

async def prepare_mint(project: dict, wallet_address: str) -> dict:
    """
    Prepare everything needed for the frontend to mint the NFT:
    - NFT metadata URI (IPFS or data URI)
    - Latest blockhash
    - Devnet balance check + airdrop if needed
    Returns a payload the frontend sends to Phantom for signing.
    """
    # 1. Build & upload metadata
    metadata = build_nft_metadata({**project, "wallet_address": wallet_address})
    metadata_uri = await upload_metadata_to_ipfs(metadata)

    # 2. Check balance, airdrop if needed
    balance = await get_balance(wallet_address)
    airdropped = False
    if balance < 0.05:
        airdropped = await get_devnet_airdrop(wallet_address)

    # 3. Get latest blockhash
    blockhash = await get_latest_blockhash()

    return {
        "metadata_uri":  metadata_uri,
        "metadata":      metadata,
        "blockhash":     blockhash,
        "wallet":        wallet_address,
        "balance_sol":   balance,
        "airdropped":    airdropped,
        "network":       "devnet",
        "rpc":           SOLANA_RPC,
        "explorer_base": "https://explorer.solana.com/tx/",
    }
