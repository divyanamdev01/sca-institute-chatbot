from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.rag.rag_chain import ask_question

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


@router.post("/chat")
def chat(request: ChatRequest):

    answer = ask_question(request.question)

    return {
        "answer": answer
    }
