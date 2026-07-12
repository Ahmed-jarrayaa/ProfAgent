from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import chat, catalog

app = FastAPI(title="AI-LearnMath API")

# Autorise le frontend Next.js (développement local) à appeler l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(catalog.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}