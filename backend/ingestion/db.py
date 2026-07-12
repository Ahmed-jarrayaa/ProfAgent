"""Fonctions d'insertion en base pour le pipeline d'ingestion."""

import psycopg2
from psycopg2.extras import execute_values
from ingestion.config import settings


def get_connection():
    return psycopg2.connect(settings.DATABASE_URL)


def get_or_create_level(cur, code: str, name: str) -> int:
    cur.execute("SELECT id FROM levels WHERE code = %s", (code,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO levels (code, name) VALUES (%s, %s) RETURNING id",
        (code, name),
    )
    return cur.fetchone()[0]


def get_or_create_subject(cur, code: str, name: str) -> int:
    cur.execute("SELECT id FROM subjects WHERE code = %s", (code,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO subjects (code, name) VALUES (%s, %s) RETURNING id",
        (code, name),
    )
    return cur.fetchone()[0]


def get_or_create_chapter(cur, level_id: int, subject_id: int, title: str, order_index: int) -> int:
    cur.execute(
        "SELECT id FROM chapters WHERE level_id = %s AND subject_id = %s AND title = %s",
        (level_id, subject_id, title),
    )
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        """INSERT INTO chapters (level_id, subject_id, title, order_index)
           VALUES (%s, %s, %s, %s) RETURNING id""",
        (level_id, subject_id, title, order_index),
    )
    return cur.fetchone()[0]


def create_document(cur, chapter_id: int, title: str, original_filename: str, storage_path: str, page_count: int) -> str:
    cur.execute(
        """INSERT INTO documents (chapter_id, title, original_filename, storage_path, page_count, status)
           VALUES (%s, %s, %s, %s, %s, 'processing') RETURNING id""",
        (chapter_id, title, original_filename, storage_path, page_count),
    )
    return cur.fetchone()[0]


def mark_document_indexed(cur, document_id: str):
    cur.execute("UPDATE documents SET status = 'indexed' WHERE id = %s", (document_id,))


def insert_chunks(cur, document_id: str, chunks: list[dict], embeddings: list[list[float]]):
    """chunks: [{"content": str, "page_number": int}, ...], même ordre que embeddings."""
    rows = [
        (document_id, i, chunk["content"], chunk["page_number"], embeddings[i])
        for i, chunk in enumerate(chunks)
    ]
    execute_values(
        cur,
        """INSERT INTO document_chunks (document_id, chunk_index, content, page_number, embedding)
           VALUES %s""",
        rows,
        template="(%s, %s, %s, %s, %s)",
    )
