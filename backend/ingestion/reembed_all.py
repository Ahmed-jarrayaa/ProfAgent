"""
Recalcule les embeddings de TOUS les chunks déjà en base avec le modèle Gemini actuel,
pour corriger un mélange d'espaces vectoriels (ex: chunks embeddés avec Voyage AI puis Gemini).

Usage:
    python -m ingestion.reembed_all
"""

import psycopg2.extras
from ingestion.db import get_connection
from ingestion.embeddings import embed_documents

BATCH_SIZE = 10  # nombre de chunks envoyés par appel à l'API d'embeddings


def reembed_all():
    conn = get_connection()
    conn.autocommit = False
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    try:
        cur.execute("SELECT id, content FROM document_chunks ORDER BY document_id, chunk_index")
        rows = cur.fetchall()
        print(f"{len(rows)} chunk(s) à ré-encoder.")

        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i:i + BATCH_SIZE]
            texts = [r["content"] for r in batch]

            print(f"  Batch {i // BATCH_SIZE + 1} ({len(batch)} chunks)...")
            embeddings = embed_documents(texts)

            for row, embedding in zip(batch, embeddings):
                cur.execute(
                    "UPDATE document_chunks SET embedding = %s WHERE id = %s",
                    (embedding, row["id"]),
                )

            conn.commit()

        print("Terminé : tous les chunks utilisent maintenant les mêmes embeddings (Gemini).")

    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    reembed_all()