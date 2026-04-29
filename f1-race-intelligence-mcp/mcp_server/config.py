"""MCP Server configuration — API-backed model providers (Groq / Together AI / HuggingFace)."""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # ── Server ────────────────────────────────────────────────────────────────
    host: str = Field(default="127.0.0.1", env="MCP_HOST")
    port: int = Field(default=8000, env="MCP_PORT")
    debug: bool = Field(default=False, env="MCP_DEBUG")

    # ── OpenF1 ────────────────────────────────────────────────────────────────
    openf1_base_url: str = Field(
        default="https://api.openf1.org/v1", env="OPENF1_BASE_URL"
    )
    openf1_timeout: int = Field(default=30, env="OPENF1_TIMEOUT")

    # ── Model provider API keys ───────────────────────────────────────────────
    groq_api_key: str = Field(default="", env="GROQ_API_KEY")
    together_api_key: str = Field(default="", env="TOGETHER_API_KEY")
    huggingface_api_key: str = Field(default="", env="HUGGINGFACE_API_KEY")

    # ── Per-agent model assignments (provider::model_id) ─────────────────────
    # Format: "<provider>::<model_id>"  provider = groq | together | huggingface
    telemetry_model: str = Field(
        default="groq::deepseek-r1-distill-llama-70b", env="TELEMETRY_MODEL"
    )
    strategy_model: str = Field(
        default="groq::llama-3.1-70b-versatile", env="STRATEGY_MODEL"
    )
    opponent_model: str = Field(
        default="groq::qwen-qwq-32b", env="OPPONENT_MODEL"
    )
    event_model: str = Field(
        default="groq::mixtral-8x7b-32768", env="EVENT_MODEL"
    )
    engineer_model: str = Field(
        default="groq::gemma2-9b-it", env="ENGINEER_MODEL"
    )

    # ── Provider failover order ───────────────────────────────────────────────
    # Comma-separated list: first available provider with a key is used
    provider_priority: str = Field(
        default="groq,together,huggingface", env="PROVIDER_PRIORITY"
    )

    # ── Together AI model IDs (fallback) ─────────────────────────────────────
    together_telemetry_model: str = Field(
        default="deepseek-ai/DeepSeek-R1", env="TOGETHER_TELEMETRY_MODEL"
    )
    together_strategy_model: str = Field(
        default="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
        env="TOGETHER_STRATEGY_MODEL",
    )
    together_opponent_model: str = Field(
        default="Qwen/Qwen2.5-72B-Instruct-Turbo", env="TOGETHER_OPPONENT_MODEL"
    )
    together_event_model: str = Field(
        default="mistralai/Mixtral-8x7B-Instruct-v0.1", env="TOGETHER_EVENT_MODEL"
    )
    together_engineer_model: str = Field(
        default="google/gemma-2-9b-it", env="TOGETHER_ENGINEER_MODEL"
    )

    # ── HuggingFace model IDs (optional fallback) ─────────────────────────────
    hf_telemetry_model: str = Field(
        default="deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", env="HF_TELEMETRY_MODEL"
    )
    hf_strategy_model: str = Field(
        default="meta-llama/Llama-3.1-8B-Instruct", env="HF_STRATEGY_MODEL"
    )
    hf_opponent_model: str = Field(
        default="Qwen/Qwen2.5-7B-Instruct", env="HF_OPPONENT_MODEL"
    )
    hf_event_model: str = Field(
        default="mistralai/Mistral-7B-Instruct-v0.3", env="HF_EVENT_MODEL"
    )
    hf_engineer_model: str = Field(
        default="google/gemma-2-9b-it", env="HF_ENGINEER_MODEL"
    )

    # ── Embedded ChromaDB ─────────────────────────────────────────────────────
    chroma_persist_dir: str = Field(default="./data/chroma", env="CHROMA_PERSIST_DIR")

    # ── RAG ───────────────────────────────────────────────────────────────────
    rag_collection: str = Field(default="f1_regulations", env="RAG_COLLECTION")
    rag_top_k: int = Field(default=5, env="RAG_TOP_K")
    embedding_model: str = Field(
        default="BAAI/bge-small-en-v1.5", env="EMBEDDING_MODEL"
    )

    # ── FastF1 cache ──────────────────────────────────────────────────────────
    fastf1_cache_dir: str = Field(default="./data/fastf1_cache", env="FASTF1_CACHE_DIR")

    # ── Observability ─────────────────────────────────────────────────────────
    phoenix_enabled: bool = Field(default=False, env="PHOENIX_ENABLED")
    otlp_endpoint: str = Field(default="http://localhost:4317", env="OTLP_ENDPOINT")

    # ── Guardrails ────────────────────────────────────────────────────────────
    confidence_threshold: float = Field(default=0.65, env="CONFIDENCE_THRESHOLD")
    max_reasoning_tokens: int = Field(default=2048, env="MAX_REASONING_TOKENS")

    # ── Regulations ───────────────────────────────────────────────────────────
    regulations_dir: str = Field(default="./data/regulations", env="REGULATIONS_DIR")

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
