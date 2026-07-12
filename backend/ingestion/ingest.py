"""
Script principal d'ingestion d'un manuel PDF.

Usage:
    python -m ingestion.ingest ingestion/manifest.example.json
"""

import sys
import json
import os

from ingestion.pdf_to_images import render_pages_as_png
from ingestion.transcribe import transcribe_pages
from ingestion.chunker import chunk_chapter_pages
from ingestion.embeddings import embed_documents
from ingestion.db import (
    get_connection,
    get_or_create_level,
    get_or_create_subject,
    get_or_create_chapter,
    create_document,
    mark_document_indexed,
    insert_chunks,
)


def ingest_manifest(manifest_path: str):
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    pdf_path = manifest["pdf_path"]
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF introuvable : {pdf_path}")

    conn = get_connection()
    conn.autocommit = False
    cur = conn.cursor()

    try:
        level_id = get_or_create_level(cur, manifest["level_code"], manifest["level_name"])
        subject_id = get_or_create_subject(cur, manifest["subject_code"], manifest["subject_name"])

        for order_index, chapter in enumerate(manifest["chapters"]):
            print(f"--- Chapitre : {chapter['title']} ---")

            chapter_id = get_or_create_chapter(
                cur, level_id, subject_id, chapter["title"], order_index
            )

            page_start, page_end = chapter["page_start"], chapter["page_end"]
            page_count = page_end - page_start + 1

            print(f"  Rendu de {page_count} page(s) en images...")
            images = render_pages_as_png(pdf_path, page_start, page_end)

            print("  Transcription via Claude (vision)...")
            pages_text = transcribe_pages(images, page_start)

            if not pages_text:
                print("  Aucun contenu exploitable trouvé, chapitre ignoré.")
                continue

            print("  Découpage en chunks sémantiques...")
            chunks = chunk_chapter_pages(pages_text)
            print(f"  {len(chunks)} chunk(s) généré(s).")

            document_id = create_document(
                cur,
                chapter_id=chapter_id,
                title=chapter["title"],
                original_filename=os.path.basename(pdf_path),
                storage_path=pdf_path,
                page_count=page_count,
            )

            print("  Génération des embeddings (Voyage AI)...")
            embeddings = embed_documents([c["content"] for c in chunks])

            insert_chunks(cur, document_id, chunks, embeddings)
            mark_document_indexed(cur, document_id)

            conn.commit()
            print(f"  Chapitre indexé avec succès (document_id={document_id}).")

    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m ingestion.ingest <chemin_vers_manifest.json>")
        sys.exit(1)

    ingest_manifest(sys.argv[1])
