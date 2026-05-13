# =====================================================================
# Dockerfile multi-stage otimizado para Claude Chat API
#
# Python 3.13-slim | FastAPI | uvicorn (4 workers)
# Tamanho final: ~150MB | Seguro | Production-ready
#
# Build:  docker build -t claude-chat-api:latest .
# Run:    docker run -p 8000:8000 --env-file .env claude-chat-api:latest
# =====================================================================

# ============================================================
# STAGE 1: BUILDER (dependências isoladas)
# ============================================================
FROM python:3.13-slim AS builder

WORKDIR /build

# Instala ferramentas de build mínimas
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Instala dependências em diretório isolado
RUN pip install --no-cache-dir \
    --upgrade pip setuptools wheel && \
    pip install --no-cache-dir \
    --target=/app/deps \
    --requirement requirements.txt


# ============================================================
# STAGE 2: RUNTIME (imagem final enxuta)
# ============================================================
FROM python:3.13-slim

# Metadados da imagem
LABEL maintainer="Claude Chat API"
LABEL description="FastAPI: streaming, tools, batch processing"
LABEL version="1.0.0"

WORKDIR /app

# Variáveis de ambiente (otimização Python)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONFAULTHANDLER=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/deps

# Copia apenas dependências do builder
COPY --from=builder --chown=1000:1000 /app/deps /app/deps

# Copia código da aplicação
COPY --chown=1000:1000 main_api.py .

# Cria usuário não-root (segurança)
RUN useradd -m -u 1000 -s /sbin/nologin apiuser && \
    chown -R apiuser:apiuser /app

# Switch para usuário não-root
USER apiuser

# Healthcheck nativo do Docker
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; \
                   urllib.request.urlopen('http://localhost:8000/', timeout=2)" || exit 1

EXPOSE 8000

# uvicorn entry point (sem --reload em produção)
# 4 workers para melhor throughput
CMD ["python", "-m", "uvicorn", \
     "main_api:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4"]
