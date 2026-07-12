"""Rend des plages de pages d'un PDF en images PNG (bytes) pour transcription."""

import fitz  # PyMuPDF
from ingestion.config import settings


def render_pages_as_png(pdf_path: str, page_start: int, page_end: int) -> list[bytes]:
    """
    page_start / page_end sont en numérotation 1-indexée et inclusive
    (correspond à ce que voit un humain en ouvrant le PDF).
    """
    doc = fitz.open(pdf_path)
    zoom = settings.PDF_RENDER_DPI / 72  # 72 dpi = zoom 1.0
    matrix = fitz.Matrix(zoom, zoom)

    images = []
    for page_number in range(page_start - 1, page_end):  # conversion en 0-indexé
        page = doc.load_page(page_number)
        pix = page.get_pixmap(matrix=matrix)
        images.append(pix.tobytes("png"))

    doc.close()
    return images
