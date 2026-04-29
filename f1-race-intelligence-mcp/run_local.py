"""
run_local.py — PitWallAI local entry point.

Usage:
    python run_local.py [--host 127.0.0.1] [--port 8000] [--reload]

Prerequisites:
    pip install -r requirements.txt
    cp .env.example .env
    # Add at least one API key to .env:
    #   GROQ_API_KEY=...        (free at console.groq.com — recommended)
    #   TOGETHER_API_KEY=...    (fallback)
    #   HUGGINGFACE_API_KEY=... (optional fallback)

Optional — ingest FIA regulation PDFs:
    Place PDFs in ./data/regulations/
    python -m rag.ingestion

Optional — enable Arize Phoenix tracing:
    pip install arize-phoenix
    python -m phoenix.server.main   # separate terminal
    Set PHOENIX_ENABLED=true in .env
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def _ensure_data_dirs() -> None:
    for d in ["./data/chroma", "./data/fastf1_cache", "./data/regulations"]:
        Path(d).mkdir(parents=True, exist_ok=True)


def _check_providers() -> None:
    """Warn clearly if no LLM provider key is configured."""
    from mcp_server.config import settings

    configured = []
    if settings.groq_api_key:
        configured.append("Groq")
    if settings.together_api_key:
        configured.append("Together AI")
    if settings.huggingface_api_key:
        configured.append("HuggingFace")

    if not configured:
        print(
            "\n  ERROR: No LLM provider API keys found.\n"
            "  Add at least one key to your .env file:\n\n"
            "    GROQ_API_KEY=...        # free at https://console.groq.com\n"
            "    TOGETHER_API_KEY=...    # https://api.together.xyz\n"
            "    HUGGINGFACE_API_KEY=... # https://huggingface.co/settings/tokens\n"
        )
        sys.exit(1)

    priority = [p.strip() for p in settings.provider_priority.split(",")]
    print(f"  LLM providers configured: {', '.join(configured)}")
    print(f"  Failover order: {' → '.join(priority)}")


def _print_banner(host: str, port: int) -> None:
    print(
        f"""
╔══════════════════════════════════════════════════════════╗
║          PitWallAI — F1 Strategy Intelligence MCP        ║
║          Groq · Together AI · HuggingFace                ║
╠══════════════════════════════════════════════════════════╣
║  MCP Server  →  http://{host}:{port}
║  Health      →  http://{host}:{port}/health
║  API Docs    →  http://{host}:{port}/docs
║  Metrics     →  http://{host}:{port}/metrics
╚══════════════════════════════════════════════════════════╝
"""
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="PitWallAI local MCP server")
    parser.add_argument("--host", default=os.getenv("MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT", "8000")))
    parser.add_argument("--reload", action="store_true", help="Auto-reload on code changes")
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["debug", "info", "warning", "error"],
    )
    args = parser.parse_args()

    logging.basicConfig(level=args.log_level.upper())

    print("\nPitWallAI — starting up...")
    _ensure_data_dirs()
    _check_providers()
    _print_banner(args.host, args.port)

    import uvicorn

    uvicorn.run(
        "mcp_server.server:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()
