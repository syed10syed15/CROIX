r"""Croix offline runtime diagnostic.

Examples (PowerShell):
    python .\scripts\offline_smoke.py
    python .\scripts\offline_smoke.py --chat
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from app.ai.provider_mesh import _ollama_native_text, provider_mesh
from app.config import settings


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chat", action="store_true", help="Run a real local chat request after the status checks.")
    args = parser.parse_args()

    status = await provider_mesh.offline_status()
    print(json.dumps(status, indent=2))

    ollama = next((r for r in status.get("runtimes", []) if r.get("id") == "ollama"), None)
    if not ollama or not ollama.get("reachable"):
        print("\nOllama is not reachable. Start Ollama and confirm http://127.0.0.1:11434/api/tags works.")
        return
    if not ollama.get("installed"):
        print(f"\nConfigured chat model is not installed. Run: ollama pull {settings.ollama_chat_model}")
        return

    print(f"\nREADY: Ollama / {settings.ollama_chat_model}")
    if args.chat:
        generation = await _ollama_native_text(
            model=settings.ollama_chat_model,
            system_prompt="You are Croix. Reply in one short sentence.",
            user_prompt="Say offline Croix is working.",
            timeout=60,
        )
        print("\nCHAT TEST:\n", generation.text)


if __name__ == "__main__":
    asyncio.run(main())
