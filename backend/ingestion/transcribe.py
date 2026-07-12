"""Transcrit des images de pages PDF en texte structuré (Markdown + LaTeX) via Google Gemini (gratuit)."""

import time
from google import genai
from google.genai import types
from ingestion.config import settings

client = genai.Client(api_key=settings.GOOGLE_API_KEY)

TRANSCRIPTION_PROMPT = """Tu transcris fidèlement le contenu de cette page de manuel scolaire tunisien (mathématiques).

Règles :
- Restitue TOUT le texte de la page, dans l'ordre de lecture naturel, dans SA LANGUE D'ORIGINE
  (si la page est en arabe, transcris en arabe ; si elle est en français, transcris en français —
  ne traduis JAMAIS le texte, garde exactement sa langue d'origine).
- Toutes les formules mathématiques doivent être écrites en LaTeX : utilise $...$ pour les formules en ligne et $$...$$ pour les formules en bloc, quelle que soit la langue du texte environnant.
- Conserve la structure : titres de sections avec "## ", sous-sections avec "### ".
- Si un exercice apparaît, marque-le avec "#### Exercice" suivi de son énoncé (garde ce marqueur en français même si le contenu est en arabe, pour faciliter le traitement automatique).
- Si une correction/solution apparaît, marque-la avec "#### Correction".
- Si un exemple ou une définition apparaît, indique-le explicitement (ex: "**Définition.**", "**Exemple.**").
- N'ajoute AUCUN commentaire, résumé ou explication de ta part : uniquement la transcription fidèle.
- Si la page ne contient rien d'exploitable (page blanche, couverture), réponds exactement : [PAGE_VIDE]
"""


def transcribe_page(image_bytes: bytes, max_retries: int = 7) -> str:
    image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/png")

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[TRANSCRIPTION_PROMPT, image_part],
            )

            if response.text is not None:
                return response.text.strip()

            # response.text est None : la page a été bloquée ou la réponse est vide.
            # On inspecte pourquoi, on log, et on traite la page comme vide plutôt que de planter.
            finish_reason = None
            if response.candidates:
                finish_reason = getattr(response.candidates[0], "finish_reason", None)
            print(f"    Réponse vide de Gemini (finish_reason={finish_reason}), page ignorée.")
            return "[PAGE_VIDE]"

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
                print(f"    Serveur surchargé ou limite atteinte, nouvelle tentative dans {wait_time:.0f}s...")
                time.sleep(wait_time)
            else:
                raise

    raise RuntimeError("Échec de la transcription après plusieurs tentatives (limite de débit).")


def transcribe_pages(images: list[bytes], page_start: int) -> list[tuple[int, str]]:
    """
    Transcrit une liste d'images page par page.
    Retourne une liste de (numero_de_page, texte_transcrit), en ignorant les pages vides.
    page_start = numéro (1-indexé) de la première page de la liste, pour reconstituer
    le vrai numéro de page dans le PDF original.
    """
    results = []
    for offset, image_bytes in enumerate(images):
        page_number = page_start + offset
        print(f"    Page {page_number}...")
        text = transcribe_page(image_bytes)
        if text != "[PAGE_VIDE]":
            results.append((page_number, text))

        # Respecte la limite de débit du tier gratuit Gemini entre chaque page
        time.sleep(settings.GEMINI_DELAY_SECONDS)

    return results