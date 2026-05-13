"""
DEMO PRINCIPAL — FastAPI completa com Claude: streaming, tool use, batch.

Esta é a API gravada na demo do Tema 4. Expõe 3 endpoints:
  - POST /chat          → chat simples (request/response)
  - POST /chat/stream   → streaming via Server-Sent Events
  - POST /chat/batch    → processa N mensagens em uma chamada

E demonstra tool use com uma ferramenta mock get_weather.

Como rodar local (macOS):
    python3 -m venv .venv
    source .venv/bin/activate
    pip3 install -r requirements.txt
    export ANTHROPIC_API_KEY="sua_chave_aqui"
    uvicorn main_api:app --reload --port 8000

Em produção (Docker):
    docker compose up --build       # ver Dockerfile e docker-compose.yml

Teste em http://localhost:8000/docs (Swagger UI).
"""

import os
import json
import time
import logging
import anthropic
from anthropic import Anthropic, APIStatusError
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Iterator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================
# 1. APP FASTAPI + CORS
# ============================================================

app = FastAPI(
    title="Claude Chat API",
    description="Chat, streaming, tool use e batch com Claude Haiku",
    version="1.0.0",
)

# CORS configurado para development (permite todas as origens)
# Para produção, restrinja allow_origins para seus domínios específicos:
#   allow_origins=["https://seu-dominio.com"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

claude = Anthropic()
MODEL = "claude-haiku-4-5"


# ============================================================
# 2. SCHEMAS Pydantic
# ============================================================

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str
    model: str

class BatchRequest(BaseModel):
    messages: list[str]

class BatchResponse(BaseModel):
    replies: list[str]
    model: str


# ============================================================
# 3. TOOL USE — definindo uma ferramenta mock
# ============================================================

TOOLS = [
    {
        "name": "get_weather",
        "description": "Retorna o clima atual de uma cidade (mock).",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "Nome da cidade"},
            },
            "required": ["city"],
        },
    },
]


def execute_tool(name: str, args: dict) -> str:
    """Em produção, chamaria APIs reais. Aqui é mock."""
    if name == "get_weather":
        return f"O clima em {args['city']} agora é 24°C com céu parcialmente nublado."
    return f"Ferramenta '{name}' não implementada"


# ============================================================
# 4. WRAPPER COM RETRY EXPONENCIAL
# ============================================================

def call_claude(prompt: str, max_tokens: int = 200) -> str:
    """Chamada ao Claude com retry exponencial para HTTP 429.

    Tenta até 4 vezes com backoff exponencial:
    - Tentativa 1: imediato
    - Tentativa 2: aguarda 1s
    - Tentativa 3: aguarda 2s
    - Tentativa 4: aguarda 4s
    """
    max_retries = 4

    for attempt in range(max_retries):
        try:
            response = claude.messages.create(
                model=MODEL,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            logger.info(f"Claude request succeeded on attempt {attempt + 1}")
            return response.content[0].text.strip()

        except APIStatusError as e:
            # Trata HTTP 429 Rate Limit ou outros erros de status
            if e.status_code == 429:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limit (429) on attempt {attempt + 1}, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Rate limit persisted after {max_retries} attempts")
                    raise HTTPException(
                        status_code=429,
                        detail="API rate limit exceeded, please try again later"
                    )
            else:
                # Outros erros de status não são retentáveis
                logger.error(f"API error {e.status_code}: {e.message}")
                raise HTTPException(
                    status_code=e.status_code,
                    detail=f"Claude API error: {e.message}"
                )

        except anthropic.APIConnectionError as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                logger.warning(f"Connection error on attempt {attempt + 1}, retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                logger.error(f"Connection error persisted after {max_retries} attempts")
                raise HTTPException(
                    status_code=503,
                    detail="Unable to connect to Claude API, please try again later"
                )

        except anthropic.APIError as e:
            logger.error(f"Unexpected API error: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Internal API error, please try again"
            )


# ============================================================
# 5. ENDPOINT — chat simples
# ============================================================

@app.get("/")
def root():
    return {"status": "ok", "service": "Claude Chat API", "model": MODEL}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """Chat síncrono com retry exponencial.

    Recebe: {message: str}
    Devolve: {reply: str, model: str}

    Features:
    - Usa Claude Haiku 4.5
    - Retry exponencial para HTTP 429 (rate limit)
    - Até 4 tentativas com backoff de 1s, 2s, 4s
    - Logging detalhado de erros
    """
    reply = call_claude(req.message)
    return ChatResponse(reply=reply, model=MODEL)


# ============================================================
# 6. ENDPOINT — streaming via Server-Sent Events
# ============================================================

def stream_claude(prompt: str) -> Iterator[bytes]:
    """Gera chunks SSE com o texto do Claude conforme ele responde, com retry exponencial."""
    max_retries = 3

    for attempt in range(max_retries):
        try:
            with claude.messages.stream(
                model=MODEL,
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                for text in stream.text_stream:
                    # Server-Sent Events: cada evento é "data: ...\n\n"
                    yield f"data: {json.dumps({'text': text})}\n\n".encode()
                yield b"data: [DONE]\n\n"
            logger.info(f"Streaming request succeeded on attempt {attempt + 1}")
            return

        except APIStatusError as e:
            if e.status_code == 429 and attempt < max_retries - 1:
                wait_time = 2 ** attempt
                logger.warning(f"Rate limit on stream attempt {attempt + 1}, retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                error_msg = f"rate_limit" if e.status_code == 429 else f"error_{e.status_code}"
                logger.error(f"Stream error: {e.status_code} {e.message}")
                yield f"data: {json.dumps({'error': error_msg})}\n\n".encode()
                return

        except anthropic.APIConnectionError as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                logger.warning(f"Stream connection error on attempt {attempt + 1}, retrying...")
                time.sleep(wait_time)
            else:
                logger.error(f"Stream connection error after {max_retries} attempts")
                yield f"data: {json.dumps({'error': 'connection_error'})}\n\n".encode()
                return

        except Exception as e:
            logger.error(f"Stream error: {str(e)}")
            yield f"data: {json.dumps({'error': 'internal_error'})}\n\n".encode()
            return


@app.post("/chat/stream")
def chat_stream(req: ChatRequest):
    """Streaming: cliente recebe a resposta em chunks à medida que é gerada."""
    return StreamingResponse(
        stream_claude(req.message),
        media_type="text/event-stream",
    )


# ============================================================
# 7. ENDPOINT — tool use
# ============================================================

class ToolChatRequest(BaseModel):
    message: str

@app.post("/chat/tools")
def chat_with_tools(req: ToolChatRequest):
    """Chat com tool use: Claude pode chamar get_weather mock."""
    messages = [{"role": "user", "content": req.message}]

    # Primeira chamada: Claude decide se quer usar a tool
    response = claude.messages.create(
        model=MODEL,
        max_tokens=400,
        tools=TOOLS,
        messages=messages,
    )

    # Se ele pediu pra usar uma tool, executamos e devolvemos o resultado
    if response.stop_reason == "tool_use":
        tool_block = next(b for b in response.content if b.type == "tool_use")
        tool_result = execute_tool(tool_block.name, tool_block.input)

        # Segunda chamada com o resultado da tool
        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": tool_block.id,
                "content": tool_result,
            }],
        })
        final = claude.messages.create(
            model=MODEL, max_tokens=400, tools=TOOLS, messages=messages,
        )
        return {"reply": final.content[0].text, "tool_used": tool_block.name}

    return {"reply": response.content[0].text, "tool_used": None}


# ============================================================
# 8. ENDPOINT — batch (processar N mensagens em sequência)
# ============================================================

@app.post("/chat/batch", response_model=BatchResponse)
def chat_batch(req: BatchRequest):
    """Processa várias mensagens em uma única requisição.

    NOTA: a Anthropic tem um Batch API real (anthropic.beta.messages.batches)
    que é 50% mais barato e processa async em até 24h. Aqui usamos chamadas
    sequenciais por simplicidade didática.
    """
    replies = []
    for msg in req.messages:
        replies.append(call_claude(msg, max_tokens=150))
        time.sleep(0.5)   # pequeno espaço para não estourar rate limit
    return BatchResponse(replies=replies, model=MODEL)
