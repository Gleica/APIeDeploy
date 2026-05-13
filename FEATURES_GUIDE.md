# 3 Features da Claude Chat API

Guia completo das 3 features implementadas com exemplos práticos.

---

## Feature 1️⃣: POST /chat/stream (Server-Sent Events)

**Propósito**: Streaming de respostas em tempo real conforme Claude escreve.

**Tecnologia**: `claude.messages.stream()` com Server-Sent Events (SSE)

### Request

```bash
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Escreva um poema sobre programação"}'
```

### Response (streaming)

```
data: {"text":"Código"}
data: {"text":" flui"}
data: {"text":" como"}
data: {"text":" água"}
data: {"text":"..."}
data: [DONE]
```

### Python Client Example

```python
import httpx
import json

def stream_chat(message: str):
    with httpx.Client(timeout=None) as client:
        with client.stream(
            "POST",
            "http://localhost:8000/chat/stream",
            json={"message": message}
        ) as response:
            for line in response.iter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    if "text" in data:
                        print(data["text"], end="", flush=True)
                    elif "error" in data:
                        print(f"\nErro: {data['error']}")
            print()

# Usar
stream_chat("Explique machine learning em 3 pontos")
```

### JavaScript/Node.js Client Example

```javascript
async function streamChat(message) {
  const response = await fetch('http://localhost:8000/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const text = decoder.decode(value);
    const lines = text.split('\n');
    
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = JSON.parse(line.slice(6));
        if (data.text) process.stdout.write(data.text);
        if (data.error) console.error(`Erro: ${data.error}`);
      }
    }
  }
}

// Usar
await streamChat('Qual é o significado de IA?');
```

### Features

✅ Retry exponencial (até 3 tentativas)  
✅ Logging de tentativas  
✅ Tratamento de rate limit (HTTP 429)  
✅ Tratamento de erros de conexão  

---

## Feature 2️⃣: POST /chat/tools (Tool Use)

**Propósito**: Claude decide chamar ferramentas e processa os resultados.

**Tecnologia**: `tools` parameter com `stop_reason == "tool_use"`

### Ferramenta Disponível

```json
{
  "name": "get_weather",
  "description": "Retorna o clima atual de uma cidade (mock)",
  "input_schema": {
    "type": "object",
    "properties": {
      "city": {"type": "string", "description": "Nome da cidade"}
    },
    "required": ["city"]
  }
}
```

### Request

```bash
curl -X POST http://localhost:8000/chat/tools \
  -H "Content-Type: application/json" \
  -d '{"message": "Qual é o clima em São Paulo?"}'
```

### Response

```json
{
  "reply": "O clima em São Paulo agora é 24°C com céu parcialmente nublado. É um dia com temperaturas agradáveis e algumas nuvens no céu! ☀️",
  "tool_used": "get_weather"
}
```

### Flow Interno

```
1. Usuário: "Qual é o clima em São Paulo?"
   ↓
2. Claude recebe ferramentas disponíveis
   ↓
3. Claude decide: "Preciso chamar get_weather('São Paulo')"
   ↓
4. API executa execute_tool("get_weather", {"city": "São Paulo"})
   ↓
5. Retorno: "O clima em São Paulo agora é 24°C..."
   ↓
6. Claude processa o resultado e devolve resposta final
   ↓
7. API retorna: {reply: "...", tool_used: "get_weather"}
```

### Python Client Example

```python
import httpx

def chat_with_tools(message: str):
    response = httpx.post(
        "http://localhost:8000/chat/tools",
        json={"message": message}
    )
    data = response.json()
    
    print(f"Resposta: {data['reply']}")
    if data['tool_used']:
        print(f"Ferramenta usada: {data['tool_used']}")

# Exemplos que trigam tool use:
chat_with_tools("Qual é o clima em Rio de Janeiro?")
chat_with_tools("Como está o tempo em Brasília?")
chat_with_tools("Que tal está em Salvador?")

# Exemplos que NOT trigam:
chat_with_tools("Qual é a capital do Brasil?")
```

### Criar Novas Ferramentas

No arquivo `main_api.py`, adicione à lista `TOOLS`:

```python
TOOLS = [
    # ... ferramentas existentes ...
    {
        "name": "get_stock_price",
        "description": "Retorna o preço atual de uma ação",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Símbolo da ação"}
            },
            "required": ["symbol"]
        }
    }
]

def execute_tool(name: str, args: dict) -> str:
    if name == "get_weather":
        return f"O clima em {args['city']} agora é 24°C..."
    elif name == "get_stock_price":
        return f"O preço de {args['symbol']} é $150.25"
    return f"Ferramenta '{name}' não implementada"
```

---

## Feature 3️⃣: POST /chat/batch (Processamento em Lote)

**Propósito**: Processar múltiplas mensagens em uma única requisição.

**Tecnologia**: Chamadas sequenciais com retry exponencial e rate limit protection

### Request

```bash
curl -X POST http://localhost:8000/chat/batch \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      "O que é Python?",
      "O que é FastAPI?",
      "Como usar retry em APIs?"
    ]
  }'
```

### Response

```json
{
  "replies": [
    "Python é uma linguagem de programação de alto nível...",
    "FastAPI é um framework web moderno para construir APIs REST...",
    "Retry é uma técnica para retentar requisições que falharam..."
  ],
  "model": "claude-haiku-4-5"
}
```

### Python Client Example

```python
import httpx

def batch_chat(messages: list[str]) -> list[str]:
    response = httpx.post(
        "http://localhost:8000/chat/batch",
        json={"messages": messages},
        timeout=300.0  # 5 minutos
    )
    data = response.json()
    return data["replies"]

# Usar
mensagens = [
    "Defina inteligência artificial",
    "Qual é a diferença entre ML e DL?",
    "Como funciona uma rede neural?",
    "O que é deep learning?",
    "Cite 3 aplicações de IA"
]

respostas = batch_chat(mensagens)
for msg, resp in zip(mensagens, respostas):
    print(f"Q: {msg}")
    print(f"A: {resp[:100]}...\n")
```

### Features

✅ Processamento sequencial  
✅ Rate limit protection (delay 0.5s)  
✅ Retry exponencial para cada mensagem  
✅ Retorna respostas na mesma ordem  

### Performance

| Quantidade | Tempo Estimado |
|-----------|----------------|
| 1 mensagem | 1-3s |
| 5 mensagens | 5-15s |
| 10 mensagens | 10-30s |
| 20 mensagens | 20-60s |

---

## Comparação das 3 Features

| Feature | Use Case | Latência | Taxa |
|---------|----------|----------|------|
| **/chat** | Chat simples | 1-3s | Normal |
| **/chat/stream** | Resposta em tempo real | 1-3s | Normal |
| **/chat/tools** | Ações com ferramentas | 2-5s | Normal |
| **/chat/batch** | Múltiplas perguntas | 5-60s | Normal |

---

## Tratamento de Erros

### HTTP 429 (Rate Limit)

Todas as features usam **retry exponencial automático**:

```
Tentativa 1: imediato
Tentativa 2: aguarda 1s
Tentativa 3: aguarda 2s
Tentativa 4: aguarda 4s
```

### HTTP 503 (Conexão Indisponível)

```json
{
  "detail": "Unable to connect to Claude API, please try again later"
}
```

### HTTP 500 (Erro Interno)

```json
{
  "detail": "Internal API error, please try again"
}
```

---

## Logs

```
INFO:main_api:Claude request succeeded on attempt 1
INFO:main_api:Streaming request succeeded on attempt 1
WARNING:main_api:Rate limit (429) on attempt 1, retrying in 1s...
```

---

## Como Rodar

```bash
source .venv/bin/activate
export ANTHROPIC_API_KEY="sua_chave"
uvicorn main_api:app --port 8000

# Em outro terminal:
python3 test_chat_endpoint.py
```

Acesse: **http://localhost:8000/docs** (Swagger UI)
