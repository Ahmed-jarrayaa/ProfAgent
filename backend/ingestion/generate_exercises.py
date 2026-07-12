"""
Génère un lot d'exercices (avec corrections) pour un chapitre, basés sur son contenu indexé.
Utilise Google Gemini (gratuit).

Usage:
    python -m ingestion.generate_exercises <chapter_id>
"""

import sys
import json
import re
import time
from google import genai

from ingestion.config import settings
from ingestion.exercises_db import get_chapter_context, save_generated_exercises

client = genai.Client(api_key=settings.GOOGLE_API_KEY)

NB_FACILE = 3
NB_MOYEN = 3
NB_DIFFICILE = 2

GENERATION_PROMPT = """Tu es un professeur de mathématiques du système éducatif tunisien.
Voici le contenu intégral d'un chapitre de cours (extrait du manuel officiel) :

<cours>
{contexte}
</cours>

Génère exactement {n_facile} exercices FACILES, {n_moyen} exercices MOYENS et {n_difficile} exercices DIFFICILES,
strictement basés sur les notions présentes dans ce cours (aucune notion hors-programme).
Ecris les exercices dans la même langue que celle du cours ci-dessus (ne traduis pas).

Pour chaque exercice :
- L'énoncé doit être clair et autonome (l'élève ne voit que l'énoncé).
- La correction doit être détaillée, avec les étapes de raisonnement, pas seulement le résultat final.
- Les formules mathématiques doivent être en LaTeX ($...$ ou $$...$$).

Réponds STRICTEMENT avec un JSON valide, sans aucun texte avant ou après, au format suivant :
{{
  "exercises": [
    {{"difficulty": "facile", "statement": "...", "correction": "..."}},
    {{"difficulty": "moyen", "statement": "...", "correction": "..."}},
    {{"difficulty": "difficile", "statement": "...", "correction": "..."}}
  ]
}}
"""


def _extract_json(raw_text: str) -> dict:
    """Nettoie la réponse (retire d'éventuels ```json ... ``` autour) et parse le JSON."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def _call_gemini_with_retry(prompt: str, max_retries: int = 5) -> str:
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )
            return response.text
        except Exception as e:
            error_str = str(e)
            is_retryable = (
                "429" in error_str
                or "503" in error_str
                or "RESOURCE_EXHAUSTED" in error_str
                or "UNAVAILABLE" in error_str
                or "quota" in error_str.lower()
                or "overloaded" in error_str.lower()
            )
            if is_retryable:
                wait_time = settings.GEMINI_DELAY_SECONDS * (2 ** attempt)
                print(f"  Serveur surchargé ou limite atteinte, nouvelle tentative dans {wait_time:.0f}s...")
                time.sleep(wait_time)
            else:
                raise
    raise RuntimeError("Échec de la génération après plusieurs tentatives (limite de débit).")


def generate_exercises_for_chapter(chapter_id: int):
    print(f"Récupération du contenu du chapitre {chapter_id}...")
    context_text, chunk_ids = get_chapter_context(chapter_id)

    prompt = GENERATION_PROMPT.format(
        contexte=context_text,
        n_facile=NB_FACILE,
        n_moyen=NB_MOYEN,
        n_difficile=NB_DIFFICILE,
    )

    print("Génération des exercices via Gemini...")
    raw_text = _call_gemini_with_retry(prompt)

    try:
        parsed = _extract_json(raw_text)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Réponse de Gemini non parsable en JSON : {e}\n\nRéponse brute :\n{raw_text}"
        )

    exercises = parsed["exercises"]
    print(f"{len(exercises)} exercice(s) généré(s), enregistrement en base...")

    save_generated_exercises(chapter_id, exercises, chunk_ids)
    print("Terminé.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m ingestion.generate_exercises <chapter_id>")
        sys.exit(1)

    generate_exercises_for_chapter(int(sys.argv[1]))