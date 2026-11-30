import os


class Settings:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./aegisot.db")
    cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")

    try:
        interval = max(0.5, float(os.getenv("SIMULATION_INTERVAL_SECONDS", "2")))
    except ValueError:
        interval = 2.0

    llm_provider = os.getenv("LLM_PROVIDER", "none").strip().lower()
    if llm_provider not in ("none", "ollama", "openai"):
        llm_provider = "none"

    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333").rstrip("/")


settings = Settings()
