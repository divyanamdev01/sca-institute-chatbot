from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.rag.rag_chain import ask_question
from app.rag.llm import generate_answer
from app.rag.google_sheets import get_filtered_batches_context
from app.database.mysql import get_db_connection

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


def save_chat_history(question, answer):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()

        if connection is None:
            print("Chat history not saved: MySQL unavailable.")
            return

        cursor = connection.cursor()

        query = """
            INSERT INTO chat_history (user_message, bot_response)
            VALUES (%s, %s)
        """

        cursor.execute(query, (question, answer))
        connection.commit()

        print("Chat history saved successfully!")

    except Exception as error:
        print(f"Error saving chat history: {error}")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@router.post("/chat")
def chat(request: ChatRequest):

    question = request.question

    if is_batch_question(question):

        print("source: Google Sheet")

        context = get_filtered_batches_context(question)
        print("context:", context)

        if context:
            answer = generate_answer(question, context)
        else:
            answer = (
                "Sorry, batch information is temporarily unavailable. "
                "Please try again later."
            )

    else:

        print("source: Qdrant")
        answer = ask_question(question)

    # Save question and answer in MySQL
    save_chat_history(question, answer)

    return {
        "answer": answer
    }
