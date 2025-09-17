from fastapi import APIRouter, HTTPException
from typing import List

from ..models.conversation_model import (
    ChatRequest, ChatResponse, ChatMessage,
    AutoFillRequest, AutoFillResponse,
    SummaryRequest, SummaryResponse
)
from ..controllers.chat_controller import chat_controller
from ..utils.error_handler import AseloException
from ..utils.logger import get_logger

logger = get_logger(__name__)

# Create router instance
router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse, summary="Process chat message")
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """
    Process incoming chat message and generate bot response.
    
    - **sessionId**: Unique session identifier
    - **message**: User message content
    
    Returns the bot's response to the user message.
    """
    try:
        logger.info(f"Processing chat request for session: {request.sessionId}")
        response = await chat_controller.process_chat_message(request)
        return response
    
    except AseloException:
        # Re-raise custom exceptions to be handled by middleware
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/autofill", response_model=AutoFillResponse, summary="Extract form data from conversation")
async def autofill_endpoint(request: AutoFillRequest) -> AutoFillResponse:
    """
    Extract structured form data from conversation history.
    
    - **sessionId**: Unique session identifier
    
    Returns extracted form data including name, email, phone, address, and notes.
    """
    try:
        logger.info(f"Processing autofill request for session: {request.sessionId}")
        response = await chat_controller.extract_form_data(request)
        return response
    
    except AseloException:
        # Re-raise custom exceptions to be handled by middleware
        raise
    except Exception as e:
        logger.error(f"Unexpected error in autofill endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/summarize", response_model=SummaryResponse, summary="Generate conversation summary")
async def summarize_endpoint(request: SummaryRequest) -> SummaryResponse:
    """
    Generate a summary of the conversation history.
    
    - **sessionId**: Unique session identifier
    
    Returns a concise summary of the conversation.
    """
    try:
        logger.info(f"Processing summary request for session: {request.sessionId}")
        response = await chat_controller.generate_summary(request)
        return response
    
    except AseloException:
        # Re-raise custom exceptions to be handled by middleware
        raise
    except Exception as e:
        logger.error(f"Unexpected error in summary endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/conversation/{session_id}", response_model=List[ChatMessage], summary="Get conversation history")
async def get_conversation_endpoint(session_id: str) -> List[ChatMessage]:
    """
    Get conversation history for a specific session.
    
    - **session_id**: Unique session identifier
    
    Returns list of chat messages in chronological order.
    """
    try:
        logger.info(f"Getting conversation history for session: {session_id}")
        messages = await chat_controller.get_conversation_history(session_id)
        return messages
    
    except AseloException:
        # Re-raise custom exceptions to be handled by middleware
        raise
    except Exception as e:
        logger.error(f"Unexpected error in get conversation endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")