"""Settings. Every value can be overridden with an environment variable (see .env.example)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

try:  # load a local .env file if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

DATA_PATH = Path(os.getenv("DATA_PATH") or ROOT / "data" / "raw" / "train.csv")
KNOWLEDGE_DIR = Path(os.getenv("KNOWLEDGE_DIR") or ROOT / "knowledge")
CORS_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

EMBEDDINGS = os.getenv("EMBEDDINGS", "fastembed")  # fastembed | hashing
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto")  # auto | gemini | groq | none
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
