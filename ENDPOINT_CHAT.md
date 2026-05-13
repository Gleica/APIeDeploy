# Endpoint POST /chat com Retry Exponencial

## Visão Geral

O endpoint `/chat` foi implementado com as especificações pedidas:

✅ **Recebe**: `{message: str}`  
✅ **Devolve**: `{reply: str, model: str}`  
✅ **Modelo**: Claude Haiku 4.5 (claude-haiku-4-5)  
✅ **Pydantic Models**: `ChatRequest` e `ChatResponse`  
✅ **CORS**: Configurado para development (permite todas as origens)  
✅ **Retry Exponencial**: Trata HTTP 429 com backoff automático  

## Implementação

### 1. Modelos Pydantic

```python
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str
    model: str
```

### 2. Retry Exponencial para HTTP 429

A função `call_claude()` implementa:

- **Até 4 tentativas** com backoff exponencial:
  - Tentativa 1: imediato
  - Tentativa 2: aguarda 1s
  - Tentativa 3: aguarda 2s
  - Tentativa 4: aguarda 4s

- **Tratamento de erros**:
  - `APIStatusError` com status 429 → retry automático
  - `APIConnectionError` → retry automático
  - Outros erros → falha imediata com mensagem clara

- **Logging**: Registra cada tentativa, sucesso e erro

### 3. CORS para Development

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # development only
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Para produção**, restrinja:
```python
allow_origins=["https://seu-dominio.com"]
```

## Como Rodar

### Instalação

```bash
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
export ANTHROPIC_API_KEY="sua_chave_aqui"
```

### Iniciar o Servidor

```bash
uvicorn main_api:app --reload --port 8000
```

Acesse: **http://localhost:8000/docs** (Swagger UI)

## Testar o Endpoint

### Via cURL

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Olá, como você está?"}'
```

### Via Python Script

```bash
python3 test_chat_endpoint.py
```

### Via Swagger UI

1. Vá para http://localhost:8000/docs
2. Expanda POST `/chat`
3. Clique em "Try it out"
4. Digite a mensagem
5. Clique em "Execute"

## Exemplo de Requisição/Resposta

**Request:**
```json
{
  "message": "Qual é o capital da França?"
}
```

**Response (200 OK):**
```json
{
  "reply": "O capital da França é Paris, a maior cidade do país e capital da região de Île-de-France.",
  "model": "claude-haiku-4-5"
}
```

## Tratamento de Erros

| Status | Cenário | Behavior |
|--------|---------|----------|
| 200 | ✅ Sucesso | Retorna `{reply, model}` |
| 429 | Rate Limit | Retry automático (até 4x) |
| 503 | Conexão indisponível | Retry automático |
| 500 | Erro inesperado | Erro 500 com contexto |
| 4xx | Erro da API | Erro com mensagem |

## Mudanças Realizadas

### main_api.py (modificado)

1. **Logging**: Adicionado `logging` para rastrear tentativas e erros
2. **Retry Exponencial**: Função `call_claude()` com até 4 tentativas
3. **Tratamento Detalhado**: Diferencia HTTP 429, conexão e outros erros
4. **Stream Retry**: Função `stream_claude()` também com retry
5. **Documentação**: Docstrings detalhadas dos endpoints

### test_chat_endpoint.py (novo)

Script de teste com 5 cenários:
- Health check (`GET /`)
- Chat síncrono (`POST /chat`)
- Streaming (`POST /chat/stream`)
- Tool use (`POST /chat/tools`)
- Batch (`POST /chat/batch`)

### ENDPOINT_CHAT.md (novo)

Documentação completa de uso e implementação.

## Estrutura Atual

```
demos/
├── main_api.py                 # FastAPI (melhorado)
├── test_chat_endpoint.py       # Testes (novo)
├── ENDPOINT_CHAT.md           # Docs (novo)
├── requirements.txt
├── .env
└── [outros arquivos...]
```

## Dependências

```txt
anthropic>=0.40.0      # Anthropic Python SDK
fastapi>=0.115.0       # Web framework
uvicorn[standard]>=0.30.0  # ASGI server
pydantic>=2.0.0        # Data validation
```

## Logs de Exemplo

```
INFO:__main__:Claude request succeeded on attempt 1
WARNING:__main__:Rate limit (429) on attempt 1, retrying in 1s...
WARNING:__main__:Rate limit (429) on attempt 2, retrying in 2s...
INFO:__main__:Claude request succeeded on attempt 3
```

## Notas de Produção

✅ **CORS**: Restrinja `allow_origins` para domínios específicos  
✅ **Rate Limit**: Retry automático trata 429  
✅ **Secrets**: Use variáveis de ambiente, nunca commite chaves  
✅ **Timeout**: 30s recomendado para chat  
✅ **Logging**: Configure nível apropriado (INFO/WARNING)  
✅ **Monitoring**: Logs de retry ajudam na observabilidade
