"""Recherche des chunks les plus pertinents pour une question donnée (RAG)."""

from app.db import get_connection, get_dict_cursor
from ingestion.embeddings import embed_query

TOP_K = 5


def search_relevant_chunks(question: str, chapter_id: int | None = None) -> list[dict]:
    """
    Retourne les TOP_K chunks les plus proches sémantiquement de la question,
    avec leur chapitre d'origine et leur numéro de page (pour la citation).
    Si chapter_id est fourni, la recherche est restreinte à ce chapitre.
    """
    query_embedding = embed_query(question)

    conn = get_connection()
    cur = get_dict_cursor(conn)
    try:
        if chapter_id is not None:
            cur.execute(
                """
                SELECT dc.id AS chunk_id, dc.content, dc.page_number,
                       c.id AS chapter_id, c.title AS chapter_title,
                       dc.embedding <=> %s::vector AS distance
                FROM document_chunks dc
                JOIN documents d ON d.id = dc.document_id
                JOIN chapters c ON c.id = d.chapter_id
                WHERE c.id = %s
                ORDER BY distance ASC
                LIMIT %s
                """,
                (query_embedding, chapter_id, TOP_K),
            )
        else:
            cur.execute(
                """
                SELECT dc.id AS chunk_id, dc.content, dc.page_number,
                       c.id AS chapter_id, c.title AS chapter_title,
                       dc.embedding <=> %s::vector AS distance
                FROM document_chunks dc
                JOIN documents d ON d.id = dc.document_id
                JOIN chapters c ON c.id = d.chapter_id
                ORDER BY distance ASC
                LIMIT %s
                """,
                (query_embedding, TOP_K),
            )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()