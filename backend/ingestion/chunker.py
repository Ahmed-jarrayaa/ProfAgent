"""Découpe le texte transcrit d'un chapitre en chunks sémantiques (par section),
en conservant le numéro de page pour la traçabilité."""

import re

MAX_CHUNK_CHARS = 2200
HEADER_PATTERN = re.compile(r"^(##|###|####)\s+.+$", re.MULTILINE)


def _split_into_sections(page_number: int, text: str) -> list[dict]:
    """Découpe le texte d'une page en sections en se basant sur les headers Markdown.
    Si aucun header n'est trouvé, la page entière forme une section."""
    matches = list(HEADER_PATTERN.finditer(text))
    if not matches:
        return [{"content": text.strip(), "page_number": page_number}]

    sections = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        if content:
            sections.append({"content": content, "page_number": page_number})
    return sections


def chunk_chapter_pages(pages: list[tuple[int, str]]) -> list[dict]:
    """
    pages: liste de (numero_page, texte_transcrit) pour un chapitre entier.
    Retourne une liste de chunks : [{"content": str, "page_number": int}, ...]
    Fusionne les petites sections consécutives jusqu'à MAX_CHUNK_CHARS,
    sans jamais couper une section en deux (pour ne pas séparer un exercice
    de sa correction, une définition de son exemple, etc.).
    """
    all_sections = []
    for page_number, text in pages:
        all_sections.extend(_split_into_sections(page_number, text))

    chunks: list[dict] = []
    buffer_content = ""
    buffer_page_number = None

    for section in all_sections:
        candidate = (buffer_content + "\n\n" + section["content"]).strip()
        if buffer_content and len(candidate) > MAX_CHUNK_CHARS:
            chunks.append({"content": buffer_content, "page_number": buffer_page_number})
            buffer_content = section["content"]
            buffer_page_number = section["page_number"]
        else:
            buffer_content = candidate
            buffer_page_number = buffer_page_number or section["page_number"]

    if buffer_content:
        chunks.append({"content": buffer_content, "page_number": buffer_page_number})

    return chunks
