from fastapi import APIRouter, HTTPException

from app.schemas import ChatMessageRequest, ChatMessageResponse
from app.services.chat_service import handle_chat_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message", response_model=ChatMessageResponse)
def send_message(payload: ChatMessageRequest):
    try:
        result = handle_chat_message(
            user_id=payload.user_id,
            message=payload.message,
            conversation_id=payload.conversation_id,
            chapter_id=payload.chapter_id,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))