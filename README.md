# Demos — APIs e Deploy

Código pronto-pra-rodar das demos do tema. Setup escrito para **macOS** (com inputs Windows ao lado quando aplicável).

> Se for a primeira vez que você usa Python no Mac e o `python3` não responder: `brew install python@3.13`.

---

## Os arquivos e quando usar cada um

| Arquivo | Quando rodar | Precisa de |
|---|---|---|
| **`warmup_local.py`** | Warmup — FastAPI básico com 1 endpoint, antes de mexer no completo | Apenas `ANTHROPIC_API_KEY` |
| **`main_api.py`** | **Demo principal da aula** — API completa com streaming, tool use e batch | `ANTHROPIC_API_KEY` |
| **`Dockerfile`** + **`docker-compose.yml`** | Containerização para deploy | Docker Desktop instalado |
| **`.env.example`** | Template das variáveis de ambiente | copiar para `.env` e preencher |

---

## Setup base (uma vez só)

### macOS

```bash
brew install --cask docker         # Docker Desktop
brew install python@3.13           # Python 3.13

cd demos/
python3 -m venv .venv
source .venv/bin/activate
pip3 install --upgrade pip
pip3 install -r requirements.txt

cp .env.example .env               # depois edite o .env com sua chave
```

### Windows (PowerShell)

```powershell
# Baixe Docker Desktop em docker.com/products/docker-desktop
# Baixe Python 3.13 em python.org (marque "Add to PATH")

cd demos\
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

copy .env.example .env             # depois edite o .env com sua chave
```

Edite o `.env` e adicione sua chave da Anthropic:

```
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

---

## Warmup — `warmup_local.py` 🚀

Use **antes** de tudo. Roda local com uvicorn, expõe 1 endpoint `/chat`.

```bash
export ANTHROPIC_API_KEY="sk-ant-..."     # macOS
uvicorn warmup_local:app --reload --port 8000
```

Depois abra no navegador:

- **http://localhost:8000/** — health check
- **http://localhost:8000/docs** — Swagger UI interativo (você pode testar o endpoint daqui)

Ou via terminal:

```bash
curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Olá, tudo bem?"}'
```

---

## Demo principal — `main_api.py` 🎯

API completa com 4 endpoints. **É o que vai ser gravado na aula.**

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
uvicorn main_api:app --reload --port 8000
```

Endpoints disponíveis:

| Método | Path | Descrição |
|---|---|---|
| GET  | `/` | Health check |
| POST | `/chat` | Chat síncrono (request/response) |
| POST | `/chat/stream` | Streaming via Server-Sent Events |
| POST | `/chat/tools` | Chat com tool use (mock get_weather) |
| POST | `/chat/batch` | Processa N mensagens em uma requisição |

Teste cada um no Swagger em **http://localhost:8000/docs**.

Exemplos via curl:

```bash
# Chat simples
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Resuma o livro O Pequeno Príncipe em 3 frases"}'

# Streaming (vai imprimindo conforme o Claude responde)
curl -N -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Conte uma história curta sobre um foguete"}'

# Tool use (Claude vai chamar get_weather mock)
curl -X POST http://localhost:8000/chat/tools \
  -H "Content-Type: application/json" \
  -d '{"message": "Como está o clima em São Paulo agora?"}'

# Batch (várias mensagens de uma vez)
curl -X POST http://localhost:8000/chat/batch \
  -H "Content-Type: application/json" \
  -d '{"messages": ["O que é Docker?", "O que é Kubernetes?", "Diferença entre os dois?"]}'
```

---

## Rodando com Docker 🐳

Depois de testar local, containerize:

```bash
docker compose up --build              # build + start
docker compose logs -f api             # acompanha logs
docker compose down                    # para tudo
```

O `docker-compose.yml` lê automaticamente o `.env`. A API fica em `http://localhost:8000` igual ao modo local.

---

## Deploy em VPS Hostinger 🚀

### Etapa 1 — Provisionar VPS

1. Acesse [hostinger.com.br/vps-hosting](https://www.hostinger.com.br/vps-hosting) e contrate um plano (~R$10/mês)
2. Escolha **Ubuntu 22.04 ou 24.04** como SO
3. Anote o IP público da VPS e a senha root (vão chegar por email)

### Etapa 2 — Acessar via SSH

```bash
# macOS / Linux
ssh root@SEU.IP.DA.VPS

# Windows (PowerShell tem ssh nativo no Win10+):
ssh root@SEU.IP.DA.VPS
```

### Etapa 3 — Instalar Docker na VPS

```bash
# Na VPS (depois do ssh):
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
docker --version                   # confirma instalação
```

### Etapa 4 — Subir o código

Opção A — clone do GitHub (mais fácil se você já tem o repo do Tema 3):

```bash
# Na VPS:
git clone https://github.com/seu-usuario/seu-repo.git
cd seu-repo/demos
```

Opção B — copiar via scp (do seu Mac):

```bash
# No seu Mac:
scp -r demos/ root@SEU.IP.DA.VPS:/root/api/
```

### Etapa 5 — Configurar .env e subir

```bash
# Na VPS:
cd /root/api   # ou onde colocou
cp .env.example .env
nano .env      # cole sua ANTHROPIC_API_KEY

docker compose up -d --build       # -d = daemon (background)
docker compose logs -f api         # acompanha logs (Ctrl+C pra sair)
```

### Etapa 6 — Testar

```bash
curl http://SEU.IP.DA.VPS:8000/
# {"status":"ok","service":"Claude Chat API","model":"claude-haiku-4-5"}
```

Pronto, sua API está no ar 24/7 na internet!

---

## Troubleshooting

| Erro | Causa | Solução |
|---|---|---|
| `command not found: python3` (Mac) | Python não instalado | `brew install python@3.13` |
| `command not found: docker` | Docker Desktop não rodando | Abrir o Docker Desktop antes |
| `ModuleNotFoundError: fastapi` | venv não ativo | `source .venv/bin/activate` |
| `address already in use :8000` | Porta 8000 ocupada | `lsof -i :8000` e mata o processo, ou use outra porta `--port 8001` |
| HTTP 429 (Anthropic) | Tier 1 estourou | Aguarde 60s OU adicione US$5 em console.anthropic.com |
| `Permission denied (publickey)` no ssh | Chave SSH não configurada | Use senha root primeiro, depois configure chave SSH |
| Docker build falha com `no space left` | Disco da VPS cheio | `docker system prune -a` para limpar imagens antigas |
| VPS travada em "Connecting..." | Firewall do Hostinger bloqueando porta | Abra a porta 8000 no painel da Hostinger (Firewall) |

---

## Variações para a demo (até 20 min)

- **Autenticação com API key**: middleware que valida `Authorization: Bearer <token>`
- **Rate limiting**: usar `slowapi` para limitar requests por IP
- **Persistência de conversas**: integrar com Supabase (do Tema 2) para guardar histórico
- **HTTPS**: rodar Caddy ou Nginx reverso na VPS com cert do Let's Encrypt
- **Auto-deploy**: GitHub Action (do Tema 3) que faz `docker compose up -d` na VPS via SSH
