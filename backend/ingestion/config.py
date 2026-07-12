import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    ANTHROPIC_API_KEY: str = os.environ.get("ANTHROPIC_API_KEY", "")
    GOOGLE_API_KEY: str = os.environ["GOOGLE_API_KEY"]
    VOYAGE_API_KEY: str = os.environ.get("VOYAGE_API_KEY", "")  # plus utilisé par défaut, gardé en option
    DATABASE_URL: str = os.environ["DATABASE_URL"]  # ex: postgresql://user:pass@localhost:5432/mathbot

    # Modèles
    GEMINI_MODEL: str = "gemini-flash-lite-latest"   # alias Google : quota gratuit journalier plus généreux que Flash
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"  # embeddings gratuits, même clé API que le reste
    CLAUDE_MODEL: str = "claude-sonnet-4-6"          # gardé en option si vous repassez sur Claude plus tard
    VOYAGE_MODEL: str = "voyage-4"                    # gardé en option
    EMBEDDING_DIM: int = 1024                         # doit correspondre à vector(1024) dans le schéma

    # Rendu PDF -> image
    PDF_RENDER_DPI: int = 200

    # Limitation de débit (tier gratuit Gemini Flash-Lite : ~15-30 requêtes/minute)
    GEMINI_DELAY_SECONDS: float = 5.0


settings = Settings()