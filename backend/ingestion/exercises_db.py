"""Fonctions d'accès à la base de données pour la génération d'exercices."""

import psycopg2.extras
from ingestion.db import get_connection  # réutilise la connexion existante


def list_indexed_chapters() -> list[dict]:
    """Retourne tous les chapitres ayant au moins un document indexé, avec leur nombre d'exercices existants."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute(
            """
            SELECT c.id AS chapter_id, c.title,
                   COUNT(DISTINCT e.id) AS nb_exercises
            FROM chapters c
            JOIN documents d ON d.chapter_id = c.id AND d.status = 'indexed'
            LEFT JOIN exercises e ON e.chapter_id = c.id
            GROUP BY c.id, c.title, c.order_index
            ORDER BY c.order_index
            """
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def get_chapter_context(chapter_id: int) -> tuple[str, list[str]]:
    """
    Récupère le contenu de tous les chunks d'un chapitre (concaténé pour servir
    de contexte à la génération) ainsi que la liste des chunk_id (pour la traçabilité).
    """
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute(
            """
            SELECT dc.id, dc.content
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            WHERE d.chapter_id = %s
            ORDER BY d.created_at, dc.chunk_index
            """,
            (chapter_id,),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    if not rows:
        raise ValueError(f"Aucun chunk indexé pour le chapitre {chapter_id}. Lancez d'abord l'ingestion du PDF.")

    context_text = "\n\n---\n\n".join(row["content"] for row in rows)
    chunk_ids = [str(row["id"]) for row in rows]
    return context_text, chunk_ids


def save_generated_exercises(chapter_id: int, exercises: list[dict], chunk_ids: list[str]):
    """
    exercises: [{"difficulty": str, "statement": str, "correction": str}, ...]
    chunk_ids: chunks du chapitre utilisés comme source (traçabilité).
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        for ex in exercises:
            cur.execute(
                """INSERT INTO exercises (chapter_id, difficulty, statement, correction)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                (chapter_id, ex["difficulty"], ex["statement"], ex["correction"]),
            )
            exercise_id = cur.fetchone()[0]

            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO exercise_sources (exercise_id, chunk_id) VALUES %s",
                [(exercise_id, chunk_id) for chunk_id in chunk_ids],
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()