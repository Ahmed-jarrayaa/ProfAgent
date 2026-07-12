from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class ChatMessageRequest(BaseModel):
    user_id: UUID
    message: str
    conversation_id: Optional[UUID] = None
    chapter_id: Optional[int] = None  # pour filtrer la recherche sur un chapitre précis (optionnel)


class Citation(BaseModel):
    chunk_id: UUID
    chapter_title: str
    page_number: Optional[int] = None
    excerpt: str  # court extrait du chunk cité


class ChatMessageResponse(BaseModel):
    conversation_id: UUID
    message_id: UUID
    answer: str
    citations: list[Citation]