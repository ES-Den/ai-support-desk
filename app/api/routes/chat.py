from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.application import ApplicationContainer
from app.api.dependencies import get_container
from app.api.errors import ApiError
from app.api.schemas.chat import ChatReplyRequest, ChatReplyResponse
from app.api.schemas.common import TokenUsageResponse
from app.api.schemas.errors import ErrorResponse
from app.services.chat_service import ChatServiceError


router = APIRouter(tags=["chat"])


@router.post(
    "/chat/reply",
    responses={
        422: {
            "model": ErrorResponse,
            "description": "Запрос не прошёл проверку.",
        },
        502: {
            "model": ErrorResponse,
            "description": "Ответ чата не получен.",
        },
    },
)
def reply_to_chat(
    payload: ChatReplyRequest,
    container: Annotated[
        ApplicationContainer,
        Depends(get_container),
    ],
) -> ChatReplyResponse:
    """Возвращает полный ответ чата без потоковой передачи."""
    try:
        result = container.chat_service.reply(
            session_id=payload.session_id,
            user_text=payload.message,
        )
    except ChatServiceError as error:
        raise ApiError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="chat_reply_failed",
            message="Не удалось получить ответ чата.",
        ) from error

    return ChatReplyResponse(
        text=result.text,
        session_id=result.session_id,
        history_messages=result.history_messages,
        model=result.model,
        prompt_id=result.prompt_id,
        prompt_version=result.prompt_version,
        elapsed_seconds=result.elapsed_seconds,
        usage=TokenUsageResponse(
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            total_tokens=result.total_tokens,
        ),
        tool_calls_count=result.tool_calls_count,
        tool_names=list(result.tool_names),
        summary_updated=result.summary_updated,
        has_summary=result.has_summary,
    )