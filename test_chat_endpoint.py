#!/usr/bin/env python3
"""
Test script para o endpoint /chat com retry exponencial.

Como rodar:
    export ANTHROPIC_API_KEY="sua_chave"
    uvicorn main_api:app --reload --port 8000
    # em outro terminal:
    python3 test_chat_endpoint.py
"""

import httpx
import json
import sys

BASE_URL = "http://localhost:8000"


def test_health_check() -> None:
    """Testa o health check do root endpoint."""
    print("\n=== TEST: GET / (Health Check) ===")

    with httpx.Client(timeout=10.0) as client:
        response = client.get(f"{BASE_URL}/")
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
        else:
            print(f"Erro: {response.text}")


def test_chat_sync() -> None:
    """Testa o endpoint /chat (request/response síncrono)."""
    print("\n=== TEST: POST /chat (Síncrono com Retry) ===")

    payload = {"message": "Qual é o capital da França?"}
    print(f"Enviando: {json.dumps(payload, ensure_ascii=False)}")

    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{BASE_URL}/chat", json=payload)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Resposta:\n  reply: {data.get('reply', 'N/A')[:150]}...")
            print(f"  model: {data.get('model', 'N/A')}")
        else:
            print(f"Erro: {response.text}")


def test_chat_stream() -> None:
    """Testa o endpoint /chat/stream (streaming via Server-Sent Events)."""
    print("\n=== TEST: POST /chat/stream (Streaming) ===")

    payload = {"message": "Escreva um haiku sobre programação"}
    print(f"Enviando: {json.dumps(payload, ensure_ascii=False)}")

    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{BASE_URL}/chat/stream", json=payload)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            print("Resposta (streaming):")
            for line in response.iter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    try:
                        data = json.loads(data_str)
                        if "text" in data:
                            print(data["text"], end="", flush=True)
                        elif "error" in data:
                            print(f"\n[ERRO] {data['error']}")
                    except json.JSONDecodeError:
                        pass
            print()
        else:
            print(f"Erro: {response.text}")


def test_chat_with_tools() -> None:
    """Testa o endpoint /chat/tools (com tool use)."""
    print("\n=== TEST: POST /chat/tools (Com Tool Use) ===")

    payload = {"message": "Qual é o clima em São Paulo agora?"}
    print(f"Enviando: {json.dumps(payload, ensure_ascii=False)}")

    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{BASE_URL}/chat/tools", json=payload)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Resposta: {json.dumps(data, ensure_ascii=False, indent=2)}")
        else:
            print(f"Erro: {response.text}")


def test_chat_batch() -> None:
    """Testa o endpoint /chat/batch (múltiplas mensagens)."""
    print("\n=== TEST: POST /chat/batch (Batch) ===")

    payload = {
        "messages": [
            "O que é Python?",
            "O que é FastAPI?",
            "Como usar retry em APIs?"
        ]
    }
    print(f"Enviando {len(payload['messages'])} mensagens...")

    with httpx.Client(timeout=60.0) as client:
        response = client.post(f"{BASE_URL}/chat/batch", json=payload)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Respostas ({len(data['replies'])} total):")
            for i, reply in enumerate(data["replies"], 1):
                print(f"  {i}. {reply[:100]}...")
        else:
            print(f"Erro: {response.text}")


if __name__ == "__main__":
    print("Claude Chat API - Integration Tests")
    print(f"Base URL: {BASE_URL}")
    print("=" * 60)

    try:
        test_health_check()
        test_chat_sync()
        test_chat_stream()
        test_chat_with_tools()
        test_chat_batch()
        print("\n✓ Todos os testes completados!")
    except (httpx.ConnectError, ConnectionError):
        print(f"\n✗ Erro: Não foi possível conectar a {BASE_URL}")
        print("\nCertifique-se de que o servidor está rodando:")
        print("  export ANTHROPIC_API_KEY='sua_chave'")
        print("  uvicorn main_api:app --reload --port 8000")
        sys.exit(1)
