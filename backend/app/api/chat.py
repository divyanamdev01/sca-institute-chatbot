
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.rag.rag_chain import ask_question
from app.rag.llm import generate_answer
from app.rag.google_sheets import get_filtered_batches_context

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


def is_batch_question(question):

    keywords = [
        "batch",
        "batches",
        "cohort",
        "upcoming",
        "running",
        "batch timing",
        "batch schedule",
        "batch date",
        "registration"
    ]

    question = question.casefold()

    return any(keyword in question for keyword in keywords)


@router.post("/chat")
def chat(request: ChatRequest):

    question = request.question
    
    if is_batch_question(question):
        print('source: Google Sheet')
        context =  get_filtered_batches_context(question)
        print('context:', context)

        if context:
            answer = generate_answer(question, context)
        else:

            answer = (
                "Sorry, batch information is temporarily unavailable. "
                "Please try again later."
            )

    else:
        print('source : Qdrant')
        answer = ask_question(question)

    return {
        "answer": answer
    }

