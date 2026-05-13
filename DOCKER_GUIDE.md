# Docker Guide — Claude Chat API

Guia completo para construir e rodar a aplicação em contêineres Docker.

---

## 📋 Pré-requisitos

```bash
docker --version        # >= 20.10
docker compose --version  # >= 2.0
```

---

## 🏗️ Dockerfile Multi-Stage Otimizado

### Estrutura

```
Stage 1: BUILDER (~300MB durante build)
├─ Python 3.13-slim
├─ build-essential
├─ pip install deps
└─ Resultado: /app/deps isolado

Stage 2: RUNTIME (~150MB final)
├─ Python 3.13-slim base
├─ Copia deps do builder
├─ Código main_api.py
├─ Usuário non-root (apiuser:1000)
├─ Healthcheck nativo
└─ CMD: uvicorn 4 workers
```

### Vantagens

✅ **Imagem compacta** (~150MB, não 500MB)  
✅ **Segura** (non-root user)  
✅ **Production-ready** (4 workers, healthcheck)  
✅ **Otimizada** (layer caching)  

### Build

```bash
# Build simples
docker build -t claude-chat-api:latest .

# Build com args customizados
docker build -t claude-chat-api:v1.0 \
  --build-arg PYTHON_VERSION=3.13 \
  --build-arg API_PORT=8000 \
  .

# Verificar imagem
docker images | grep claude-chat-api
```

---

## 🐳 Docker Compose

### Configuração Completa

```yaml
version: '3.9'

services:
  api:
    build: .
    image: claude-chat-api:latest
    container_name: claude-chat-api
    restart: unless-stopped            # ✅ Auto-restart
    ports:
      - "8000:8000"                    # ✅ Porta exposta
    env_file:
      - .env                            # ✅ Vars do .env
    healthcheck:                        # ✅ Healthcheck nativo
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 10s
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
```

### Comandos Principais

```bash
# ========== INICIAR ==========
docker compose up --build              # foreground com build
docker compose up -d --build           # background (daemon)

# ========== MONITORAR ==========
docker compose ps                      # lista containers
docker compose logs -f api             # logs em tempo real
docker compose logs -f api --tail=50   # últimas 50 linhas

# ========== PARAR ==========
docker compose stop                    # para (não remove)
docker compose down                    # para + remove
docker compose down -v                 # remove tudo, including volumes

# ========== OUTROS ==========
docker compose exec api sh             # shell interativo
docker compose restart api             # reinicia container
```

---

## 🏥 Healthcheck Nativo

### Como Funciona

O Docker verifica a cada 30s se a API está respondendo:

```bash
python -c "import urllib.request; \
           urllib.request.urlopen('http://localhost:8000/', timeout=2)"
```

**Status possíveis**:
- `healthy` ✅ — API respondendo
- `unhealthy` ❌ — Não responde
- `starting` ⏳ — Aguardando (10s)

### Verificar Status

```bash
docker ps
# STATUS: Up 5 minutes (healthy)

docker inspect claude-chat-api | grep -A 5 '"Health"'
```

---

## 🔄 Restart: unless-stopped

### O Que Significa

| Cenário | Resultado |
|---------|-----------|
| Container crasha | ✅ Reinicia |
| Docker daemon reinicia | ✅ Reinicia |
| Servidor reboot | ✅ Reinicia |
| `docker compose stop` | ❌ Não reinicia |
| `docker compose down` | ❌ Para e remove |

**Melhor para produção** — sobrevive a reboots automaticamente.

---

## 📦 Variáveis do .env

### Arquivo .env

```bash
ANTHROPIC_API_KEY=sk-ant-api03-...
LOG_LEVEL=info
```

### Segurança

```bash
# ✅ Adicionar ao .gitignore
echo ".env" >> .gitignore
git add .gitignore
git commit -m "Add .env to .gitignore"

# ✅ Verificar que .env não é versionado
git ls-files | grep .env  # Não deve aparecer

# ❌ Nunca faça
git add .env  # Expõe secrets!
```

### No Código

```python
import os

api_key = os.environ.get("ANTHROPIC_API_KEY")
if not api_key:
    raise ValueError("ANTHROPIC_API_KEY não definida!")
```

---

## 🚀 Rodar em Produção

### Passo a Passo

```bash
# 1. Build
docker compose build

# 2. Start em background
docker compose up -d

# 3. Verificar saúde
docker compose ps
docker compose logs api

# 4. Testar endpoint
curl -s http://localhost:8000/ | jq .

# 5. Monitorar
docker stats claude-chat-api
```

### Verificações

```bash
# Container rodando?
docker ps | grep claude-chat-api

# Healthy?
docker inspect claude-chat-api | grep '"Status"'

# Porta aberta?
lsof -i :8000

# Variáveis carregadas?
docker compose exec api sh -c 'echo $ANTHROPIC_API_KEY'

# Logs limpios?
docker compose logs api | tail -20
```

---

## 🔍 Troubleshooting

### Container não sobe

```bash
# Ver erro
docker compose logs api

# Rebuild sem cache
docker compose build --no-cache

# Tentar novamente
docker compose up -d
```

### Porta 8000 em uso

```bash
# Ver processo
lsof -i :8000

# Matar processo
kill -9 <PID>

# Ou mudar porta no docker-compose.yml:
ports:
  - "8001:8000"
```

### API não responde

```bash
# Testar dentro do container
docker compose exec api curl -s http://localhost:8000/

# Ver logs
docker compose logs api | grep -i error

# Reiniciar
docker compose restart api
```

### Variáveis não carregadas

```bash
# Verificar .env existe
ls -la .env

# Verificar conteúdo
cat .env

# Forçar reload
docker compose down
docker compose up -d --build
```

---

## 📊 Monitoramento

### Stats em Tempo Real

```bash
docker stats claude-chat-api

# Saída:
# CONTAINER CPU % MEM / LIMIT MEM %
# claude-ch 0.05% 150MiB / 1GiB   15%
```

### Logs

```bash
# Follow (tempo real)
docker compose logs -f api

# Com timestamp
docker compose logs -f --timestamps api

# Grep para erros
docker compose logs api | grep ERROR

# Últimas 100 linhas
docker compose logs api --tail=100

# Desde 10 minutos atrás
docker compose logs api --since 10m
```

---

## 🔐 Segurança

### Configurado

- [x] Non-root user (apiuser:1000)
- [x] Python slim (menos vulns)
- [x] .env no .gitignore
- [x] Resource limits (2 CPUs, 1GB RAM)
- [x] Restart policy segura

### Production Extras

```yaml
# Adicionar ao docker-compose.yml:
security_opt:
  - no-new-privileges:true
read_only: true
cap_drop:
  - ALL
```

---

## ✅ Checklist

- [x] Dockerfile multi-stage
- [x] Python 3.13-slim
- [x] 4 workers uvicorn
- [x] Healthcheck nativo
- [x] docker-compose.yml
- [x] Porta 8000
- [x] .env carregado
- [x] restart: unless-stopped
- [x] Resource limits
- [x] Logging

---

## 📚 Referência Rápida

```bash
# Build
docker compose build

# Up
docker compose up -d

# Logs
docker compose logs -f api

# Status
docker compose ps

# Restart
docker compose restart api

# Stop
docker compose stop

# Down
docker compose down
```
