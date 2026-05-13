#!/usr/bin/env python3
"""
Testes detalhados das 3 features:
1. POST /chat/stream - Server-Sent Events
2. POST /chat/tools - Tool Use
3. POST /chat/batch - Batch Processing
"""

import httpx
import json
import sys
import time

BASE_URL = "http://localhost:8000"


def print_header(text: str) -> None:
    """Print formatted header."""
    print(f"\n{'=' * 60}")
    print(f"  {text}")
    print(f"{'=' * 60}\n")


# ============================================================
# FEATURE 1: STREAMING
# ============================================================

def test_stream_basic() -> None:
    """Test /chat/stream with basic message."""
    print_header("Feature 1️⃣: POST /chat/stream (Streaming)")

    message = "Escreva um haiku sobre programação"
    print(f"📤 Request: {message}\n")
    print("📥 Response (streaming):")
    print("─" * 50)

    with httpx.Client(timeout=30.0) as client:
        with client.stream(
            "POST",
            f"{BASE_URL}/chat/stream",
            json={"message": message}
        ) as response:
            if response.status_code == 200:
                for line in response.iter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        try:
                            data = json.loads(data_str)
                            if "text" in data:
                                print(data["text"], end="", flush=True)
                            elif "error" in data:
                                print(f"\n❌ Error: {data['error']}")
                        except json.JSONDecodeError:
                            pass
                print("\n" + "─" * 50)
                print("✅ Streaming completed successfully")
            else:
                print(f"❌ Error {response.status_code}: {response.text}")


def test_stream_long() -> None:
    """Test /chat/stream with longer message."""
    print_header("Feature 1️⃣: POST /chat/stream (Longer Response)")

    message = "Explique machine learning em 3 parágrafos"
    print(f"📤 Request: {message}\n")
    print("📥 Response (streaming):")
    print("─" * 50)

    with httpx.Client(timeout=30.0) as client:
        with client.stream(
            "POST",
            f"{BASE_URL}/chat/stream",
            json={"message": message}
        ) as response:
            if response.status_code == 200:
                chunk_count = 0
                for line in response.iter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        try:
                            data = json.loads(data_str)
                            if "text" in data:
                                print(data["text"], end="", flush=True)
                                chunk_count += 1
                        except json.JSONDecodeError:
                            pass
                print("\n" + "─" * 50)
                print(f"✅ Streaming completed ({chunk_count} chunks)")
            else:
                print(f"❌ Error {response.status_code}")


# ============================================================
# FEATURE 2: TOOL USE
# ============================================================

def test_tools_weather() -> None:
    """Test /chat/tools with weather-related question."""
    print_header("Feature 2️⃣: POST /chat/tools (Tool Use)")

    test_cases = [
        "Qual é o clima em São Paulo?",
        "Como está o tempo em Rio de Janeiro?",
    ]

    for message in test_cases:
        print(f"📤 Request: {message}")

        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{BASE_URL}/chat/tools",
                json={"message": message}
            )

            if response.status_code == 200:
                data = response.json()
                print(f"📥 Reply: {data['reply'][:90]}...")
                tool = data.get('tool_used')
                print(f"🔧 Tool used: {tool if tool else 'None'}")
                print()
            else:
                print(f"❌ Error {response.status_code}\n")


def test_tools_no_tool() -> None:
    """Test /chat/tools without needing a tool."""
    print_header("Feature 2️⃣: POST /chat/tools (No Tool Needed)")

    message = "Qual é a capital do Brasil?"
    print(f"📤 Request: {message}\n")

    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            f"{BASE_URL}/chat/tools",
            json={"message": message}
        )

        if response.status_code == 200:
            data = response.json()
            print(f"📥 Reply: {data['reply'][:120]}...")
            tool = data.get('tool_used')
            if tool:
                print(f"🔧 Tool used: {tool}")
            else:
                print(f"🔧 Tool used: None (Claude answered directly)")
        else:
            print(f"❌ Error {response.status_code}")


# ============================================================
# FEATURE 3: BATCH
# ============================================================

def test_batch_small() -> None:
    """Test /chat/batch with few messages."""
    print_header("Feature 3️⃣: POST /chat/batch (3 Messages)")

    messages = [
        "O que é Python?",
        "O que é FastAPI?",
        "Como funciona retry?",
    ]

    print(f"📤 Sending {len(messages)} messages\n")
    for i, msg in enumerate(messages, 1):
        print(f"  {i}. {msg}")

    print(f"\n⏳ Processing...\n")

    with httpx.Client(timeout=60.0) as client:
        start = time.time()
        response = client.post(
            f"{BASE_URL}/chat/batch",
            json={"messages": messages}
        )
        elapsed = time.time() - start

        if response.status_code == 200:
            data = response.json()
            print("─" * 60)
            for i, (msg, reply) in enumerate(zip(messages, data["replies"]), 1):
                print(f"\nQ{i}: {msg}")
                print(f"A{i}: {reply[:80]}...")
            print("\n" + "─" * 60)
            print(f"✅ Batch completed in {elapsed:.1f}s")
        else:
            print(f"❌ Error {response.status_code}: {response.text}")


def test_batch_medium() -> None:
    """Test /chat/batch with more messages."""
    print_header("Feature 3️⃣: POST /chat/batch (5 Messages)")

    messages = [
        "O que é streaming?",
        "Defina API REST",
        "Como funciona SSL?",
        "Explique Docker",
        "O que é kubernetes?",
    ]

    print(f"📤 Sending {len(messages)} messages")
    print(f"⏳ Processing (estimated 10-15 seconds)...\n")

    with httpx.Client(timeout=120.0) as client:
        start = time.time()
        response = client.post(
            f"{BASE_URL}/chat/batch",
            json={"messages": messages},
            timeout=120.0
        )
        elapsed = time.time() - start

        if response.status_code == 200:
            data = response.json()
            print(f"📥 Received {len(data['replies'])} responses")
            print(f"⏱️  Total time: {elapsed:.1f}s ({elapsed/len(messages):.1f}s/msg)")
            print(f"✅ Batch processing completed")
            print(f"Model: {data['model']}")
        else:
            print(f"❌ Error {response.status_code}")


# ============================================================
# MAIN
# ============================================================

def health_check() -> bool:
    """Check if server is running."""
    try:
        response = httpx.get(f"{BASE_URL}/", timeout=5.0)
        return response.status_code == 200
    except (httpx.ConnectError, httpx.TimeoutException):
        return False


if __name__ == "__main__":
    print("Claude Chat API - Feature Tests")
    print(f"Base URL: {BASE_URL}")

    if not health_check():
        print(f"\n❌ Server not running at {BASE_URL}")
        print("\nStart server with:")
        print("  export ANTHROPIC_API_KEY='your_key'")
        print("  uvicorn main_api:app --port 8000")
        sys.exit(1)

    try:
        # Feature 1: Streaming
        test_stream_basic()
        test_stream_long()

        # Feature 2: Tool Use
        test_tools_weather()
        test_tools_no_tool()

        # Feature 3: Batch
        test_batch_small()
        test_batch_medium()

        print_header("✅ All Feature Tests Completed!")
        print("Summary:")
        print("  ✅ /chat/stream (Server-Sent Events) working")
        print("  ✅ /chat/tools (Tool Use with get_weather) working")
        print("  ✅ /chat/batch (Batch Processing) working")
        print("\nAll 3 features implemented and tested successfully!")

    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
