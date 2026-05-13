"""
WARMUP / ESTUDO — FastAPI básico com Claude (SEM Docker, SEM VPS).

Use este arquivo para SE FAMILIARIZAR com a estrutura mínima de uma
API REST expondo o Claude antes de partir para o exemplo completo
(main_api.py) com streaming, tool use e batch.

Comparação com o exemplo principal:

  main_api.py (demo da aula):
    FastAPI + 3 endpoints (/chat, /chat/stream, /chat/batch) + tool use
    + Docker + deploy em VPS

  warmup_local.py (este, mais simples):
    FastAPI + 1 endpoint /chat + chamada simples ao Claude Haiku

Como rodar (macOS):
    python3 -m venv .venv
    source .venv/bin/activate
    pip3 install -r requirements.txt
    export ANTHROPIC_API_KEY="sua_chave_aqui"
    uvicorn warmup_local:app --reload --port 8000

Depois teste em http://localhost:8000/docs (Swagger UI interativo)
ou via curl:
    curl -X POST http://localhost:8000/chat \\
         -H "Content-Type: application/json" \\
         -d '{"message": "Olá, tudo bem?"}'
"""

import os
import time
import anthropic
from anthropic import Anthropic
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


# ============================================================
# 1. APP FASTAPI E CLIENTE ANTHROPIC
# ============================================================

app = FastAPI(
    title="Claude Chat API — Warmup",
    description="API REST mínima expondo o Claude Haiku",
    version="0.1.0",
)

claude = Anthropic()
MODEL = "claude-haiku-4-5"


# ============================================================
# 2. SCHEMAS (Pydantic) — validação automática de entrada/saída
# ============================================================

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    model: str


# ============================================================
# 3. WRAPPER ANTHROPIC COM RETRY
# ============================================================

def call_claude(prompt: str, max_tokens: int = 200, max_retries: int = 4) -> str:
    """Wrapper com retry exponencial para HTTP 429."""
    for attempt in range(max_retries):
        try:
            response = claude.messages.create(
                model=MODEL,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text.strip()
        except anthropic.RateLimitError:
            wait = 2 ** attempt
            print(f"⏳ Rate limit. Aguardando {wait}s...")
            time.sleep(wait)
    raise HTTPException(status_code=429, detail="Rate limit persistiu após retries")


# ============================================================
# 4. ENDPOINTS
# ============================================================

@app.get("/")
def root():
    """Health check simples."""
    return {"status": "ok", "service": "Claude Chat API — Warmup"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """Endpoint principal: recebe message, devolve reply do Claude."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY não configurada")

    reply = call_claude(req.message)
    return ChatResponse(reply=reply, model=MODEL)


# ============================================================
# 5. RODANDO (uvicorn cuida do servidor)
# ============================================================

# Execute com:
#   uvicorn warmup_local:app --reload --port 8000
#
# O --reload faz hot-reload quando você muda o arquivo (dev mode).
# Em produção (Docker), removemos o --reload.
