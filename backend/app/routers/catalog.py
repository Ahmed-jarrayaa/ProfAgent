from fastapi import APIRouter
from app.db import get_connection, get_dict_cursor

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/chapters")
def list_chapters():
    """Retourne tous les chapitres ayant du contenu indexé, groupés par niveau/matière."""
    conn = get_connection()
    cur = get_dict_cursor(conn)
    try:
        cur.execute(
            """
            SELECT DISTINCT c.id AS chapter_id, c.title AS chapter_title,
                   l.code AS level_code, l.name AS level_name, l.order_index AS level_order_index,
                   s.code AS subject_code, s.name AS subject_name,
                   c.order_index
            FROM chapters c
            JOIN levels l ON l.id = c.level_id
            JOIN subjects s ON s.id = c.subject_id
            JOIN documents d ON d.chapter_id = c.id AND d.status = 'indexed'
            ORDER BY l.order_index, s.name, c.order_index
            """
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()