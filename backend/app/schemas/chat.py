from pydantic import BaseModel
from typing import Optional, Dict, Any


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    updatedFields: Dict[str, Any]
    missingFields: list[str]
    aiMessage: str
    confidence: float