"""
Génère les exercices en lot pour TOUS les chapitres déjà indexés,
en sautant automatiquement ceux qui ont déjà des exercices générés.

Usage:
    python -m ingestion.generate_all_exercises
    python -m ingestion.generate_all_exercises --force   # régénère même les chapitres déjà traités
"""

import sys
import time

from ingestion.config import settings
from ingestion.exercises_db import list_indexed_chapters
from ingestion.generate_exercises import generate_exercises_for_chapter

DELAY_BETWEEN_CHAPTERS_SECONDS = 8  # petite pause pour respecter le débit gratuit de Gemini


def generate_all(force: bool = False):
    chapters = list_indexed_chapters()

    if not chapters:
        print("Aucun chapitre indexé trouvé. Lancez d'abord l'ingestion des PDF.")
        return

    print(f"{len(chapters)} chapitre(s) indexé(s) trouvé(s).\n")

    for chapter in chapters:
        chapter_id = chapter["chapter_id"]
        title = chapter["title"]
        nb_existing = chapter["nb_exercises"]

        if nb_existing > 0 and not force:
            print(f"[Chapitre {chapter_id}] '{title}' — {nb_existing} exercice(s) déjà présents, ignoré.")
            continue

        print(f"[Chapitre {chapter_id}] '{title}' — génération en cours...")
        try:
            generate_exercises_for_chapter(chapter_id)
        except Exception as e:
            print(f"  ERREUR sur ce chapitre : {e}")
            print("  On continue avec le chapitre suivant.\n")
            continue

        time.sleep(DELAY_BETWEEN_CHAPTERS_SECONDS)

    print("\nTerminé pour tous les chapitres.")


if __name__ == "__main__":
    force = "--force" in sys.argv
    generate_all(force=force)