from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.chat import ChatRequest
from app.db.session import get_db
from app.graph.workflow import build_graph

router = APIRouter()
graph = build_graph()

@router.post("/chat/process")
async def process_chat(req: ChatRequest, db: Session = Depends(get_db)):

    state = {
        "message": req.message,
        "session_id": req.session_id,
        "db": db
        }

    result = await graph.ainvoke(state)
    print("AI Response:", result["response"])

    return result["response"]