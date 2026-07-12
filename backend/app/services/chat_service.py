"""Service du chat RAG : recherche de contexte, génération de réponse, enregistrement de l'historique."""

import time
from uuid import UUID
from google import genai

from ingestion.config import settings
from app.db import get_connection, get_dict_cursor
from app.services.retrieval import search_relevant_chunks

client = genai.Client(api_key=settings.GOOGLE_API_KEY)

CHAT_SYSTEM_PROMPT = """Tu es un assistant pédagogique de mathématiques pour des élèves tunisiens
(niveau secondaire, algèbre et analyse). Tu réponds UNIQUEMENT à partir des extraits de cours fournis
ci-dessous. Si les extraits ne permettent pas de répondre à la question, dis-le clairement à l'élève
au lieu d'inventer une réponse.

Règles :
- Réponds dans la même langue que la question de l'élève.
- Utilise le LaTeX pour toutes les formules mathématiques ($...$ ou $$...$$).
- Sois pédagogique : explique le raisonnement, pas seulement le résultat.
- Si tu t'appuies sur un extrait précis, mentionne la page correspondante (ex: "(page 12)").

Extraits de cours disponibles :
{contexte}

Question de l'élève : {question}
"""


def _call_gemini_with_retry(prompt: str, max_retries: int = 5) -> str:
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )
            return response.text or "Désolé, je n'ai pas pu générer de réponse. Reformulez votre question ?"
        except Exception as e:
            error_str = str(e)
            is_retryable = (
                "429" in error_str or "503" in error_str
                or "RESOURCE_EXHAUSTED" in error_str or "UNAVAILABLE" in error_str
            )
            if is_retryable and attempt < max_retries - 1:
                wait_time = settings.GEMINI_DELAY_SECONDS * (2 ** attempt)
                time.sleep(wait_time)
            else:
                raise
    raise RuntimeError("Échec de l'appel à Gemini après plusieurs tentatives.")


def _get_or_create_conversation(cur, user_id: UUID, conversation_id: UUID | None, chapter_id: int | None) -> UUID:
    if conversation_id is not None:
        cur.execute("SELECT id FROM conversations WHERE id = %s AND user_id = %s", (str(conversation_id), str(user_id)))
        row = cur.fetchone()
        if row:
            return row["id"]

    cur.execute(
        "INSERT INTO conversations (user_id, chapter_id) VALUES (%s, %s) RETURNING id",
        (str(user_id), chapter_id),
    )
    return cur.fetchone()["id"]


def handle_chat_message(user_id: UUID, message: str, conversation_id: UUID | None, chapter_id: int | None) -> dict:
    # 1. Recherche des chunks pertinents
    chunks = search_relevant_chunks(message, chapter_id=chapter_id)

    if not chunks:
        contexte = "(Aucun contenu indexé trouvé pour cette question.)"
    else:
        contexte = "\n\n---\n\n".join(
            f"[Chapitre: {c['chapter_title']}, page {c['page_number']}]\n{c['content']}"
            for c in chunks
        )

    # 2. Génération de la réponse
    prompt = CHAT_SYSTEM_PROMPT.format(contexte=contexte, question=message)
    answer = _call_gemini_with_retry(prompt)

    # 3. Enregistrement en base (conversation + messages + citations)
    conn = get_connection()
    cur = get_dict_cursor(conn)
    try:
        conv_id = _get_or_create_conversation(cur, user_id, conversation_id, chapter_id)

        cur.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (%s, 'user', %s) RETURNING id",
            (str(conv_id), message),
        )
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (%s, 'assistant', %s) RETURNING id",
            (str(conv_id), answer),
        )
        assistant_message_id = cur.fetchone()["id"]

        citations = []
        for c in chunks:
            cur.execute(
                "INSERT INTO message_citations (message_id, chunk_id) VALUES (%s, %s)",
                (str(assistant_message_id), str(c["chunk_id"])),
            )
            citations.append({
                "chunk_id": c["chunk_id"],
                "chapter_title": c["chapter_title"],
                "page_number": c["page_number"],
                "excerpt": c["content"][:200],
            })

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    return {
        "conversation_id": conv_id,
        "message_id": assistant_message_id,
        "answer": answer,
        "citations": citations,
    }